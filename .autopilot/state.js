window.STATE =
{
  "version": 2,
  "slug": "stihoteka",
  "dir": "2026-12-13-stihoteka",
  "title": "Стихотека — библиотека классической поэзии",
  "mode": "interview",
  "depth": "normal",
  "tier": "T2",
  "briefFile": "2026-12-13-brief.md",
  "memoryFile": "AGENTS.md",
  "memoryOwner": "autopilot",
  "skillDir": "C:/Users/denbogos/.gemini/config/skills/autopilot",
  "baseCommit": "b3d7f96",
  "startedAt": "2026-12-13T10:19:23+03:00",
  "updatedAt": "2026-12-13T11:11:37+03:00",
  "finishedAt": "2026-12-13T11:11:38+03:00",
  "stages": [
    {
      "id": "preflight",
      "status": "done",
      "startedAt": "2026-12-13T10:19:23+03:00",
      "finishedAt": "2026-12-13T10:19:39+03:00"
    },
    {
      "id": "manifest",
      "status": "done",
      "startedAt": "2026-12-13T10:19:39+03:00",
      "finishedAt": "2026-12-13T10:20:34+03:00"
    },
    {
      "id": "briefing",
      "status": "done",
      "startedAt": "2026-12-13T10:20:34+03:00",
      "finishedAt": "2026-12-13T10:20:35+03:00"
    },
    {
      "id": "spec",
      "status": "done",
      "startedAt": "2026-12-13T10:20:35+03:00",
      "finishedAt": "2026-12-13T10:24:05+03:00"
    },
    {
      "id": "plan",
      "status": "done",
      "startedAt": "2026-12-13T10:24:05+03:00",
      "finishedAt": "2026-12-13T10:25:31+03:00"
    },
    {
      "id": "build",
      "status": "done",
      "startedAt": "2026-12-13T10:25:31+03:00",
      "finishedAt": "2026-12-13T10:54:36+03:00"
    },
    {
      "id": "review",
      "status": "done",
      "startedAt": "2026-12-13T10:54:36+03:00",
      "finishedAt": "2026-12-13T11:06:13+03:00"
    },
    {
      "id": "final",
      "status": "done",
      "startedAt": "2026-12-13T11:06:13+03:00",
      "finishedAt": "2026-12-13T11:11:38+03:00"
    }
  ],
  "requirements": {
    "total": 15,
    "done": 14,
    "inTicket": 0,
    "inSpec": 0,
    "placeholder": 1,
    "deferred": 0,
    "dropped": 0
  },
  "tickets": [
    {
      "id": "01",
      "title": "Фундамент: конфиг, модель данных, валидатор, SEO-модуль и генератор ассетов",
      "requirements": [
        "R02.1",
        "R03",
        "R03.1",
        "R09",
        "R10",
        "R11",
        "R12",
        "R14",
        "R15"
      ],
      "blockedBy": [],
      "wave": 1,
      "zone": [
        "site.json",
        "src/content.py",
        "src/seo.py",
        "src/assets_gen.py",
        "tools/",
        "tests/test_core.py"
      ],
      "review": "да — фундамент",
      "model": "сильная",
      "status": "done",
      "startedAt": "2026-12-13T10:25:59+03:00",
      "finishedAt": "2026-12-13T10:37:19+03:00",
      "retries": 0,
      "repairs": 0,
      "tests": {
        "passed": 17,
        "failed": 0
      },
      "commit": "c1f3a87"
    },
    {
      "id": "02",
      "title": "Контентное ядро (часть 1): справочники и 35 стихов XIX века",
      "requirements": [
        "R01",
        "R02",
        "R02.1",
        "R04"
      ],
      "blockedBy": [
        "01"
      ],
      "wave": 2,
      "zone": [
        "data/poets.json",
        "data/themes.json",
        "data/grades.json",
        "data/poems/pushkin.json",
        "data/poems/lermontov.json",
        "data/poems/tyutchev.json",
        "data/poems/fet.json",
        "data/poems/nekrasov.json",
        "data/poems/krylov.json",
        "data/poems/tolstoy-a-k.json"
      ],
      "review": "нет",
      "model": "сильная",
      "status": "done",
      "startedAt": "2026-12-13T10:34:08+03:00",
      "finishedAt": "2026-12-13T10:43:44+03:00",
      "retries": 0,
      "repairs": 0,
      "tests": {
        "passed": 17,
        "failed": 0
      },
      "commit": "a475886"
    },
    {
      "id": "03",
      "title": "Контентное ядро (часть 2): 35 стихов Есенина, Блока, Цветаевой, Маяковского, Бунина, Плещеева, Никитина",
      "requirements": [
        "R01",
        "R02",
        "R02.1",
        "R04"
      ],
      "blockedBy": [
        "01"
      ],
      "wave": 2,
      "zone": [
        "data/poems/esenin.json",
        "data/poems/blok.json",
        "data/poems/tsvetaeva.json",
        "data/poems/mayakovsky.json",
        "data/poems/bunin.json",
        "data/poems/pleshcheev.json",
        "data/poems/nikitin.json"
      ],
      "review": "нет",
      "model": "сильная",
      "status": "done",
      "startedAt": "2026-12-13T10:34:08+03:00",
      "finishedAt": "2026-12-13T10:43:47+03:00",
      "retries": 0,
      "repairs": 0,
      "tests": {
        "passed": 17,
        "failed": 0
      },
      "commit": "165798a"
    },
    {
      "id": "04",
      "title": "Дизайн «бумага и чернила», режимы чтения, тренажёр заучивания и поиск",
      "requirements": [
        "R05",
        "R05.1",
        "R06",
        "R06.1",
        "R07",
        "R07.1",
        "R08",
        "A01",
        "A02"
      ],
      "blockedBy": [
        "01"
      ],
      "wave": 2,
      "zone": [
        "static/"
      ],
      "review": "нет",
      "model": "сильная",
      "status": "done",
      "startedAt": "2026-12-13T10:34:08+03:00",
      "finishedAt": "2026-12-13T10:43:02+03:00",
      "retries": 0,
      "repairs": 0,
      "tests": {
        "passed": 17,
        "failed": 0
      },
      "commit": "2d36970"
    },
    {
      "id": "05",
      "title": "Шаблоны страниц, сборщик dist/, PWA, GitHub Pages, инструкция и сквозные SEO-тесты",
      "requirements": [
        "R01",
        "R02",
        "R04",
        "R05",
        "R06",
        "R07",
        "R08",
        "R09",
        "R10",
        "R11",
        "R12",
        "R13",
        "R14",
        "R15",
        "A01",
        "A02",
        "A03"
      ],
      "blockedBy": [
        "01",
        "02",
        "03",
        "04"
      ],
      "wave": 3,
      "zone": [
        "src/templates.py",
        "build.py",
        ".github/",
        "docs/",
        "tests/test_site_build.py"
      ],
      "review": "нет",
      "model": "сильная",
      "status": "done",
      "startedAt": "2026-12-13T10:43:48+03:00",
      "finishedAt": "2026-12-13T10:54:32+03:00",
      "retries": 0,
      "repairs": 0,
      "tests": {
        "passed": 26,
        "failed": 0
      },
      "commit": "67ba3d5"
    },
    {
      "id": "F1",
      "title": "Исправления по итогам код-ревью ветки",
      "requirements": [
        "R02.1",
        "R07.1",
        "R08",
        "R09",
        "R11",
        "R12"
      ],
      "blockedBy": [],
      "wave": 4,
      "zone": [
        "src/seo.py",
        "src/content.py",
        "src/assets_gen.py",
        "src/templates.py",
        "build.py",
        "static/styles.css",
        "tests/test_core.py",
        "tests/test_site_build.py"
      ],
      "review": "да — ремонт ветки",
      "model": "сильная",
      "status": "done",
      "retries": 0,
      "repairs": 0,
      "startedAt": "2026-12-13T10:59:04+03:00",
      "finishedAt": "2026-12-13T11:06:09+03:00",
      "tests": {
        "passed": 32,
        "failed": 0
      },
      "commit": "d7a0218"
    }
  ],
  "tests": {
    "passed": 32,
    "failed": 0
  },
  "debt": {
    "placeholders": [
      "site.json: site_url=https://stihoteka.example и пустой cname (R09 — подставить купленный домен)",
      "site.json: пустые yandex_metrika_id, yandex_webmaster_verification, google_site_verification и ad_slots_enabled=false (R15 — вписать после подключения домена)"
    ],
    "assumptions": [],
    "emptyEnv": []
  },
  "additions": [
    "Чистая версия для печати стихотворения (@media print + кнопка печати) — ради R07",
    "Детерминированный блок «Стих дня» на главной — ради R01",
    "Инструкция по подключению домена, GitHub Pages, Вебмастера, Метрики и наполнению базы (docs/deploy-and-seo.md) — ради R09"
  ],
  "coverage": {
    "found": 11,
    "fixed": 11,
    "deferred": 0,
    "items": []
  },
  "concerns": [
    "src/seo.py:116 — build_poem_faq использует мужской род 'написал' (ошибка для Марины Цветаевой); заменить на нейтральное 'Автор стихотворения «…» — …'",
    "src/seo.py:230 — schema_poem содержит несуществующий https://schema.org/Poem в additionalType; убрать или заменить на валидный URI",
    "src/seo.py:26-29 — normalize_search_text оставляет пунктуацию в normalized_text, ломая поиск фразы без знаков препинания",
    "src/content.py:481-490 — проверка death_year <= 1954 зависит от корректности birth_year",
    "src/content.py:597-601 — строковое поле year пропускает годы 1955..1999",
    "src/assets_gen.py:386 — aria-label='Стихотека' захардкожен вместо config['brand_name']"
  ],
  "blind": {
    "checked": 16,
    "matched": 16,
    "mismatches": []
  },
  "beats": [
    "2026-12-13T10:19:23+03:00",
    "2026-12-13T10:19:39+03:00",
    "2026-12-13T10:20:31+03:00",
    "2026-12-13T10:20:34+03:00",
    "2026-12-13T10:20:35+03:00",
    "2026-12-13T10:24:01+03:00",
    "2026-12-13T10:24:05+03:00",
    "2026-12-13T10:25:15+03:00",
    "2026-12-13T10:25:18+03:00",
    "2026-12-13T10:25:19+03:00",
    "2026-12-13T10:25:27+03:00",
    "2026-12-13T10:25:31+03:00",
    "2026-12-13T10:25:56+03:00",
    "2026-12-13T10:25:59+03:00",
    "2026-12-13T10:34:03+03:00",
    "2026-12-13T10:34:07+03:00",
    "2026-12-13T10:34:08+03:00",
    "2026-12-13T10:37:19+03:00",
    "2026-12-13T10:37:22+03:00",
    "2026-12-13T10:43:02+03:00",
    "2026-12-13T10:43:05+03:00",
    "2026-12-13T10:43:44+03:00",
    "2026-12-13T10:43:47+03:00",
    "2026-12-13T10:43:48+03:00",
    "2026-12-13T10:54:32+03:00",
    "2026-12-13T10:54:35+03:00",
    "2026-12-13T10:54:36+03:00",
    "2026-12-13T10:59:00+03:00",
    "2026-12-13T10:59:03+03:00",
    "2026-12-13T10:59:04+03:00",
    "2026-12-13T11:04:04+03:00",
    "2026-12-13T11:04:08+03:00",
    "2026-12-13T11:06:09+03:00",
    "2026-12-13T11:06:13+03:00",
    "2026-12-13T11:09:56+03:00",
    "2026-12-13T11:11:34+03:00",
    "2026-12-13T11:11:37+03:00"
  ],
  "rev": 39,
  "waiting": null,
  "waits": [],
  "log": [
    {
      "t": "2026-12-13T10:19:23+03:00",
      "k": "init"
    },
    {
      "t": "2026-12-13T10:19:39+03:00",
      "k": "stage",
      "id": "manifest",
      "act": "start"
    },
    {
      "t": "2026-12-13T10:20:34+03:00",
      "k": "stage",
      "id": "briefing",
      "act": "start"
    },
    {
      "t": "2026-12-13T10:20:35+03:00",
      "k": "gate",
      "g": "G1",
      "ok": false,
      "open": 15,
      "total": 15
    },
    {
      "t": "2026-12-13T10:20:35+03:00",
      "k": "stage",
      "id": "spec",
      "act": "start"
    },
    {
      "t": "2026-12-13T10:24:01+03:00",
      "k": "gate",
      "g": "G2",
      "ok": true,
      "found": 11,
      "fixed": 11,
      "deferred": 0
    },
    {
      "t": "2026-12-13T10:24:01+03:00",
      "k": "gate",
      "g": "G1",
      "ok": true,
      "open": 0,
      "total": 15
    },
    {
      "t": "2026-12-13T10:24:05+03:00",
      "k": "stage",
      "id": "plan",
      "act": "start"
    },
    {
      "t": "2026-12-13T10:25:15+03:00",
      "k": "tier",
      "v": "T2"
    },
    {
      "t": "2026-12-13T10:25:18+03:00",
      "k": "tickets",
      "n": 5
    },
    {
      "t": "2026-12-13T10:25:19+03:00",
      "k": "gate",
      "g": "G3",
      "ok": true,
      "problems": 0
    },
    {
      "t": "2026-12-13T10:25:31+03:00",
      "k": "stage",
      "id": "build",
      "act": "start"
    },
    {
      "t": "2026-12-13T10:25:59+03:00",
      "k": "ticket",
      "ids": [
        "01"
      ],
      "act": "start"
    },
    {
      "t": "2026-12-13T10:34:03+03:00",
      "k": "ticket",
      "ids": [
        "01"
      ],
      "act": "done",
      "tests": {
        "passed": 17,
        "failed": 0
      }
    },
    {
      "t": "2026-12-13T10:34:07+03:00",
      "k": "add",
      "key": "debt.placeholders",
      "n": 2
    },
    {
      "t": "2026-12-13T10:34:07+03:00",
      "k": "ticket",
      "ids": [
        "01"
      ],
      "act": "review"
    },
    {
      "t": "2026-12-13T10:34:08+03:00",
      "k": "ticket",
      "ids": [
        "02",
        "03",
        "04"
      ],
      "act": "start"
    },
    {
      "t": "2026-12-13T10:37:19+03:00",
      "k": "ticket",
      "ids": [
        "01"
      ],
      "act": "done",
      "tests": {
        "passed": 17,
        "failed": 0
      }
    },
    {
      "t": "2026-12-13T10:37:22+03:00",
      "k": "add",
      "key": "concerns",
      "n": 6
    },
    {
      "t": "2026-12-13T10:43:02+03:00",
      "k": "ticket",
      "ids": [
        "04"
      ],
      "act": "done",
      "tests": {
        "passed": 17,
        "failed": 0
      }
    },
    {
      "t": "2026-12-13T10:43:05+03:00",
      "k": "add",
      "key": "additions",
      "n": 2
    },
    {
      "t": "2026-12-13T10:43:44+03:00",
      "k": "ticket",
      "ids": [
        "02"
      ],
      "act": "done",
      "tests": {
        "passed": 17,
        "failed": 0
      }
    },
    {
      "t": "2026-12-13T10:43:47+03:00",
      "k": "ticket",
      "ids": [
        "03"
      ],
      "act": "done",
      "tests": {
        "passed": 17,
        "failed": 0
      }
    },
    {
      "t": "2026-12-13T10:43:48+03:00",
      "k": "ticket",
      "ids": [
        "05"
      ],
      "act": "start"
    },
    {
      "t": "2026-12-13T10:54:32+03:00",
      "k": "ticket",
      "ids": [
        "05"
      ],
      "act": "done",
      "tests": {
        "passed": 26,
        "failed": 0
      }
    },
    {
      "t": "2026-12-13T10:54:35+03:00",
      "k": "add",
      "key": "additions",
      "n": 1
    },
    {
      "t": "2026-12-13T10:54:36+03:00",
      "k": "stage",
      "id": "review",
      "act": "start"
    },
    {
      "t": "2026-12-13T10:59:00+03:00",
      "k": "tickets",
      "n": 6
    },
    {
      "t": "2026-12-13T10:59:03+03:00",
      "k": "add",
      "key": "report",
      "n": 4
    },
    {
      "t": "2026-12-13T10:59:04+03:00",
      "k": "ticket",
      "ids": [
        "F1"
      ],
      "act": "start"
    },
    {
      "t": "2026-12-13T11:04:04+03:00",
      "k": "ticket",
      "ids": [
        "F1"
      ],
      "act": "done",
      "tests": {
        "passed": 32,
        "failed": 0
      }
    },
    {
      "t": "2026-12-13T11:04:08+03:00",
      "k": "ticket",
      "ids": [
        "F1"
      ],
      "act": "review"
    },
    {
      "t": "2026-12-13T11:06:09+03:00",
      "k": "ticket",
      "ids": [
        "F1"
      ],
      "act": "done",
      "tests": {
        "passed": 32,
        "failed": 0
      }
    },
    {
      "t": "2026-12-13T11:06:13+03:00",
      "k": "stage",
      "id": "final",
      "act": "start"
    },
    {
      "t": "2026-12-13T11:09:56+03:00",
      "k": "gate",
      "g": "G4",
      "ok": true,
      "checked": 16,
      "matched": 16
    },
    {
      "t": "2026-12-13T11:11:34+03:00",
      "k": "tests",
      "passed": 32,
      "failed": 0
    },
    {
      "t": "2026-12-13T11:11:37+03:00",
      "k": "finish",
      "result": "Собрана «Стихотека»: 70 канонических стихов 14 поэтов, 11 классов, 18 подборок, SEO-максимум, тренажёр заучивания и PWA (125 страниц, 32/32 теста)",
      "problems": 0
    }
  ],
  "reqList": [
    {
      "id": "R01",
      "text": "«хочу сделать сайт про стихи» + «Библиотека классической поэзии + школьная программа и тематические подборки (Пушкин, Есенин, Лермонтов и др. — легально, общественное достояние, огромный SEO-спрос)»",
      "status": "done"
    },
    {
      "id": "R02",
      "text": "«Золотое ядро (60–80 главных стихов от 12–15 поэтов + все классы 1–11 + 15–20 тематических подборок): 100% выверенные канонические тексты и качественные разборы»",
      "status": "done"
    },
    {
      "id": "R03",
      "text": "«удобный конвейер добавления новых стихов до тысяч страниц»",
      "status": "done"
    },
    {
      "id": "R04",
      "text": "«краткий уникальный разбор к каждому стиху (тема, размер, год, класс)»",
      "status": "done"
    },
    {
      "id": "R05",
      "text": "«тренажёр заучивания наизусть (скрытие слов/строк)»",
      "status": "done"
    },
    {
      "id": "R06",
      "text": "«поиск по строчке и фильтрам (длина/тема/класс)»",
      "status": "done"
    },
    {
      "id": "R07",
      "text": "«режимы чтения (светлая/сепия/тёмная, шрифт, избранное, PWA)»",
      "status": "done"
    },
    {
      "id": "R08",
      "text": "«Книжно-журнальная классика («бумага и чернила»): тёплая светлая тема + сепия и тёмная тема, книжная антиква для стихов, чистый интерфейс для навигации и глубокий бордовый/золотистый акцент»",
      "status": "done"
    },
    {
      "id": "R09",
      "text": "««Стихотека» (содержит SEO-ключ «стих» + образ библиотеки; домен-ориентир вроде stihoteka.ru / stihoteka.online подставишь в конфиг после покупки)» + «если нужен домен, сделаю»",
      "status": "done"
    },
    {
      "id": "R10",
      "text": "«Статический генератор на Python (чистый HTML/CSS/JS + PWA + JSON-индекс поиска) с публикацией на GitHub Pages + твой кастомный домен»",
      "status": "done"
    },
    {
      "id": "R11",
      "text": "«ceo оптимизация» (ЧПУ, canonical, уникальные метатеги, sitemap.xml, robots.txt, OpenGraph, Schema.org CreativeWork/Person/BreadcrumbList/CollectionPage/WebSite, перелинковка)",
      "status": "done"
    },
    {
      "id": "R12",
      "text": "«добавить FAQ-блоки с разметкой FAQPage (год, размер, класс, тема)»",
      "status": "done"
    },
    {
      "id": "R13",
      "text": "«SEO-хабы по длине («короткие/длинные стихи») и алфавиту»",
      "status": "done"
    },
    {
      "id": "R14",
      "text": "«llms.txt для ИИ-поисковиков (Яндекс Нейро/ChatGPT)»",
      "status": "done"
    },
    {
      "id": "R15",
      "text": "«SEO-трафик из Яндекса и Google с заделом под будущую монетизацию (РСЯ/партнёрки)» + «конфиг-плейсхолдеры для Яндекс.Метрики, Вебмастера, Google Search Console и будущего рекламного слота (выключен по умолчанию)»",
      "status": "placeholder",
      "why": "реальные ID Метрики, Вебмастера, GSC и рекламные коды впишет пользователь после регистрации домена"
    }
  ],
  "gates": {
    "G1": {
      "ok": true,
      "at": "2026-12-13T10:24:01+03:00",
      "open": 0,
      "total": 15
    },
    "G2": {
      "ok": true,
      "at": "2026-12-13T10:24:01+03:00",
      "found": 11,
      "fixed": 11,
      "deferred": 0
    },
    "G3": {
      "ok": true,
      "at": "2026-12-13T10:25:19+03:00",
      "problems": 0
    },
    "G4": {
      "ok": true,
      "at": "2026-12-13T11:09:56+03:00",
      "checked": 16,
      "matched": 16
    }
  },
  "result": "Собрана «Стихотека»: 70 канонических стихов 14 поэтов, 11 классов, 18 подборок, SEO-максимум, тренажёр заучивания и PWA (125 страниц, 32/32 теста)",
  "report": [
    "Валидатор контента (src/content.py): проверка death_year <= 1954 срабатывает вместе с проверкой birth_year — при битом birth_year сообщение про авторское право показывается после починки birth_year",
    "Service Worker (build.py): фоновое обновление статики при попадании в кэш стоит обернуть в event.waitUntil для ещё большей надёжности в мобильных браузерах",
    "Тесты сборки (tests/test_site_build.py): сценарий GitHub Pages с непустым base_path (например /stihoteka без своего домена) полезно закрепить отдельным тестом",
    "Доступность быстрого поиска (static/search.js): выпадающие подсказки на главной можно довести до строгого ARIA-паттерна combobox/listbox/option"
  ],
  "blindRounds": 1
}
