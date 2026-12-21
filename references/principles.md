# Принципы оптимизации twwa-growth

На чём основаны анализы и выбор задач. Это база знаний, а не набор приказов: модель применяет
принцип там, где он подходит сайту и нише, и называет его номер в обосновании задачи.

Последняя проверка источников: 2026-12-21. Проверка раз в месяц вместе с владельцем плагина:
`docs/monthly-review.md`.

## Как читать

Надёжность:

| Метка | Значит |
|---|---|
| **Google** | официальный документ Google (в скобках дата «Last updated» страницы) |
| **Microsoft** | официальный документ Bing / Microsoft |
| **Тест** | контролируемый тест с контрольной группой |
| **Данные** | наблюдение или корреляция; причина не доказана |
| **Опрос** | мнение экспертов |
| **Мнение** | пост, реклама, совет без данных |
| **Решение** | решение владельца плагина; не факт о поиске |

Для поиска Google при споре побеждает Google. Исследования сервисов (Profound, Semrush, Ahrefs,
Whitespark) не перебивают документ Google, а дополняют его там, где Google молчит.

## Что мы делаем

**P0. Мы оптимизируем сайт. Больше ничего.** [Google + Решение]
SEO, GEO, AEO, AI SEO, SXO: названия частей одной работы, которые возникли на волне моды. Google:
«optimizing for generative AI search is optimizing for the search experience, and thus still SEO».
Порядок целей:
1. **Чтобы сайт находили органически**: обычная выдача Google, ИИ-ответы Google (AI Overviews,
   AI Mode), карты, другие ИИ-системы (ChatGPT, Copilot, Perplexity, Gemini).
2. **То, что важно клиенту в самом сайте**: заявки и звонки, продажи, скорость, удобство, то, о чём
   он попросил (`business.json` → `goals`).

Каждая задача относится к одному из пяти слоёв и называет его:

| Слой | Вопрос | Где работаем |
|---|---|---|
| 1. Доступ | Может ли поиск прочитать и показать страницу? | код, сервер, robots, Search Console |
| 2. Лучший ответ | Лучше ли эта страница отвечает человеку, чем другие? | тексты, фото, структура, внутренние ссылки |
| 3. Известность | Знают ли о бизнесе другие сайты, платформы, карты? | ссылки, упоминания, профиль на картах, платформы |
| 4. Конверсия | Превращается ли посетитель в клиента? | путь к заявке, доверие, скорость |
| 5. Измерение | Сработало ли, и откуда мы это знаем? | Search Console, аналитика, ИИ-выборки |

Источники: [Гид по ИИ-поиску](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) (2026-12-02);
[Danny Sullivan, 2026-12-01](https://developers.google.com/search/blog/2026/12/the-ai-search-conversation); решение владельца 2026-12-21.

## Основы

**P1. Секретов для первого места нет.** [Google]
Не тратить время на: meta keywords, ключи в домене или пути (почти не влияют), «идеальную» длину
текста, число и порядок заголовков, «штраф за дубли». E-E-A-T не фактор ранжирования.
Сильнее всего влияет полезный, уникальный контент.
Источник: [SEO Starter Guide](https://developers.google.com/search/docs/fundamentals/seo-starter-guide) (2026-12-01)

**P6. Не обещать быстрый результат.** [Google + Данные]
Эффект: от часов до месяцев. Выводы делать не раньше, чем через несколько недель.
У 633 новых статей первый показ в среднем через 10 дней, первая неделя на первой странице через
154 дня ([Murkuz](https://murkuz.com/research/how-long-does-it-take-to-rank), фрагменты;
англоязычные сайты о софте). Из случайных новых страниц 1,74 % попали в топ-10 за год
([Ahrefs](https://ahrefs.com/blog/how-long-does-it-take-to-rank-in-google-and-how-old-are-top-ranking-pages/), фрагменты).
Никто не может гарантировать первое место; так пишет и Google
([Do you need an SEO](https://developers.google.com/search/docs/fundamentals/do-i-need-seo), 2026-06-05).

## Слой 1. Доступ

**P2. Сначала страница должна быть доступна и в индексе.** [Google]
Проверить URL Inspection, sitemap, внутренние ссылки до любой работы с текстом. Чтобы попасть в
ИИ-ответы Google, страница должна быть в индексе и разрешена к показу со сниппетом: отдельного
индекса «для ИИ» нет.
Источники: [SEO Starter Guide](https://developers.google.com/search/docs/fundamentals/seo-starter-guide) (2026-12-01);
[Гид по ИИ-поиску](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) (2026-12-02)

**P5. Не закрыть себя от ИИ случайно.** [Google]
- В настройках Search Console включено «Search generative AI control»: без него сайт не попадает в
  ИИ-ответы Google.
- `Google-Extended` в robots.txt не влияет на поиск Google, но его запрет убирает сайт из ответов
  приложения Gemini (grounding). По умолчанию не запрещать; запрет только по желанию клиента.
- С 2027 Google собирается понимать общий токен `__usage_ai-training` (запрет обучения ИИ для всех
  поставщиков). Это запрет обучения, не поиска.
- `Google-Agent` (агент, который действует за пользователя) не блокировать, если бизнесу нужны заказы
  и записи через агентов.
Источники: [Google-Extended](https://developers.google.com/crawling/docs/google-extended) (2026-11-24);
[AI training control](https://developers.google.com/search/blog/2026/10/ai-training-control) (2026-10-30);
[Crawling changelog](https://developers.google.com/crawling/docs/changelog) (2026-11-17, Google-Agent)

**P18. Ссылки, которые поиск видит.** [Google]
Ссылка для Google это `<a href="...">` с настоящим адресом. Ссылки через `onclick`, `<span>`,
`javascript:` ненадёжны. Ссылку, вставленную скриптом, проверить в отрисованном HTML. Каноникал в
JavaScript-сайтах: тот же, что в исходном HTML, или не ставить его в исходном HTML. `noindex` не
ставить в исходный HTML, если страница может понадобиться в индексе.
Источники: [Link best practices](https://developers.google.com/search/docs/crawling-indexing/links-crawlable) (2025-12-10);
[Docs updates, декабрь 2025](https://developers.google.com/search/updates)

**P19. Технический порядок без фанатизма.** [Google]
Сайт хорошо работает на телефоне, быстро открывается, основной контент легко отличить от остального.
Дубли не нарушение правил, но их стоит сократить (редирект или canonical). Ненужные адреса отдавать
404 и убрать из sitemap; не перенаправлять 404 на главную и не закрывать их в robots.txt.
Идеально валидный HTML не нужен.
Источники: [Гид по ИИ-поиску](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) (2026-12-02);
[Docs updates, 2026-11-27](https://developers.google.com/search/updates)

**P30. Другие ИИ-системы читают свой индекс.** [Microsoft + Данные]
Copilot и поисковые функции партнёров Bing опираются на индекс Bing: сайт подтвердить в Bing Webmaster
Tools, отдать sitemap, IndexNow при каждом выпуске. В Bing Webmaster Tools есть отчёт AI Performance
(цитирования в Copilot). Ответы ChatGPT, Perplexity, Gemini меняются от раза к разу: мерить долей
упоминаний по нескольким попыткам, не «позицией».
Источники: [Bing, AI Performance](https://blogs.bing.com/webmaster/2026/2/Introducing-AI-Performance-in-Bing-Webmaster-Tools-Public-Preview/) (2026-02-10);
`docs/research/04-aeo-geo.md`

## Слой 2. Лучший ответ

**P3. Не ширпотреб, а своё.** [Google]
Самый сильный рычаг и для выдачи, и для ИИ-ответов. Ширпотреб («7 советов покупателю») пересказывает
общее знание. Своё: проекты, цифры, фото с объекта, разбор случая, мнение специалиста, собственная
проверка. Google: такой контент «likely influence your website's presence in generative AI search in
the long run more than any of the other suggestions». Держать факты свежими.
Источники: [Гид по ИИ-поиску](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) (2026-12-02);
[Danny Sullivan, 2026-12-01](https://developers.google.com/search/blog/2026/12/the-ai-search-conversation)

**P4. Ничего особенного «для ИИ» не нужно.** [Google]
Google Search не использует llms.txt и подобные файлы (не вредят и не помогают). Не нужно дробить
текст на «кусочки», переписывать его «для машин», ловить каждую формулировку запроса, добавлять особую
разметку. Структурированные данные не обязательны для ИИ-ответов; они нужны для расширенных сниппетов.
FAQ rich results убраны 2026-05-07.
Источник: [Гид по ИИ-поиску](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) (2026-12-02)

**P7. Ключи: от слова к предложению.** [Google + Решение]
Одно слово (`SEO`, `Dachdecker`) только тема, не цель страницы. Люди пишут как минимум 2–4 слова
(«Dachdecker Potsdam Kosten»), в ИИ целые предложения («ich suche einen Dachdecker in Potsdam, der
auch Solaranlagen montiert»); запрос в AI Mode в среднем втрое длиннее обычного. Метод:
1. Собрать одиночные слова-темы: услуга, товар, проблема, место, слова цены и срока.
2. Из них составить фразы и полные вопросы так, как их говорят клиенты; проверить по Search Console,
   подсказкам и вопросам клиентов, что так действительно ищут.
3. Сгруппировать по потребности: одна потребность = одна сильная страница, все её фразы и вопросы
   отвечаются внутри неё (разделы, ответы в тексте).
Google понимает синонимы и смысл, поэтому ловить каждую формулировку не нужно (P8). Декабрьское
обновление 2026 касалось в том числе длинных и сложных вопросов; это не обещание защиты.
Источники: [Danny Sullivan, 2026-12-01](https://developers.google.com/search/blog/2026/12/the-ai-search-conversation);
[статус обновления](https://status.search.google.com/incidents/AXrqxXXdtSjj3672ux7X); решение владельца 2026-12-21.

**P8. Не делать страницу под каждый вариант вопроса.** [Google]
Отдельные страницы под каждую формулировку или под fan-out-запросы ИИ Google прямо называет
злоупотреблением масштабным контентом, «no matter how it's created». Правила о спаме действуют и для
ИИ-ответов (с 2026-05-15). Сначала дополнять существующие страницы.
Источники: [Гид по ИИ-поиску](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) (2026-12-02);
[Spam policies](https://developers.google.com/search/docs/essentials/spam-policies) (2026-11-23)

**P20. Мало сильных страниц лучше многих слабых.** [Google + Решение]
Google исходит из того, что качество новой страницы равно качеству сайта: слабые страницы тянут вниз
весь домен. Спам по Google: страницы под города, ведущие на одну страницу (doorway); блок со списком
городов «ради позиций» (keyword stuffing); много похожих страниц ради запросов (scaled content).
Как работаем:
- Каждая страница нужна человеку и даёт то, чего нет на других страницах сайта.
- Местный бизнес: страница города только там, где есть реальная работа и доказательства (проекты,
  фото, сроки, люди) — шлюзы B, C, D в `references/gates.md`. Обычно это 1–5 городов, не 100.
  Остальная зона обслуживания один раз названа на странице услуги или «Einsatzgebiet», без списков
  ради поиска.
- Слабые старые страницы сливать или удалять (шлюз H), а не плодить новые.
Источники: [Spam policies](https://developers.google.com/search/docs/essentials/spam-policies) (2026-11-23);
решение владельца 2026-12-21.

**P9. Новый домен начинает с узких запросов.** [Мнение]
Услуга + город, цены, конкретная проблема клиента. «Domain Authority» метрика сторонних сервисов;
у них нет данных ранжирования Google
([Third-party SEO](https://developers.google.com/search/docs/fundamentals/third-party-seo), 2026-06-05).
Смотреть на реальных конкурентов по конкретному запросу.
Источник: совет другого веб-разработчика (2026-12-03) и разбор Claude. Не проверено на своих данных.

**P10. Обновлять то, что уже почти наверху.** [Данные]
Страницы на позициях примерно 5–20. В 59 обновлениях клики выросли у 7 из 10, упали у 1 из 4
([Search Engine Land](https://searchengineland.com/scale-seo-content-updates-claude-code-483862),
фрагменты; один автор, сравнение до и после). Не переписывать работающую страницу целиком.
Google с 2025-12 пишет о «малых» core-обновлениях: улучшения могут сработать и между большими.

**P11. Заголовок и описание: понятные и точные.** [Google + Данные]
Title уникален, описывает страницу, при местном бизнесе с городом и названием фирмы. Meta description
короткая, своя для каждой страницы. Реже всего Google переписывал заголовки в 51–60 знаков
([Zyppy 2022](https://zyppy.com/seo/google-title-rewrite-study/), фрагменты). Эмодзи и сокращение
синонимов в тестах вредили ([обзор тестов](https://wkndagency.com/blog/seo-experiments/), пересказ).
Источник: [SEO Starter Guide](https://developers.google.com/search/docs/fundamentals/seo-starter-guide) (2026-12-01)

**P21. Свои фото и видео рядом с текстом.** [Google]
Чёткие собственные фото рядом с текстом, к которому они относятся, с описательным alt. Каждый пятый
поиск в AI Mode идёт голосом, фото или документом (Lens, Circle to Search): фото детали, поломки,
результата работы с объяснением рядом дают шанс в таких поисках. Картинку для выдачи задают og:image и
schema.org.
Источники: [SEO Starter Guide](https://developers.google.com/search/docs/fundamentals/seo-starter-guide) (2026-12-01);
[Danny Sullivan, 2026-12-01](https://developers.google.com/search/blog/2026/12/the-ai-search-conversation);
[Docs updates, 2026-03-02](https://developers.google.com/search/updates)

**P12. Внутренние ссылки на важные и «одинокие» страницы.** [Google + Тест]
На каждую нужную страницу ведёт хотя бы одна ссылка с другой страницы сайта, по смыслу, из текста.
Лимита на число ссылок нет («no magical ideal number … if you think it's too much, then it probably
is»); с ростом числа ссылок на странице вес каждой падает (Mueller). Не ставить все страницы в футер
и не связывать «всё со всем». +25 % на категориях большого магазина после добавления ссылок
([SearchPilot](https://www.searchpilot.com/resources/case-studies/seo-split-test-lessons-increasing-internal-linking), фрагменты).
Источник: [Link best practices](https://developers.google.com/search/docs/crawling-indexing/links-crawlable) (2025-12-10)

**P13. Тексты ссылок разные, по смыслу, без набивки.** [Google + Данные]
Анкор описывает целевую страницу, читается вне контекста, не «hier klicken». Набивать в анкоры все
ключи нарушает правила о спаме. Ссылки не ставить цепочкой подряд. Разнообразие текстов внутренних
ссылок связано с трафиком ([Zyppy, 23 млн ссылок](https://zyppy.com/seo/seo-study/), фрагменты).
Источник: [Link best practices](https://developers.google.com/search/docs/crawling-indexing/links-crawlable) (2025-12-10)

## Слой 3. Известность

**P22. Ссылки с других сайтов: чем больше настоящих, тем лучше; поддельные вредят.** [Google]
Потолка на заработанные ссылки нет. Ссылки дают бизнесу партнёры, поставщики, клиенты, палаты и
союзы, пресса, подборки, справочники отрасли, собственные данные и исследования, на которые хочется
сослаться. Ссылочный спам по Google — это не только сети доменов:
- покупка или продажа ссылки (деньгами, товаром, услугой) без `rel="sponsored"` или `nofollow`;
- чрезмерный обмен ссылками, страницы «партнёров» ради перекрёстных ссылок;
- автоматические программы и сервисы, которые создают ссылки;
- гостевые статьи и пресс-релизы с оптимизированным анкором;
- слабые каталоги и закладки, ссылки в виджетах и футерах чужих сайтов, подписи на форумах.
Платная статья в журнале (в том числе в крупном, например формата «contributor» или Advertorial)
законна, если помечена: ссылка `sponsored`/`nofollow`, польза — охват и доверие, не позиции. Логотипы
«bekannt aus» из оплаченных публикаций подавать честно (риск § 5 UWG). С 2026-04 Google может ставить
ручные санкции по жалобам: жалоба конкурента реальна. «You should never have to link to an SEO.»
Источники: [Spam policies](https://developers.google.com/search/docs/essentials/spam-policies) (2026-11-23);
[Do you need an SEO](https://developers.google.com/search/docs/fundamentals/do-i-need-seo) (2026-06-05);
[Docs updates, 2026-04-14](https://developers.google.com/search/updates)

**P23. Быть в разговоре: платформы и упоминания, честно.** [Google + Данные]
ИИ-ответы Google показывают, что говорят о бизнесе в блогах, видео, соцсетях, форумах, отзывах.
Участвовать можно и нужно, но от своего имени; скрытая оплата хороших слов «не аутентична» и не
помогает. LinkedIn один из самых цитируемых ИИ доменов: №1 по профессиональным запросам в 6 ИИ-системах
([Profound, 2026-03](https://www.tryprofound.com/blog/linkedin-is-the-most-cited-domain-for-professional-queries-in-ai-search),
1,4 млн цитат), №2 после Reddit у Semrush
([пересказ](https://almcorp.com/blog/linkedin-ai-search-citations-2026/)); у Ahrefs заметно ниже
(другой способ счёта). Ссылки LinkedIn по отраслевым источникам nofollow: ценность это упоминание и
ИИ-видимость, не ссылочный вес. Для B2B-ниш весомее, для ремесла весомее профиль на картах и отзывы;
решать по нише. В Search Console можно подключить YouTube, Instagram, TikTok, X как platform properties,
LinkedIn нет.
Источник: [Danny Sullivan, 2026-12-01](https://developers.google.com/search/blog/2026/12/the-ai-search-conversation)

**P24. Favorites и Search profile.** [Google]
Кнопка «Favorite» на сайте: тот, кто добавил сайт, чаще видит его в выдаче и в ИИ-ответах (со значком).
Search profile собирает сайт, соцсети и видео в одном месте. Полезно для сайтов с постоянными
читателями; местному ремеслу обычно второстепенно.
Источник: [Danny Sullivan, 2026-12-01](https://developers.google.com/search/blog/2026/12/the-ai-search-conversation)

**P14. Карта: релевантность, расстояние, известность.** [Google]
Полные и верные данные, настоящие часы (включая праздничные), фото, ответы на отзывы. ИИ-ответы Google
берут данные о местном бизнесе из Business Profile, о товарах из Merchant Center.
Источники: [Local ranking](https://support.google.com/business/answer/7091?hl=en);
[Гид по ИИ-поиску](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) (2026-12-02)

**P15. Категория, часы и услуги в Business Profile.** [Опрос]
В опросе 47 экспертов: главная категория на 1-м месте, «открыто в момент поиска» на 5-м,
услуги из списка Google на 22-м
([Whitespark 2026](https://whitespark.ca/local-search-ranking-factors/), фрагменты).
Указывать только настоящие часы.

**P17. Не менять название фирмы и часы ради позиций.** [Опрос + правила Google]
Ключевые слова в названии профиля сильно влияют по опросу Whitespark, но название должно быть
настоящим. Фальшивые и стимулированные отзывы запрещены и для сниппетов отзывов (2026-07-24).
Источники: [Whitespark 2026](https://whitespark.ca/local-search-ranking-factors/) (фрагменты);
[Docs updates](https://developers.google.com/search/updates) (2026-07-24)

## Слой 4. Конверсия

**P25. Посетитель должен быстро понять, что делать.** [Google + Мнение]
SEO по Google это и помощь человеку решить, переходить ли на сайт: точный заголовок и сниппет. На
странице: что, для кого, где, цена или как она складывается, доказательства, телефон и форма видны
сразу. Навязчивая реклама и всплывающие окна мешают. Остальное о конверсии — опыт агентств, а не
документы Google: `docs/research/09-cro-attribution.md`.
Источник: [SEO Starter Guide](https://developers.google.com/search/docs/fundamentals/seo-starter-guide) (2026-12-01)

**P26. Второй приоритет: что важно клиенту.** [Решение]
После того как сайт находят, работаем над тем, что клиент назвал важным (скорость, дизайн, запись
онлайн, отдельный раздел). Записать в `business.json` → `goals` и ставить эти задачи после задач
слоёв 1–3, если клиент не решил иначе.
Источник: решение владельца 2026-12-21.

## Слой 5. Измерение

**P27. Search Console — данные от самого Google.** [Google]
Сторонние инструменты не видят данные ранжирования Google и ничего не гарантируют; их «прогнозы»
только прогнозы. Опираться на Search Console; сторонние цифры называть оценкой.
Источник: [Third-party SEO](https://developers.google.com/search/docs/fundamentals/third-party-seo) (2026-06-05)

**P28. Что видно в Search Console и где ловушки.** [Google]
- AI Mode входит в общие цифры отчёта «Эффективность»; отдельный отчёт «Generative AI» показывает
  показы, клики и CTR в ИИ-ответах (клики с 2026-12-01; через API `scope=generativeAi`, данные с
  2026-05-18). Позиции и запросов в нём нет; в «Insights» группы запросов и доля показов.
- Есть фильтр брендовых запросов и тип «multimodal» (Lens, Circle to Search).
- **С 2025-05-13 по 2026-04-27 показы завышены** (а с ними CTR и позиция); клики верны; старые данные не
  исправлены. Сравнения через эту границу по показам не делать.
Источники: [SC API, 2026-12-09](https://developers.google.com/search/blog/2026/12/search-console-api-ai-platforms);
[Insights, 2026-12-01](https://developers.google.com/search/blog/2026/12/search-generative-ai-insights);
[SA API, 2026-11-16](https://developers.google.com/search/blog/2026/11/search-analytics-api-update);
ошибка показов: [Search Engine Roundtable](https://www.seroundtable.com/google-search-console-fix-data-logging-issue-41260.html) (пересказ страницы Google о сбоях).

**P29. Обновления Google: не путать их с нашим эффектом.** [Google]
В 2026 четыре core-обновления (март, май, ноябрь, декабрь) и пять спам-обновлений; январь 2027 уже
объявлен. Google советует сравнивать полную неделю после окончания обновления с неделей до начала.
Если окно задачи пересекается с обновлением или праздниками, вывод «сработало / нет» помечать как
ненадёжный.
Источники: [Status Dashboard](https://status.search.google.com/products/rGHU1u87FJnkP6W2GwMi/history);
[SEJ, 2026-12-18](https://www.searchenginejournal.com/google-december-2026-core-update-complete/602140/)

## Чего не делать

**P16. Не накручивать.** [Google]
Масштабный пустой контент, doorway-страницы, набивка ключей и списков городов, скрытый текст, cloaking,
купленный ради силы старый домен, чужой контент на сильном домене ради позиций (site reputation abuse),
ссылочный спам (P22), перехват кнопки «назад», боты и накрутка кликов, фальшивые отзывы и упоминания.
Источник: [Spam policies](https://developers.google.com/search/docs/essentials/spam-policies) (2026-11-23)

## Как добавлять новое

1. Номер не переиспользовать. Устаревший принцип не удалять, а пометить «отменён» с причиной.
2. У каждого пункта: что делать, метка надёжности, источник со ссылкой и датой, чего не знаем.
3. Без источника принцип не добавляется. Реклама и посты идут как «Мнение», пока не проверены.
4. После замеров на своих сайтах дописывать результат к принципу.
5. Обновлять дату проверки; ежемесячный порядок: `docs/monthly-review.md`.
