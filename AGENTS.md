# Стихотека

Статический сайт русской классической поэзии в общественном достоянии для чтения, школьной подготовки и заучивания наизусть.

## Команды

| Команда | Что делает |
|---------|------------|
| `python tools/validate_content.py` | Проверить каталог (47 поэтов, 18 тем, 11 классов, 273 стиха) |
| `python build.py` | Собрать сайт в `dist/` (361 страница, 360 URL в `sitemap.xml`) |
| `python -m unittest discover -s tests -v` | Запустить все тесты (34 passed) |
| `python -m unittest tests/test_core.py -v` | Прогнать модульные тесты каталога, SEO и ассетов |
| `python -m unittest tests/test_site_build.py -v` | Прогнать интеграционные тесты сборки, маршрутов и ссылок |
| `python -m http.server -d dist 8080` | Локальный просмотр собранного сайта на `http://localhost:8080/` |
| `python tools/add_poem.py --help` | Справка CLI по добавлению стихотворения в каталог |

## Где что

- `site.json` — единый конфиг бренда, домена (`site_url`, `base_path`, `cname`), аналитики и рекламных слотов.
- `data/` — база контента: `poets.json`, `themes.json`, `grades.json` и тексты/разборы в `poems/<poet_id>.json`.
- `src/` — ядро генератора: `content.py` (загрузка/метрики/валидация), `seo.py`, `assets_gen.py`, `templates.py`.
- `build.py` — точка входа сборки в `dist/` (HTML-страницы, `sitemap.xml`, `robots.txt`, `llms.txt`, `sw.js`, `search-index.json`).
- `static/` — клиентский CSS и vanilla JS (`styles.css`, `app.js`, `trainer.js`, `search.js`), копируются в `dist/assets/`.
- `tools/` и `tests/` — CLI (`validate_content.py`, `add_poem.py`) и тесты (`test_core.py`, `test_site_build.py`).
- Документация: архитектура — `docs/architecture.md`, ADR — `docs/adr/`, деплой и SEO — `docs/deploy-and-seo.md`, глоссарий — `CONTEXT.md`.

## Подводные камни

- Только Python 3.11+ (стандартная библиотека) и vanilla HTML/CSS/ES6 — без `pip install`, Node.js и бандлеров.
- Правовой барьер в `src/content.py`: каждый поэт в `data/poets.json` обязан иметь `death_year <= 1954` (общественное достояние РФ).
- `site.json` управляет доменом, `CNAME`, счётчиками и рекламными слотами: при пустых ключах трекеры и реклама не попадают в HTML.
- Папка `dist/` в `.gitignore` и не коммитится — перед проверкой или публикацией собирается командой `python build.py`.
- На этой Windows-машине `git.exe` находится в `C:\Users\denbogos\tools\git\cmd` (добавить в `PATH`, если не найден).
