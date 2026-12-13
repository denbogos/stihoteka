# Интерфейсы и границы модулей: Стихотека

## Проектные правила

- **Язык кода и идентификаторов:** имена модулей, функций, классов, JSON-ключей, CSS-переменных и URL-слагов — на английском (латиница, `snake_case` в Python и JSON, `kebab-case` в URL и CSS). Весь видимый интерфейс, SEO-тексты, ошибки валидации и документация — на русском.
- **Стек:** Python 3.11 (только стандартная библиотека, без `pip install`), HTML5, CSS3, vanilla ES6 JS.
- **Команды окружения (Windows):**
  - Единая проверка проекта: `python -m unittest discover -s tests -v`
  - Один тестовый файл: `python -m unittest tests/test_core.py -v`
  - Валидация каталога: `python tools/validate_content.py`
  - Сборка сайта: `python build.py`
  - Локальный сервер: `python -m http.server -d dist 8080`
  - Git на этой машине: `C:\Users\denbogos\tools\git\cmd\git.exe` (при необходимости добавить в `PATH`).
- **Справочник фиксированных ID (для параллельной наполняемости `data/`):**
  - **14 poet_id (`data/poets.json`):** `pushkin`, `lermontov`, `tyutchev`, `fet`, `nekrasov`, `esenin`, `blok`, `tsvetaeva`, `mayakovsky`, `bunin`, `krylov`, `pleshcheev`, `nikitin`, `tolstoy-a-k` (все `death_year <= 1954`).
  - **18 theme_id (`data/themes.json`):** `o-prirode`, `pro-osen`, `pro-zimu`, `pro-vesnu`, `pro-leto`, `o-lyubvi`, `o-rodine`, `o-druzhbe`, `o-zhizni`, `o-mame`, `o-poete-i-poezii`, `o-svobode`, `pro-voinu-i-podvig`, `basni`, `dlya-detey`, `na-noviy-god`, `filosofskaya-lirika`, `peyzazhnaya-lirika`.
  - **11 школьных классов (`data/grades.json`):** `1`..`11` с `id`: `1-klass`..`11-klass`.
  - **Распределение классов между Тикетом 02 (XIX век) и Тикетом 03 (Серебряный век и др.):** оба тикета добавляют стихи по всем подходящим школьным классам 1–11 (в сумме на каждый класс 1–11 ≥ 3 стиха, на каждую из 18 тем ≥ 2 стиха; Тикет 03 обязательно покрывает `o-mame`, `dlya-detey`, `na-noviy-god`, `pro-osen`, `pro-zimu`, `pro-vesnu`, `pro-leto`, `o-prirode`, `o-lyubvi`, `o-rodine`, `o-zhizni`, `o-poete-i-poezii`, `o-svobode`, `filosofskaya-lirika`, `peyzazhnaya-lirika`, `o-druzhbe`, `pro-voinu-i-podvig`, а Тикет 02 обязательно покрывает `basni`, `pro-voinu-i-podvig`, `o-druzhbe`, `o-svobode`, `o-lyubvi`, `o-rodine`, `o-prirode`, `pro-zimu`, `pro-osen`, `pro-vesnu`, `pro-leto`, `dlya-detey`, `na-noviy-god`, `o-mame`, `o-poete-i-poezii`, `o-zhizni`, `filosofskaya-lirika`, `peyzazhnaya-lirika`).
- **Правовой инвариант:** каждый поэт в `data/poets.json` обязан иметь `death_year <= 1954` (100% общественное достояние РФ на 2026 год).
- **Текстологический инвариант:** тексты стихотворений — только канонические, полные (или явно помеченные как известный канонический отрывок с указанием источника, например «У лукоморья дуб зелёный…» из поэмы «Руслан и Людмила»), без выдуманных строк и опечаток.
- **Мобильный UI:** компактный первый экран, тач-цели `≥44px`, без горизонтальной прокрутки при ширине `375px`.
- **Чистота вывода:** генератор не вставляет сторонние трекеры и рекламные слоты при пустых значениях в `site.json`.

## Границы, решённые в спецификации

### 1. Конфигурация сайта — `site.json`
- **Владеет:** брендом, доменом (`site_url`, `base_path`, `cname`), цветами PWA, плейсхолдерами аналитики (`analytics`) и монетизации (`monetization`).
- **Экспортирует схему:**
  ```json
  {
    "brand_name": "Стихотека",
    "tagline": "...",
    "site_url": "https://stihoteka.example",
    "base_path": "",
    "cname": "",
    "language": "ru",
    "locale": "ru_RU",
    "theme_color": "#7A1F2B",
    "background_color": "#FAF6EE",
    "copyright_note": "...",
    "analytics": {
      "yandex_metrika_id": "",
      "yandex_webmaster_verification": "",
      "google_site_verification": ""
    },
    "monetization": {
      "ad_slots_enabled": false,
      "ad_provider": "rsya",
      "slots": {
        "poem_below_text": "",
        "hub_mid_feed": ""
      }
    }
  }
  ```
- **Скрывает:** детали подстановки в шаблоны и `CNAME`.

### 2. Слой данных и валидации — `src/content.py`
- **Владеет:** загрузкой `site.json`, `data/poets.json`, `data/themes.json`, `data/grades.json`, `data/poems/*.json`; вычислением производных полей стихотворения; проверкой целостности и авторского права.
- **Экспортирует:**
  - `PUBLIC_DOMAIN_MAX_DEATH_YEAR = 1954`
  - `LENGTH_BOUNDS`: `short` (`<= 12` непустых строк), `medium` (`13..28`), `long` (`>= 29`)
  - `load_site_config(root: Path, config_path: Path | None = None) -> dict`
  - `load_catalog(root: Path) -> Catalog` (dataclass: `poets`, `themes`, `grades`, `poems`, словари быстрого доступа `poets_by_id`, `themes_by_id`, `grades_by_num`, `poems_by_id`, `poems_by_poet`, `poems_by_theme`, `poems_by_grade`, `poems_by_length`, `poems_by_letter`)
  - `validate_catalog(catalog: Catalog, config: dict) -> list[str]`
  - `slugify_ru(text: str) -> str` (детерминированная транслитерация кириллицы в `kebab-case`)
  - `compute_poem_metrics(text: str) -> dict` (`line_count`, `stanza_count`, `word_count`, `length_category`, `reading_seconds`, `first_line`, `first_letter`)
- **Схемы записей:**
  - **Poet (`data/poets.json`):** `id`, `name`, `short_name`, `genitive_name`, `birth_year`, `death_year`, `era`, `bio_short`, `bio_full`, `seo_description`.
  - **Theme (`data/themes.json`):** `id`, `title`, `h1`, `description`, `seo_title`, `seo_description`, `intro`.
  - **Grade (`data/grades.json`):** `id` (`1-klass`..`11-klass`), `grade` (`1..11`), `title`, `h1`, `seo_title`, `seo_description`, `intro`.
  - **Poem (`data/poems/<poet_id>.json`):** `id`, `poet_id`, `title`, `year`, `text`, `grades` (`list[int]`), `themes` (`list[str]`), `featured` (`bool`), `analysis` (`theme`, `idea`, `meter`, `rhyme`, `summary`, `devices`: `list[str]`, `memorize_tip`).
- **Скрывает:** порядок обхода файлов `data/poems/*.json` и нормализацию переводов строк.

### 3. SEO-слой и структурированные данные — `src/seo.py`
- **Владеет:** построением абсолютных и относительных URL (с учётом `site_url` и `base_path`), формированием метатегов, `Schema.org` JSON-LD, FAQ-пар для стихов, `sitemap.xml`, `robots.txt`, `llms.txt` и `search-index.json`.
- **Экспортирует:**
  - `build_url(config: dict, rel_path: str, absolute: bool = False) -> str`
  - `build_poem_faq(poem: dict, poet: dict, themes: list[dict]) -> list[dict[str, str]]` (список `{"question": ..., "answer": ...}`)
  - `render_json_ld(objects: list[dict]) -> str`
  - `schema_website(config: dict) -> dict`
  - `schema_breadcrumbs(config: dict, items: list[tuple[str, str]]) -> dict`
  - `schema_poet(config: dict, poet: dict, poems: list[dict]) -> dict`
  - `schema_poem(config: dict, poem: dict, poet: dict, themes: list[dict]) -> dict`
  - `schema_faq(faq_items: list[dict[str, str]]) -> dict`
  - `schema_collection(config: dict, title: str, description: str, rel_path: str, poems: list[dict]) -> dict`
  - `render_sitemap_xml(config: dict, url_entries: list[dict]) -> str`
  - `render_robots_txt(config: dict) -> str`
  - `render_llms_txt(config: dict, catalog: Catalog) -> str`
  - `build_search_index(config: dict, catalog: Catalog) -> list[dict]`
- **Скрывает:** экранирование `</script>` внутри JSON-LD и XML-экранирование.

### 4. Генератор графических ассетов — `src/assets_gen.py`
- **Владеет:** программной генерацией валидных PNG/SVG ассетов бренда («Стихотека») на стандартной библиотеке Python (`zlib`, `struct`).
- **Экспортирует:**
  - `generate_brand_assets(out_assets_dir: Path, config: dict) -> list[Path]` — создаёт `icon.svg`, `favicon-48.png`, `icon-192.png`, `icon-512.png`, `og-image.png` (1200×630).

### 5. Шаблонизатор и генератор сайта — `src/templates.py` и `build.py`
- **Владеет:** рендерингом всех HTML-страниц, копированием статики, генерацией `manifest.webmanifest`, `sw.js`, `CNAME`, `404.html` и сборкой всего сайта в `dist/`.
- **Экспортирует (`build.py`):**
  - `build_site(root: Path, out_dir: Path | None = None, config_path: Path | None = None) -> dict` (возвращает сводку: `pages_count`, `poems_count`, `poets_count`, `sitemap_urls`, `out_dir`)
  - CLI: `python build.py [--out dist] [--config site.json]`
- **Карта генерируемых маршрутов:**
  - `/`
  - `/poets/`, `/poets/<poet_id>/`
  - `/poems/<poem_id>/`
  - `/themes/`, `/themes/<theme_id>/`
  - `/grades/`, `/grades/<n>-klass/`
  - `/length/`, `/length/korotkie/`, `/length/srednie/`, `/length/dlinnye/`
  - `/alphabet/`
  - `/search/`
  - `/favorites/`
  - `/404.html`
  - `/sitemap.xml`, `/robots.txt`, `/llms.txt`, `/manifest.webmanifest`, `/sw.js`, `/search-index.json`, `/CNAME` (если `cname` непустой)

### 6. Клиентский интерфейс — `static/`
- `static/styles.css` — дизайн-система («бумага и чернила»: `light`, `sepia`, `dark`), типографика, мобильная адаптивность (`≥44px` тач-цели), `@media print`, безопасные скрытые рекламные слоты.
- `static/app.js` — переключение тем (`stihoteka:theme`), размер шрифта (`stihoteka:fontSize`), избранное (`stihoteka:favorites`), страница `/favorites/`, «Стих дня» на главной, копирование/печать, регистрация `sw.js` и безопасная обёртка `storage`.
- `static/trainer.js` — тренажёр заучивания наизусть на странице стихотворения (режимы `words25`, `words50`, `lineEnds`, `all`, выбор строф, подсказка кликом по слову, «следующая строка», статус «Выучено» в `stihoteka:progress`).
- `static/search.js` — клиентский поиск поверх `search-index.json` с нормализацией `ё→е`, фильтрами (`theme`, `grade`, `length`, `poet`), синхронизацией URL query и пустым состоянием.
- **DOM-контракты между HTML-шаблонами и JS:**
  - `html[data-theme="light|sepia|dark"]`, `html[data-font-size="sm|md|lg|xl"]`
  - `meta[name="stihoteka-base-path"]` — базовый префикс пути для fetch `search-index.json` и ссылок
  - `[data-poem-root]` с `data-poem-id`, `data-poem-title`, `data-poem-poet`, `data-poem-url` + `<script type="application/json" id="poem-data">` (строфы/строки для тренажёра без парсинга сырого DOM!)
  - `[data-trainer-root]` — контейнер тренажёра на странице стиха
  - `[data-search-app]` — контейнер поиска/фильтров на `/search/` и `[data-quick-search]` на главной
  - `[data-favorites-list]` — контейнер списка избранного на `/favorites/`
  - `[data-poem-of-day]` — контейнер «Стих дня» на главной

### 7. Конвейер контента и инфраструктура — `tools/` и `.github/workflows/`
- `tools/validate_content.py` — CLI проверки каталога (`python tools/validate_content.py`).
- `tools/add_poem.py` — CLI добавления стихотворения (`python tools/add_poem.py --poet ... --title ... --year ... --grades ... --themes ... --text-file ...` или интерактивно).
- `.github/workflows/pages.yml` — сборка `python build.py`, прогон `python -m unittest discover -s tests` и деплой `dist/` в GitHub Pages.
- `docs/deploy-and-seo.md` — руководство по домену, GitHub Pages, Вебмастеру, Метрике и расширению каталога.

## Тестовые швы

1. `validate_catalog(catalog, config)` — проверка прав, целостности, уникальности, полноты разборов и непустых классов/тем.
2. `build_site(root, out_dir, config_path)` — интеграционная сборка во временную директорию (включая тест со сменой `site_url`, `cname`, включённой аналитикой и включённым рекламным слотом!).
3. Парсинг сгенерированного HTML/XML/JSON (`dist/`): уникальные `title`/`description`/`canonical`, валидный JSON-LD (`CreativeWork`, `FAQPage`, `BreadcrumbList`, `Person`, `WebSite`), валидный `sitemap.xml`, `robots.txt`, `llms.txt`, `manifest.webmanifest`, `search-index.json`, проверка 0 битых внутренних ссылок.

## Что построено завершёнными тасками

- **T01:**
  - `site.json` (с плейсхолдерами `site_url: "https://stihoteka.example"`, `cname: ""`, пустыми ключами аналитики/вебмастеров и `ad_slots_enabled: false`)
  - `src/content.py`: `PUBLIC_DOMAIN_MAX_DEATH_YEAR=1954`, `LENGTH_BOUNDS`, `LENGTH_SLUGS`, `LENGTH_LABELS`, `CatalogLoadError`, `Catalog`, `load_site_config(root, config_path=None)`, `slugify_ru(text)`, `compute_poem_metrics(text)`, `load_catalog(root)`, `validate_catalog(catalog, config, strict_coverage=True)`
  - `src/seo.py`: `build_url(config, rel_path, absolute=False)`, `build_poem_faq(poem, poet, themes)`, `render_json_ld(objects)`, `schema_website(config)`, `schema_breadcrumbs(config, items)`, `schema_poet(config, poet, poems)`, `schema_poem(config, poem, poet, themes)`, `schema_faq(faq_items)`, `schema_collection(config, title, description, rel_path, poems)`, `render_sitemap_xml(config, url_entries)`, `render_robots_txt(config)`, `render_llms_txt(config, catalog)`, `build_search_index(config, catalog)`
  - `src/assets_gen.py`: `generate_brand_assets(out_assets_dir, config) -> list[Path]`
  - `tools/validate_content.py` (`--root`, `--config`, `--no-strict-coverage`), `tools/add_poem.py` (`--root`, `--poet`, `--title`, `--year`, `--grades`, `--themes`, `--text`/`--text-file`, `--analysis-*`, `--strict-coverage`)
- **T04 (`static/styles.css`, `static/app.js`, `static/trainer.js`, `static/search.js`):**
  - HTML-атрибуты: `html[data-theme="light|sepia|dark"]`, `html[data-font-size="sm|md|lg|xl"]`, `meta[name="stihoteka-base-path"]`, `meta[name="theme-color"]`; в `<head>` инлайн-чтение `stihoteka:theme` и `stihoteka:fontSize` для 0-FOUC.
  - Шапка и навигация: `.site-header`, `.site-header-inner`, `.brand`/`.brand-mark`, `[data-nav-toggle]`, `.site-nav[data-nav-menu]`, `.nav-link`, `[data-fav-count]` (`.fav-count-badge`), `[data-offline-banner]`.
  - Панель чтения: `.reading-toolbar`, `[data-theme-btn="light|sepia|dark"]`, `[data-font-btn="sm|md|lg|xl"]`, `[data-font-step="dec|inc"]`, `[data-fav-toggle]` (+ `[data-fav-label]`), `[data-copy-poem]`, `[data-print-poem]`.
  - Страница стиха: `[data-poem-root data-poem-id data-poem-title data-poem-poet data-poem-url data-poem-first-line data-poem-lines]`, `<script type="application/json" id="poem-data">` (`{id, title, poet, stanzas}`), `.poem-sheet`/`.poem-sheet-head`/`.poem-poet`/`.poem-text`/`.poem-stanza`/`.poem-line`/`.poem-year-sign`, `[data-learned-badge]`, `#trainer[data-trainer-root]`, `.analysis-card`/`.analysis-grid`/`.devices-list`/`.memorize-tip`, `.faq-section`/`.faq-list`/`.faq-item`/`.faq-answer`, `.related-section`, `.ad-slot`.
  - Главная и хабы: `.hero`/`.hero-grid`, `[data-poem-of-day]` (`.poem-of-day`), `form[data-quick-search]` (`input[name="q"]`, `[data-quick-search-results]`), `.card-grid`/`.card`/`.chip-list`/`.chip`, `.alphabet-nav`/`.alphabet-link`/`.alphabet-group`/`.alphabet-letter`.
  - Поиск и Избранное: `[data-search-app]` (`[data-search-input]`, `[data-filter-poet|grade|theme|length]`, `[data-search-reset]`, `[data-search-status]`, `[data-search-results]`), `[data-favorites-list]`, `[data-favorites-summary]`, `[data-favorites-clear]`.
  - JS API: `window.Stihoteka` (`KEYS`, `storage`, `getBasePath`, `resolveUrl`, `escapeHtml`, `pluralizeRu`, `loadSearchIndex`, `showToast`, `applyTheme`, `applyFontSize`, `getFavorites`, `isFavorite`, `toggleFavorite`, `getProgress`, `isPoemLearned`, `setPoemLearned`, `syncLearnedBadges`).
- **T02:** `data/poets.json` (14 поэтов, `death_year <= 1953`), `data/themes.json` (18 тем), `data/grades.json` (`1-klass`..`11-klass`), `data/poems/{pushkin,lermontov,tyutchev,fet,nekrasov,krylov,tolstoy-a-k}.json` (35 стихов).
- **T03:** `data/poems/{esenin,blok,tsvetaeva,mayakovsky,bunin,pleshcheev,nikitin}.json` (35 стихов). Итого в каталоге 70 стихов, `tools/validate_content.py` — 0 ошибок.
- **T05:** `build.build_site(root, out_dir=None, config_path=None) -> dict`, `build.BuildValidationError`, CLI `python build.py [--out dist] [--config site.json]`; `src/templates.py` (рендер всех 125 страниц, JSON-LD, FAQPage, 0-FOUC head, условные аналитика/реклама); `.github/workflows/pages.yml`, `docs/deploy-and-seo.md`, `tests/test_site_build.py`.
