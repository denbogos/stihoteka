window.STATE =
{
  "version": 2,
  "slug": "stihoteka",
  "dir": "2026-12-13-stihoteka--wip",
  "title": "Стихотека — библиотека классической поэзии",
  "mode": "interview",
  "depth": "normal",
  "tier": "T2",
  "briefFile": "2026-12-13-brief.md",
  "memoryFile": "AGENTS.md",
  "memoryOwner": "autopilot",
  "skillDir": "C:/Users/denbogos/.gemini/config/skills/autopilot",
  "baseCommit": null,
  "startedAt": "2026-12-13T10:19:23+03:00",
  "updatedAt": "2026-12-13T10:25:31+03:00",
  "finishedAt": null,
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
      "status": "active",
      "startedAt": "2026-12-13T10:25:31+03:00"
    },
    {
      "id": "review",
      "status": "pending"
    },
    {
      "id": "final",
      "status": "pending"
    }
  ],
  "requirements": {
    "total": 15,
    "done": 0,
    "inTicket": 15,
    "inSpec": 0,
    "placeholder": 0,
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
      "status": "pending",
      "retries": 0,
      "repairs": 0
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
      "status": "pending",
      "retries": 0,
      "repairs": 0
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
      "status": "pending",
      "retries": 0,
      "repairs": 0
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
      "status": "pending",
      "retries": 0,
      "repairs": 0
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
      "status": "pending",
      "retries": 0,
      "repairs": 0
    }
  ],
  "tests": null,
  "debt": {
    "placeholders": [],
    "assumptions": [],
    "emptyEnv": []
  },
  "additions": [],
  "coverage": {
    "found": 11,
    "fixed": 11,
    "deferred": 0,
    "items": []
  },
  "concerns": [],
  "blind": null,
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
    "2026-12-13T10:25:31+03:00"
  ],
  "rev": 13,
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
    }
  ],
  "reqList": [
    {
      "id": "R01",
      "text": "«хочу сделать сайт про стихи» + «Библиотека классической поэзии + школьная программа и тематические подборки (Пушкин, Есенин, Лермонтов и др. — легально, общественное достояние, огромный SEO-спрос)»",
      "status": "in-ticket"
    },
    {
      "id": "R02",
      "text": "«Золотое ядро (60–80 главных стихов от 12–15 поэтов + все классы 1–11 + 15–20 тематических подборок): 100% выверенные канонические тексты и качественные разборы»",
      "status": "in-ticket"
    },
    {
      "id": "R03",
      "text": "«удобный конвейер добавления новых стихов до тысяч страниц»",
      "status": "in-ticket"
    },
    {
      "id": "R04",
      "text": "«краткий уникальный разбор к каждому стиху (тема, размер, год, класс)»",
      "status": "in-ticket"
    },
    {
      "id": "R05",
      "text": "«тренажёр заучивания наизусть (скрытие слов/строк)»",
      "status": "in-ticket"
    },
    {
      "id": "R06",
      "text": "«поиск по строчке и фильтрам (длина/тема/класс)»",
      "status": "in-ticket"
    },
    {
      "id": "R07",
      "text": "«режимы чтения (светлая/сепия/тёмная, шрифт, избранное, PWA)»",
      "status": "in-ticket"
    },
    {
      "id": "R08",
      "text": "«Книжно-журнальная классика («бумага и чернила»): тёплая светлая тема + сепия и тёмная тема, книжная антиква для стихов, чистый интерфейс для навигации и глубокий бордовый/золотистый акцент»",
      "status": "in-ticket"
    },
    {
      "id": "R09",
      "text": "««Стихотека» (содержит SEO-ключ «стих» + образ библиотеки; домен-ориентир вроде stihoteka.ru / stihoteka.online подставишь в конфиг после покупки)» + «если нужен домен, сделаю»",
      "status": "in-ticket"
    },
    {
      "id": "R10",
      "text": "«Статический генератор на Python (чистый HTML/CSS/JS + PWA + JSON-индекс поиска) с публикацией на GitHub Pages + твой кастомный домен»",
      "status": "in-ticket"
    },
    {
      "id": "R11",
      "text": "«ceo оптимизация» (ЧПУ, canonical, уникальные метатеги, sitemap.xml, robots.txt, OpenGraph, Schema.org CreativeWork/Person/BreadcrumbList/CollectionPage/WebSite, перелинковка)",
      "status": "in-ticket"
    },
    {
      "id": "R12",
      "text": "«добавить FAQ-блоки с разметкой FAQPage (год, размер, класс, тема)»",
      "status": "in-ticket"
    },
    {
      "id": "R13",
      "text": "«SEO-хабы по длине («короткие/длинные стихи») и алфавиту»",
      "status": "in-ticket"
    },
    {
      "id": "R14",
      "text": "«llms.txt для ИИ-поисковиков (Яндекс Нейро/ChatGPT)»",
      "status": "in-ticket"
    },
    {
      "id": "R15",
      "text": "«SEO-трафик из Яндекса и Google с заделом под будущую монетизацию (РСЯ/партнёрки)» + «конфиг-плейсхолдеры для Яндекс.Метрики, Вебмастера, Google Search Console и будущего рекламного слота (выключен по умолчанию)»",
      "status": "in-ticket"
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
    }
  },
  "result": null
}
