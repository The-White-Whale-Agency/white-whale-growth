"""code_scan.py: reads the source of any web project and reports problems with file and line."""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import twwa_testutil as tu


class Repo(unittest.TestCase):
    def setUp(self):
        self.repo = Path(tempfile.mkdtemp(prefix="twwa-code-"))
        self.addCleanup(shutil.rmtree, self.repo, ignore_errors=True)

    def write(self, name, content):
        p = self.repo / name
        p.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            p.write_bytes(content)
        else:
            p.write_text(content, encoding="utf-8")
        return p

    def scan(self):
        code, out = tu.run_json("code_scan.py", str(self.repo))
        self.assertEqual(code, 0, out)
        return out

    def ids(self, out):
        return [f["id"] for f in out["findings"]]

    def one(self, out, rule):
        hits = [f for f in out["findings"] if f["id"] == rule]
        self.assertEqual(len(hits), 1, "%s in %s" % (rule, self.ids(out)))
        return hits[0]


class StackTests(Repo):
    def test_names_the_framework_and_the_runnable_commands(self):
        self.write("package.json", json.dumps({"dependencies": {"next": "15.0.0", "react": "19.0.0"},
                                               "scripts": {"build": "next build", "test": "vitest run", "lint": "eslint ."}}))
        out = self.scan()
        self.assertIn("next", out["stack"])
        self.assertEqual(out["commands"], {"build": "npm run build", "test": "npm run test", "lint": "npm run lint"})

    def test_uses_the_package_manager_of_the_lockfile(self):
        self.write("package.json", json.dumps({"scripts": {"build": "astro build"}, "dependencies": {"astro": "5"}}))
        self.write("pnpm-lock.yaml", "")
        self.assertEqual(self.scan()["commands"]["build"], "pnpm run build")

    def test_wordpress_theme_is_recognised_without_package_json(self):
        self.write("style.css", "/*\nTheme Name: Muster\n*/\n")
        self.write("functions.php", "<?php\n")
        self.assertIn("wordpress", self.scan()["stack"])


class FindingTests(Repo):
    def test_page_that_only_renders_in_the_browser(self):
        self.write("package.json", json.dumps({"dependencies": {"react": "19", "vite": "6"}}))
        self.write("index.html", '<!doctype html><html><head><title>App</title></head><body><div id="root"></div>'
                                 '<script type="module" src="/src/main.jsx"></script></body></html>')
        f = self.one(self.scan(), "code.render.client_only")
        self.assertEqual((f["severity"], f["evidence"]["file"]), ("P2", "index.html"))

    def test_heavy_image_names_the_file_and_its_size(self):
        self.write("public/hero.jpg", b"x" * 1_500_000)
        self.write("public/small.jpg", b"x" * 10_000)
        f = self.one(self.scan(), "code.images.heavy")
        self.assertEqual(f["evidence"]["file"], "public/hero.jpg")
        self.assertEqual(f["evidence"]["value"], 1_500_000)

    def test_image_without_alt_is_reported_with_its_line(self):
        self.write("src/pages/index.astro", '<h1>Hi</h1>\n<img src="/a.jpg" alt="A">\n<img\n  src="/b.jpg">\n')
        f = self.one(self.scan(), "code.images.no_alt")
        self.assertEqual((f["evidence"]["file"], f["evidence"]["line"]), ("src/pages/index.astro", 3))

    def test_secret_in_source_is_p1_and_never_printed(self):
        secret = "sk_live_" + "Ab1" * 10
        self.write("src/lib/pay.js", "const key = '%s';\n" % secret)
        out = self.scan()
        f = self.one(out, "code.secrets.exposed")
        self.assertEqual((f["severity"], f["evidence"]["line"]), ("P1", 1))
        self.assertNotIn(secret, json.dumps(out))

    def test_secret_behind_a_public_env_prefix(self):
        self.write(".env.example", "NEXT_PUBLIC_STRIPE_SECRET_KEY=\n")
        self.assertEqual(self.one(self.scan(), "code.secrets.public_env")["severity"], "P1")

    def test_env_file_in_git_is_reported_and_an_ignored_one_is_not(self):
        self.write(".env", "TOKEN=1\n")
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True)
        self.assertNotIn("code.secrets.env_committed", self.ids(self.scan()))
        subprocess.run(["git", "add", "-f", ".env"], cwd=self.repo, check=True)
        self.assertEqual(self.one(self.scan(), "code.secrets.env_committed")["severity"], "P1")

    def test_dependencies_and_build_output_are_not_scanned(self):
        for folder in ("node_modules/x", "dist", ".next/static", "vendor"):
            self.write(folder + "/a.html", '<img src="/x.jpg">')
            self.write(folder + "/big.png", b"x" * 2_000_000)
        out = self.scan()
        self.assertEqual(out["findings"], [])
        self.assertEqual(out["files_scanned"], 0)

    def test_missing_robots_and_sitemap_only_when_nothing_generates_them(self):
        self.write("package.json", json.dumps({"dependencies": {"next": "15"}}))
        self.write("app/page.tsx", "export const metadata = { title: 'x' }\n")
        self.assertIn("code.seo.sitemap_missing", self.ids(self.scan()))
        self.write("app/sitemap.ts", "export default function sitemap() { return [] }\n")
        self.write("app/robots.ts", "export default function robots() { return {} }\n")
        ids = self.ids(self.scan())
        self.assertNotIn("code.seo.sitemap_missing", ids)
        self.assertNotIn("code.seo.robots_missing", ids)

    def test_the_clean_fixture_site_has_no_urgent_finding(self):
        code, out = tu.run_json("code_scan.py", str(tu.FIX / "repo"))
        self.assertEqual(code, 0)
        self.assertEqual([f["id"] for f in out["findings"] if f["severity"] == "P1"], [])
        self.assertGreater(out["files_scanned"], 5)


if __name__ == "__main__":
    unittest.main()
