# 01 — Фундамент: конфиг, модель данных, валидатор, SEO-модуль и генератор ассетов

**Требования:** R02.1, R03, R03.1, R09, R10, R11, R12, R14, R15
**Зависит от:** —
**Зона:** `site.json` · `src/content.py` · `src/seo.py` · `src/assets_gen.py` · `tools/` · `tests/test_core.py`
**Волна:** 1
**Ревью:** да — фундамент
**Модель:** сильная

## Что должно заработать

Появляется единый конфиг `site.json` для бренда «Стихотека», домена, аналитики и рекламных слотов, слой загрузки и строгой валидации поэтического каталога (`src/content.py`), полный SEO-модуль (`src/seo.py` — URL, JSON-LD включая `FAQPage`, `sitemap.xml`, `robots.txt`, `llms.txt`, `search-index.json`), генератор иконок PWA и брендовой OG-картинки на чистом Python (`src/assets_gen.py`) и CLI-утилиты `tools/validate_content.py` и `tools/add_poem.py` для безопасного масштабирования каталога до тысяч стихов.

## Из брифа, дословно

> «удобный конвейер добавления новых стихов до тысяч страниц»
> ««Стихотека» (содержит SEO-ключ «стих» + образ библиотеки; домен-ориентир вроде stihoteka.ru / stihoteka.online подставишь в конфиг после покупки)»
> «Статический генератор на Python (чистый HTML/CSS/JS + PWA + JSON-индекс поиска) с публикацией на GitHub Pages + твой кастомный домен»
> «Расширенный SEO-максимум: добавить FAQ-блоки с разметкой FAQPage (год, размер, класс, тема), SEO-хабы по длине («короткие/длинные стихи») и алфавиту, llms.txt для ИИ-поисковиков (Яндекс Нейро/ChatGPT), + конфиг-плейсхолдеры для Яндекс.Метрики, Вебмастера, Google Search Console и будущего рекламного слота (выключен по умолчанию)»

## Разделы спецификации

Истории 3–5, 14–17, 19–20; Решения по реализации; `interfaces.md` §§1–4, §7.

## Критерии приёмки

- [ ] `site.json` содержит бренд «Стихотека», плейсхолдер `site_url: "https://stihoteka.example"`, пустой `cname`, пустые ключи аналитики/вебмастеров и `ad_slots_enabled: false`
- [ ] `src/content.py` загружает `site.json`, `data/poets.json`, `data/themes.json`, `data/grades.json` и `data/poems/*.json`, автоматически вычисляет `line_count`, `stanza_count`, `word_count`, `length_category` (`short` ≤12, `medium` 13–28, `long` ≥29), `reading_seconds`, `first_line`, `first_letter`
- [ ] `validate_catalog` отклоняет поэта с `death_year > 1954`, дубликаты `id`, битые ссылки на поэта/тему/класс, пустой текст или неполный разбор с понятными сообщениями на русском языке
- [ ] `src/seo.py` генерирует абсолютные/относительные URL с учётом `site_url` и `base_path`, валидный JSON-LD (`WebSite`, `BreadcrumbList`, `Person`, `CreativeWork`, `FAQPage`, `CollectionPage`), FAQ-пары (поэт, год, размер, класс, тема), `sitemap.xml`, `robots.txt`, `llms.txt` и `search-index.json`
- [ ] `src/assets_gen.py` на стандартной библиотеке Python создаёт валидные `icon.svg`, `favicon-48.png`, `icon-192.png`, `icon-512.png`, `og-image.png` (1200×630)
- [ ] `tools/add_poem.py` и `tools/validate_content.py` работают из CLI (добавление новой записи со слагом и валидацией; ненулевой код выхода при ошибке)
- [ ] `python -m unittest tests/test_core.py -v` проходит зелёным на синтетических фикстурах
