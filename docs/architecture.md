# Архитектура «Стихотеки»

Статический генератор на Python 3.11+ (без внешних зависимостей) и клиентский слой на vanilla CSS/ES6.

## Поток данных и сборки

```text
site.json + data/{poets,themes,grades}.json + data/poems/*.json
        │
        ▼
  src/content.py          (загрузка, вычисление метрик, валидация)
        │
        ├──▶ src/seo.py        (URL, JSON-LD, FAQ, sitemap, robots, llms.txt, search-index)
        ├──▶ src/assets_gen.py (SVG/PNG-ассеты бренда)
        └──▶ src/templates.py  (HTML-страницы и условные блоки аналитики/рекламы)
                │
                ▼
            build.py (+ static/*) ──▶ dist/
```

1. `load_site_config` и `load_catalog` читают `site.json` и `data/*`, нормализуют переводы строк, строят `Catalog` со словарями быстрого доступа и считают метрики (`line_count`, `stanza_count`, `word_count`, `length_category`, `reading_seconds`, `first_line`, `first_letter`).
2. `validate_catalog(..., strict_coverage=True)` проверяет схему конфигурации, правовой барьер `death_year <= 1954`, уникальность ID, целостность ссылок, полноту разборов и покрытие всех 11 классов и 18 тем. При ошибках `build_site` бросает `BuildValidationError`.
3. `build_site` очищает целевую папку (`dist/` по умолчанию), генерирует ассеты бренда, копирует `static/` в `dist/assets/`, рендерит все HTML-страницы и корневые SEO/PWA-артефакты (`search-index.json`, `sitemap.xml`, `robots.txt`, `llms.txt`, `manifest.webmanifest`, `sw.js` с хешем сборки и `CNAME` при непустом `cname`).
4. Деплой в GitHub Pages описан в `.github/workflows/pages.yml`: прогон `python build.py` и `python -m unittest discover -s tests`, публикация `dist/`.

## Границы модулей

| Модуль / папка | Зона ответственности | Ключевые интерфейсы и инварианты |
|---|---|---|
| `site.json` | Единая конфигурация бренда, домена (`site_url`, `base_path`, `cname`), цветов PWA, аналитики и рекламных слотов | Пустые ключи `analytics` и `monetization` (`ad_slots_enabled: false`) не добавляют трекеры и слоты в HTML |
| `src/content.py` | Загрузка каталога, метрики стихов, транслитерация и валидация | `PUBLIC_DOMAIN_MAX_DEATH_YEAR = 1954`, `LENGTH_BOUNDS` (`short`: 1–12, `medium`: 13–28, `long`: ≥29 строк), `Catalog`, `load_site_config`, `load_catalog`, `validate_catalog`, `compute_poem_metrics`, `slugify_ru` |
| `src/seo.py` | URL с учётом `base_path`, `Schema.org` JSON-LD, FAQ, текстовые/XML-индексы | `build_url`, `build_poem_faq`, `render_json_ld` (безопасное экранирование `</script>`), `schema_{website,breadcrumbs,poet,poem,faq,collection}`, `render_sitemap_xml`, `render_robots_txt`, `render_llms_txt`, `build_search_index` (`ё→е`) |
| `src/assets_gen.py` | Программная генерация растровых и векторных ассетов на stdlib (`zlib`, `struct`) | `generate_brand_assets` → `icon.svg`, `favicon-48.png`, `icon-192.png`, `icon-512.png`, `og-image.png` (1200×630) |
| `src/templates.py` и `build.py` | Рендеринг HTML, PWA-манифеста и Service Worker, оркестрация сборки | `build_site(root, out_dir, config_path)`, CLI `--out` / `--config`, инлайн-восстановление темы/шрифта в `<head>` (0-FOUC) |
| `static/styles.css` | Дизайн-система («бумага и чернила»): `light`, `sepia`, `dark`, типографика, печать | Тач-цели `≥44px`, без горизонтального скролла на `375px`, `@media print`, скрытие пустых `.ad-slot` |
| `static/app.js` | Базовый UI, хранение состояния, «Стих дня», Service Worker | `window.Stihoteka` (`KEYS`, `storage`, `applyTheme`, `applyFontSize`, избранное, прогресс, `loadSearchIndex`, `showToast`) |
| `static/trainer.js` | Тренажёр заучивания наизусть на странице стихотворения | Режимы `words25`, `words50`, `lineEnds`, `all`, выбор строф, подсказка кликом по слову, «следующая строка», статус «Выучено» |
| `static/search.js` | Клиентский поиск по `search-index.json` и быстрый поиск на главной | Нормализация `ё→е`, фильтры `poet`, `grade`, `theme`, `length`, синхронизация URL query |
| `tools/` | Обслуживание каталога из CLI | `validate_content.py` (`--root`, `--config`, `--no-strict-coverage`), `add_poem.py` (добавление в `data/poems/<poet_id>.json`) |

### Карта маршрутов в `dist/`

- Страницы (125 при текущем каталоге): `/`, `/poets/`, `/poets/<poet_id>/`, `/poems/<poem_id>/`, `/themes/`, `/themes/<theme_id>/`, `/grades/`, `/grades/<n>-klass/`, `/length/`, `/length/{korotkie,srednie,dlinnye}/`, `/alphabet/`, `/search/`, `/favorites/`, `/404.html`.
- В `sitemap.xml` включаются все страницы кроме `/404.html` (124 URL).
- Корневые артефакты: `/sitemap.xml`, `/robots.txt`, `/llms.txt`, `/manifest.webmanifest`, `/sw.js`, `/search-index.json`, `/CNAME` (опционально) и `/assets/*`.

## DOM-контракты (HTML ↔ JS)

- **Тема, шрифт и базовый путь:** `html[data-theme="light|sepia|dark"]`, `html[data-font-size="sm|md|lg|xl"]`, `meta[name="stihoteka-base-path"]` (префикс для `fetch('/search-index.json')` и переходов), `meta[name="theme-color"]`.
- **Ключи `localStorage`:** `stihoteka:theme`, `stihoteka:fontSize`, `stihoteka:favorites`, `stihoteka:progress` (через безопасную обёртку `window.Stihoteka.storage` с фолбэком в память).
- **Шапка и навигация:** `.site-header`, `[data-nav-toggle]`, `.site-nav[data-nav-menu]`, `[data-fav-count]`, `[data-offline-banner]`.
- **Панель чтения:** `.reading-toolbar`, `[data-theme-btn="light|sepia|dark"]`, `[data-font-btn="sm|md|lg|xl"]`, `[data-font-step="dec|inc"]`, `[data-fav-toggle]` (с `[data-fav-label]`), `[data-copy-poem]`, `[data-print-poem]`.
- **Страница стихотворения:** `[data-poem-root]` (`data-poem-id`, `data-poem-title`, `data-poem-poet`, `data-poem-url`, `data-poem-first-line`, `data-poem-lines`), `<script type="application/json" id="poem-data">` (`{id, title, poet, stanzas}` — источник данных для тренажёра без парсинга DOM), `[data-learned-badge]`, `#trainer[data-trainer-root]`.
- **Главная, поиск и избранное:** `[data-poem-of-day]`, `form[data-quick-search]` (`input[name="q"]`, `[data-quick-search-results]`), `[data-search-app]` (`[data-search-input]`, `[data-filter-poet|grade|theme|length]`, `[data-search-reset]`, `[data-search-status]`, `[data-search-results]`), `[data-favorites-list]`, `[data-favorites-summary]`, `[data-favorites-clear]`.
