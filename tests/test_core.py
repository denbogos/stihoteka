"""Юнит- и интеграционные тесты фундамента: конфиг, контент, SEO, ассеты, CLI."""

from __future__ import annotations

import json
import re
import struct
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

from src.assets_gen import generate_brand_assets, generate_favicon_ico

from src.content import (
    LENGTH_BOUNDS,
    PUBLIC_DOMAIN_MAX_DEATH_YEAR,
    Catalog,
    compute_poem_metrics,
    load_catalog,
    load_site_config,
    slugify_ru,
    validate_catalog,
)
from src.seo import (
    build_poem_faq,
    build_search_index,
    build_url,
    render_json_ld,
    render_llms_txt,
    render_robots_txt,
    render_sitemap_xml,
    schema_breadcrumbs,
    schema_collection,
    schema_faq,
    schema_poem,
    schema_poet,
    schema_website,
)
from tools.import_wikisource import (
    clean_poem_title,
    clean_wikisource_poem,
    extract_year_from_wikitext,
    is_pre_reform_orthography,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def make_sample_config() -> dict:
    return {
        "brand_name": "Стихотека",
        "tagline": "Библиотека русской классической поэзии",
        "site_url": "https://stihoteka.example",
        "base_path": "",
        "cname": "",
        "language": "ru",
        "locale": "ru_RU",
        "theme_color": "#7A1F2B",
        "background_color": "#FAF6EE",
        "copyright_note": "Общественное достояние",
        "analytics": {
            "yandex_metrika_id": "",
            "yandex_webmaster_verification": "",
            "google_site_verification": "",
        },
        "monetization": {
            "ad_slots_enabled": False,
            "ad_provider": "rsya",
            "slots": {
                "poem_below_text": "",
                "hub_mid_feed": "",
            },
        },
    }


def make_sample_poet(poet_id: str = "pushkin", death_year: int = 1837) -> dict:
    return {
        "id": poet_id,
        "name": "Александр Сергеевич Пушкин",
        "short_name": "А. С. Пушкин",
        "genitive_name": "Александра Пушкина",
        "birth_year": 1799,
        "death_year": death_year,
        "era": "Золотой век",
        "bio_short": "Великий русский поэт, создатель современного литературного языка.",
        "bio_full": "Александр Сергеевич Пушкин (1799–1837) — основоположник новой русской литературы.",
        "seo_description": "Стихотворения Александра Пушкина с разборами и тренажёром.",
    }


def make_sample_theme(theme_id: str = "pro-zimu", title: str = "Стихи про зиму") -> dict:
    return {
        "id": theme_id,
        "title": title,
        "h1": title,
        "description": "Подборка классических стихов о зимней природе.",
        "seo_title": f"{title} — Стихотека",
        "seo_description": "Читайте лучшие классические стихи про зиму с разборами.",
        "intro": "Зимние пейзажи занимают особое место в русской поэзии.",
    }


def make_sample_grades(count: int = 11) -> list[dict]:
    grades = []
    for n in range(1, count + 1):
        grades.append(
            {
                "id": f"{n}-klass",
                "grade": n,
                "title": f"Стихи для {n} класса",
                "h1": f"Стихи для {n} класса по школьной программе",
                "seo_title": f"Стихи для {n} класса — Стихотека",
                "seo_description": f"Список классических стихотворений для {n} класса.",
                "intro": f"Подборка стихов школьной программы {n} класса.",
            }
        )
    return grades


def make_sample_poem(
    poem_id: str = "zimnee-utro",
    poet_id: str = "pushkin",
    title: str = "Зимнее утро",
    text: str | None = None,
    grades: list[int] | None = None,
    themes: list[str] | None = None,
) -> dict:
    if text is None:
        text = (
            "Мороз и солнце; день чудесный!\n"
            "Ещё ты дремлешь, друг прелестный —\n"
            "Пора, красавица, проснись:\n"
            "Открой сомкнуты негой взоры\n"
            "Навстречу северной Авроры,\n"
            "Звездою севера явись!\n\n"
            "Вечор, ты помнишь, вьюга злилась,\n"
            "На мутном небе мгла носилась;\n"
            "Луна, как бледное пятно,\n"
            "Сквозь тучи мрачные желтела,\n"
            "И ты печальная сидела —\n"
            "А нынче... погляди в окно:"
        )
    return {
        "id": poem_id,
        "poet_id": poet_id,
        "title": title,
        "year": 1829,
        "text": text,
        "grades": grades if grades is not None else [3, 6],
        "themes": themes if themes is not None else ["pro-zimu"],
        "featured": True,
        "analysis": {
            "theme": "Красота солнечного зимнего утра и радость жизни.",
            "idea": "Природа способна пробуждать светлые чувства после ненастья.",
            "meter": "Четырёхстопный ямб",
            "rhyme": "Смешанная (парная и опоясывающая)",
            "summary": "Лирический герой любуется ясным морозным утром после вчерашней вьюги.",
            "devices": ["антитеза", "эпитеты", "олицетворение"],
            "memorize_tip": "Запоминайте по контрасту: сначала солнечное утро, затем воспоминание о вьюге.",
        },
    }


def write_synthetic_workspace(
    root: Path,
    *,
    config: dict | None = None,
    poets: list[dict] | None = None,
    themes: list[dict] | None = None,
    grades: list[dict] | None = None,
    poems_by_file: dict[str, list[dict]] | None = None,
) -> None:
    (root / "data" / "poems").mkdir(parents=True, exist_ok=True)
    (root / "site.json").write_text(
        json.dumps(config or make_sample_config(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (root / "data" / "poets.json").write_text(
        json.dumps(poets if poets is not None else [make_sample_poet()], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (root / "data" / "themes.json").write_text(
        json.dumps(themes if themes is not None else [make_sample_theme()], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (root / "data" / "grades.json").write_text(
        json.dumps(grades if grades is not None else make_sample_grades(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    poems_map = (
        poems_by_file
        if poems_by_file is not None
        else {"pushkin.json": [make_sample_poem(grades=list(range(1, 12)))]}
    )
    for filename, items in poems_map.items():
        (root / "data" / "poems" / filename).write_text(
            json.dumps(items, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )


class TestSiteConfigAndContent(unittest.TestCase):
    def test_project_site_json_schema_and_placeholders(self) -> None:
        config = load_site_config(PROJECT_ROOT)
        self.assertEqual(config["brand_name"], "Стихотека")
        self.assertTrue(config["site_url"].startswith(("http://", "https://")))
        self.assertTrue(config["base_path"] == "" or config["base_path"].startswith("/"))
        self.assertIsInstance(config["cname"], str)
        self.assertEqual(config["language"], "ru")
        self.assertEqual(config["locale"], "ru_RU")
        self.assertEqual(config["theme_color"], "#7A1F2B")
        self.assertEqual(config["background_color"], "#FAF6EE")
        self.assertEqual(config["analytics"]["yandex_metrika_id"], "")
        self.assertEqual(config["analytics"]["yandex_webmaster_verification"], "")
        self.assertEqual(config["analytics"]["google_site_verification"], "")
        self.assertFalse(config["monetization"]["ad_slots_enabled"])
        self.assertEqual(config["monetization"]["slots"]["poem_below_text"], "")
        self.assertEqual(config["monetization"]["slots"]["hub_mid_feed"], "")

    def test_slugify_ru_transliteration_is_deterministic_kebab_case(self) -> None:
        self.assertEqual(slugify_ru("Зимнее утро"), "zimnee-utro")
        self.assertEqual(slugify_ru("У лукоморья дуб зелёный…"), "u-lukomorya-dub-zelenyy")
        self.assertEqual(slugify_ru("Я помню чудное мгновенье!"), "ya-pomnyu-chudnoe-mgnovene")
        self.assertEqual(slugify_ru("  Щётка, чай и ёж — 1829  "), "shchetka-chay-i-ezh-1829")

    def test_compute_poem_metrics_lengths_and_boundaries(self) -> None:
        self.assertEqual(PUBLIC_DOMAIN_MAX_DEATH_YEAR, 1954)
        self.assertEqual(LENGTH_BOUNDS["short"], (1, 12))
        self.assertEqual(LENGTH_BOUNDS["medium"], (13, 28))

        short_text = "\n".join(f"Строка {i} стиха" for i in range(1, 13))
        short_m = compute_poem_metrics(short_text)
        self.assertEqual(short_m["line_count"], 12)
        self.assertEqual(short_m["stanza_count"], 1)
        self.assertEqual(short_m["length_category"], "short")
        self.assertEqual(short_m["first_line"], "Строка 1 стиха")
        self.assertEqual(short_m["first_letter"], "С")
        self.assertGreaterEqual(short_m["word_count"], 24)
        self.assertGreaterEqual(short_m["reading_seconds"], 10)

        medium_text = "\n".join(f"Линия {i}" for i in range(1, 14)) + "\n\n" + "\n".join(f"Линия {i}" for i in range(14, 29))
        medium_m = compute_poem_metrics(medium_text)
        self.assertEqual(medium_m["line_count"], 28)
        self.assertEqual(medium_m["stanza_count"], 2)
        self.assertEqual(medium_m["length_category"], "medium")

        long_text = "\n".join(f"Строчка {i}" for i in range(1, 30))
        long_m = compute_poem_metrics(long_text)
        self.assertEqual(long_m["line_count"], 29)
        self.assertEqual(long_m["length_category"], "long")

    def test_load_catalog_populates_metrics_and_indexes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_synthetic_workspace(root)
            catalog = load_catalog(root)
            self.assertIsInstance(catalog, Catalog)
            self.assertIn("pushkin", catalog.poets_by_id)
            self.assertIn("pro-zimu", catalog.themes_by_id)
            self.assertIn(3, catalog.grades_by_num)
            self.assertIn("zimnee-utro", catalog.poems_by_id)

            poem = catalog.poems_by_id["zimnee-utro"]
            self.assertEqual(poem["line_count"], 12)
            self.assertEqual(poem["stanza_count"], 2)
            self.assertEqual(poem["length_category"], "short")
            self.assertEqual(poem["first_line"], "Мороз и солнце; день чудесный!")
            self.assertEqual(poem["first_letter"], "М")
            self.assertEqual(len(catalog.poems_by_poet["pushkin"]), 1)
            self.assertEqual(len(catalog.poems_by_theme["pro-zimu"]), 1)
            self.assertEqual(len(catalog.poems_by_grade[1]), 1)
            self.assertEqual(len(catalog.poems_by_length["short"]), 1)
            self.assertIn("З", catalog.poems_by_letter)


class TestCatalogValidation(unittest.TestCase):
    def _load(self, **kwargs) -> tuple[Catalog, dict]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_synthetic_workspace(root, **kwargs)
            return load_catalog(root), load_site_config(root)

    def test_valid_catalog_passes_strict_validation(self) -> None:
        catalog, config = self._load()
        errors = validate_catalog(catalog, config, strict_coverage=True)
        self.assertEqual(errors, [])

    def test_rejects_poet_protected_by_copyright_after_1954(self) -> None:
        poet = make_sample_poet(poet_id="akhmatova", death_year=1966)
        poem = make_sample_poem(poet_id="akhmatova", grades=list(range(1, 12)))
        catalog, config = self._load(
            poets=[poet],
            poems_by_file={"akhmatova.json": [poem]},
        )
        errors = validate_catalog(catalog, config)
        self.assertTrue(
            any("1954" in err and "akhmatova" in err for err in errors),
            f"Ожидалась ошибка авторского права (<=1954), получено: {errors}",
        )

    def test_rejects_copyright_violation_even_with_invalid_birth_year(self) -> None:
        poet = make_sample_poet(poet_id="akhmatova", death_year=1966)
        poet["birth_year"] = "неизвестно"
        poem = make_sample_poem(poet_id="akhmatova", grades=list(range(1, 12)))
        catalog, config = self._load(
            poets=[poet],
            poems_by_file={"akhmatova.json": [poem]},
        )
        errors = validate_catalog(catalog, config)
        self.assertTrue(
            any("1954" in err and "akhmatova" in err for err in errors),
            f"Ожидалась ошибка авторского права даже при невалидном birth_year, получено: {errors}",
        )

    def test_rejects_duplicate_poem_id_and_duplicate_poet_title(self) -> None:
        p1 = make_sample_poem(poem_id="zimnee-utro", title="Зимнее утро", grades=list(range(1, 12)))
        p2 = make_sample_poem(poem_id="zimnee-utro", title="Другое название", grades=[1])
        p3 = make_sample_poem(poem_id="zimnee-utro-2", title="  зимнее утро ", grades=[2])
        catalog, config = self._load(poems_by_file={"pushkin.json": [p1, p2, p3]})
        errors = validate_catalog(catalog, config)
        self.assertTrue(any("Дубликат ID стихотворения" in err for err in errors), errors)
        self.assertTrue(any("Дубликат названия" in err for err in errors), errors)

    def test_rejects_broken_references_for_poet_theme_and_grade(self) -> None:
        bad_poem = make_sample_poem(
            poem_id="bad-refs",
            poet_id="unknown-poet",
            themes=["nonexistent-theme"],
            grades=[12],
        )
        catalog, config = self._load(poems_by_file={"pushkin.json": [bad_poem]})
        errors = validate_catalog(catalog, config, strict_coverage=False)
        self.assertTrue(any("unknown-poet" in err for err in errors), errors)
        self.assertTrue(any("nonexistent-theme" in err for err in errors), errors)
        self.assertTrue(any("12" in err for err in errors), errors)

    def test_rejects_empty_single_line_and_stub_poem_texts(self) -> None:
        stubs = [
            make_sample_poem(poem_id="p-empty", title="Пустой", text="   \n  "),
            make_sample_poem(poem_id="p-one", title="Одна строка", text="Только одна строка"),
            make_sample_poem(poem_id="p-todo", title="Заглушка TODO", text="Первая строка\nTODO дописать"),
            make_sample_poem(poem_id="p-dots", title="Многоточие", text="...\n..."),
        ]
        catalog, config = self._load(poems_by_file={"pushkin.json": stubs})
        errors = validate_catalog(catalog, config, strict_coverage=False)
        for pid in ("p-empty", "p-one", "p-todo", "p-dots"):
            self.assertTrue(
                any(pid in err for err in errors),
                f"Ожидалась ошибка текста для {pid}, получено: {errors}",
            )

    def test_rejects_incomplete_analysis(self) -> None:
        poem = make_sample_poem(grades=list(range(1, 12)))
        poem["analysis"]["memorize_tip"] = ""
        poem["analysis"]["devices"] = []
        catalog, config = self._load(poems_by_file={"pushkin.json": [poem]})
        errors = validate_catalog(catalog, config)
        self.assertTrue(any("memorize_tip" in err for err in errors), errors)
        self.assertTrue(any("devices" in err for err in errors), errors)

    def test_strict_coverage_controls_empty_grades_and_themes(self) -> None:
        themes = [make_sample_theme("pro-zimu"), make_sample_theme("pro-osen", "Стихи про осень")]
        poem = make_sample_poem(grades=[3], themes=["pro-zimu"])
        catalog, config = self._load(themes=themes, poems_by_file={"pushkin.json": [poem]})

        strict_errors = validate_catalog(catalog, config, strict_coverage=True)
        self.assertTrue(any("pro-osen" in err for err in strict_errors), strict_errors)
        self.assertTrue(any("класс" in err.lower() for err in strict_errors), strict_errors)

        relaxed_errors = validate_catalog(catalog, config, strict_coverage=False)
        self.assertEqual(relaxed_errors, [])

    def test_rejects_string_year_outside_public_domain_range(self) -> None:
        cases = [
            ("p-1955", "1955"),
            ("p-range-bad", "1914–1960"),
            ("p-2024", "ок. 2024"),
            ("p-1499", "1499"),
            ("p-1970s", "1970-е"),
        ]
        bad_poems = []
        for pid, year_val in cases:
            poem = make_sample_poem(poem_id=pid, title=f"Стих {pid}")
            poem["year"] = year_val
            bad_poems.append(poem)

        catalog, config = self._load(poems_by_file={"pushkin.json": bad_poems})
        errors = validate_catalog(catalog, config, strict_coverage=False)
        for pid, _ in cases:
            self.assertTrue(
                any(pid in err and "1954" in err for err in errors),
                f"Ожидалась ошибка диапазона 1500..1954 для {pid}, получено: {errors}",
            )

        valid_cases = [
            ("p-ok-1829", "1829"),
            ("p-ok-range", "1829–1830"),
            ("p-ok-1550", "ок. 1550"),
            ("p-ok-1954", "1954"),
        ]
        good_poems = []
        for pid, year_val in valid_cases:
            poem = make_sample_poem(poem_id=pid, title=f"Валидный {pid}")
            poem["year"] = year_val
            good_poems.append(poem)

        valid_catalog, valid_config = self._load(poems_by_file={"pushkin.json": good_poems})
        self.assertEqual(validate_catalog(valid_catalog, valid_config, strict_coverage=False), [])


class TestSeoModule(unittest.TestCase):
    def _build_fixture(self) -> tuple[Catalog, dict]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_synthetic_workspace(root)
            return load_catalog(root), load_site_config(root)

    def test_build_url_handles_domain_and_base_path(self) -> None:
        cfg_root = {"site_url": "https://stihoteka.ru/", "base_path": ""}
        self.assertEqual(build_url(cfg_root, "/"), "/")
        self.assertEqual(build_url(cfg_root, "/", absolute=True), "https://stihoteka.ru/")
        self.assertEqual(build_url(cfg_root, "poems/zimnee-utro/"), "/poems/zimnee-utro/")
        self.assertEqual(
            build_url(cfg_root, "/poems/zimnee-utro/", absolute=True),
            "https://stihoteka.ru/poems/zimnee-utro/",
        )

        cfg_sub = {"site_url": "https://user.github.io", "base_path": "/stihoteka/"}
        self.assertEqual(build_url(cfg_sub, "/"), "/stihoteka/")
        self.assertEqual(build_url(cfg_sub, "/", absolute=True), "https://user.github.io/stihoteka/")
        self.assertEqual(
            build_url(cfg_sub, "/sitemap.xml", absolute=True),
            "https://user.github.io/stihoteka/sitemap.xml",
        )

    def test_poem_faq_and_json_ld_schemas_with_script_escaping(self) -> None:
        catalog, config = self._build_fixture()
        poem = catalog.poems_by_id["zimnee-utro"]
        poet = catalog.poets_by_id["pushkin"]
        themes = [catalog.themes_by_id["pro-zimu"]]

        faq = build_poem_faq(poem, poet, themes)
        self.assertEqual(len(faq), 5)
        combined = " ".join(item["question"] + " " + item["answer"] for item in faq)
        self.assertIn("Пушкин", combined)
        self.assertIn("1829", combined)
        self.assertIn("Четырёхстопный ямб", combined)
        self.assertIn("класс", combined.lower())
        self.assertIn("Красота солнечного зимнего утра", combined)

        schemas = [
            schema_website(config),
            schema_breadcrumbs(config, [("Главная", "/"), ("Поэты", "/poets/")]),
            schema_poet(config, poet, [poem]),
            schema_poem(config, poem, poet, themes),
            schema_faq(faq),
            schema_collection(config, "Стихи про зиму", "Описание", "/themes/pro-zimu/", [poem]),
        ]
        types = [obj["@type"] for obj in schemas]
        self.assertEqual(
            types,
            ["WebSite", "BreadcrumbList", "Person", "CreativeWork", "FAQPage", "CollectionPage"],
        )

        dangerous = {"@context": "https://schema.org", "@type": "Thing", "name": "Test </script><script>alert(1)</script>"}
        html_ld = render_json_ld([schemas[3], dangerous])
        self.assertNotIn("</script><script>", html_ld)
        self.assertIn("<\\/script>", html_ld)
        blocks = re.findall(
            r'<script type="application/ld\+json">(.*?)</script>',
            html_ld,
            flags=re.DOTALL,
        )
        self.assertEqual(len(blocks), 2)
        parsed = json.loads(blocks[1])
        self.assertEqual(parsed["name"], dangerous["name"])

    def test_faq_gender_neutral_punctuation_and_valid_poem_schema(self) -> None:
        config = make_sample_config()
        poet = {
            **make_sample_poet(poet_id="tsvetaeva", death_year=1941),
            "name": "Марина Ивановна Цветаева",
            "short_name": "М. И. Цветаева",
            "genitive_name": "Марины Цветаевой",
            "birth_year": 1892,
        }
        theme = make_sample_theme("o-poete-i-poezii", "О поэте и поэзии")
        poem = make_sample_poem(
            poem_id="tsvetaeva-moim-stiham",
            poet_id="tsvetaeva",
            title="Моим стихам, написанным так рано…",
            themes=["o-poete-i-poezii"],
        )
        poem["analysis"]["theme"] = "Уверенность поэта в грядущем признании своих стихов"
        poem["analysis"]["idea"] = "Подлинная поэзия переживает своё время."

        faq = build_poem_faq(poem, poet, [theme])
        author_answer = faq[0]["answer"]
        self.assertEqual(
            author_answer,
            "Автор стихотворения «Моим стихам, написанным так рано…» — Марина Ивановна Цветаева (1892–1941).",
        )
        self.assertNotIn("написал Марина", author_answer)

        theme_answer = faq[4]["answer"]
        self.assertIn(
            "Уверенность поэта в грядущем признании своих стихов. Подлинная поэзия переживает своё время.",
            theme_answer,
        )
        self.assertNotIn("..", theme_answer)

        # Если analysis.theme уже заканчивается на ./!/?. — лишняя точка не добавляется
        for end_mark in (".", "!", "?"):
            poem_punct = dict(poem, analysis={**poem["analysis"], "theme": f"Главная мысль{end_mark}"})
            ans = build_poem_faq(poem_punct, poet, [theme])[4]["answer"]
            self.assertIn(f"Главная тема — Главная мысль{end_mark} Подлинная поэзия", ans)
            self.assertNotIn(f"{end_mark}.", ans)

        poem_schema = schema_poem(config, poem, poet, [theme])
        self.assertEqual(poem_schema["@type"], "CreativeWork")
        self.assertEqual(poem_schema["genre"], "Поэзия")
        self.assertNotIn("https://schema.org/Poem", json.dumps(poem_schema, ensure_ascii=False))
        if "additionalType" in poem_schema:
            self.assertEqual(poem_schema["additionalType"], "https://www.wikidata.org/wiki/Q5185279")

    def test_sitemap_robots_llms_and_search_index(self) -> None:
        catalog, config = self._build_fixture()
        config["site_url"] = "https://stihoteka.ru"

        xml_text = render_sitemap_xml(
            config,
            [
                {"loc": "/", "changefreq": "weekly", "priority": "1.0"},
                {"loc": "/poems/zimnee-utro/", "lastmod": "2026-12-13", "priority": "0.8"},
            ],
        )
        root_el = ET.fromstring(xml_text)
        locs = [el.text for el in root_el.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
        self.assertEqual(
            locs,
            ["https://stihoteka.ru/", "https://stihoteka.ru/poems/zimnee-utro/"],
        )

        robots = render_robots_txt(config)
        self.assertIn("User-agent: *", robots)
        self.assertIn("Sitemap: https://stihoteka.ru/sitemap.xml", robots)

        llms = render_llms_txt(config, catalog)
        self.assertIn("# Стихотека", llms)
        self.assertIn("https://stihoteka.ru/poets/pushkin/", llms)
        self.assertIn("https://stihoteka.ru/poems/zimnee-utro/", llms)

        index = build_search_index(config, catalog)
        self.assertEqual(len(index), 1)
        entry = index[0]
        self.assertEqual(entry["id"], "zimnee-utro")
        self.assertEqual(entry["url"], "/poems/zimnee-utro/")
        self.assertIn("еще ты дремлешь", entry["normalized_text"])
        self.assertNotIn("александр сергеевич пушкин", entry["normalized_text"])
        self.assertIn("Мороз и солнце", entry["snippet"])
        self.assertEqual(len(entry["snippet"].splitlines()), 2)


class TestAssetsGenerator(unittest.TestCase):
    def _inspect_png(self, path: Path) -> tuple[int, int, int, bytes]:
        raw = path.read_bytes()
        self.assertTrue(raw.startswith(b"\x89PNG\r\n\x1a\n"), f"{path.name}: неверная сигнатура PNG")
        pos = 8
        width = height = color_type = 0
        idat_chunks: list[bytes] = []
        seen_iend = False

        while pos < len(raw):
            length, chunk_type = struct.unpack(">I4s", raw[pos : pos + 8])
            pos += 8
            data = raw[pos : pos + length]
            pos += length
            (crc_actual,) = struct.unpack(">I", raw[pos : pos + 4])
            pos += 4
            crc_expected = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
            self.assertEqual(crc_actual, crc_expected, f"{path.name}: неверный CRC у чанка {chunk_type!r}")
            if chunk_type == b"IHDR":
                width, height, bit_depth, color_type, comp, flt, interlace = struct.unpack(
                    ">IIBBBBB", data
                )
                self.assertEqual(bit_depth, 8)
                self.assertEqual((comp, flt, interlace), (0, 0, 0))
            elif chunk_type == b"IDAT":
                idat_chunks.append(data)
            elif chunk_type == b"IEND":
                seen_iend = True

        self.assertTrue(seen_iend, f"{path.name}: отсутствует чанк IEND")
        self.assertTrue(idat_chunks, f"{path.name}: отсутствует чанк IDAT")
        channels = {2: 3, 6: 4}[color_type]
        decompressed = zlib.decompress(b"".join(idat_chunks))
        self.assertEqual(len(decompressed), height * (1 + width * channels))
        return width, height, channels, decompressed

    def test_generate_brand_assets_creates_valid_svg_and_pngs(self) -> None:
        config = make_sample_config()
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "assets"
            paths = generate_brand_assets(out_dir, config)
            names = [p.name for p in paths]
            self.assertEqual(
                set(names),
                {
                    "icon.svg",
                    "favicon-32.png",
                    "favicon-48.png",
                    "favicon-120.png",
                    "icon-192.png",
                    "icon-512.png",
                    "og-image.png",
                },
            )

            svg_text = (out_dir / "icon.svg").read_text(encoding="utf-8")
            svg_root = ET.fromstring(svg_text)
            self.assertTrue(svg_root.tag.endswith("svg"))
            self.assertIn("#7A1F2B", svg_text.upper())
            self.assertIn("#FAF6EE", svg_text.upper())
            self.assertIn("#B8862D", svg_text.upper())

            expected_sizes = {
                "favicon-32.png": (32, 32),
                "favicon-48.png": (48, 48),
                "favicon-120.png": (120, 120),
                "icon-192.png": (192, 192),
                "icon-512.png": (512, 512),
                "og-image.png": (1200, 630),
            }
            for filename, (exp_w, exp_h) in expected_sizes.items():
                w, h, channels, raw_pixels = self._inspect_png(out_dir / filename)
                self.assertEqual((w, h), (exp_w, exp_h), filename)
                # Проверяем наличие не менее 3 различных цветов (не одноцветная заливка)
                stride = 1 + w * channels
                sampled_colors: set[tuple[int, int, int]] = set()
                step_y = max(1, h // 48)
                step_x = max(1, w // 48)
                for y in range(0, h, step_y):
                    row_start = y * stride + 1
                    for x in range(0, w, step_x):
                        px = row_start + x * channels
                        sampled_colors.add((raw_pixels[px], raw_pixels[px + 1], raw_pixels[px + 2]))
                self.assertGreaterEqual(
                    len(sampled_colors),
                    3,
                    f"{filename}: ожидалась многоцветная фирменная графика, найдено цветов: {len(sampled_colors)}",
                )

    def test_generate_brand_assets_uses_escaped_custom_brand_in_svg(self) -> None:
        config = make_sample_config()
        config["brand_name"] = 'Лира & "Стихи" <2026>'
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "assets"
            generate_brand_assets(out_dir, config)
            svg_text = (out_dir / "icon.svg").read_text(encoding="utf-8")
            svg_root = ET.fromstring(svg_text)
            self.assertEqual(svg_root.attrib.get("aria-label"), 'Лира & "Стихи" <2026>')
            self.assertNotIn("Стихотека", svg_text)

    def test_generate_favicon_ico_creates_valid_multisize_ico(self) -> None:
        config = make_sample_config()
        with tempfile.TemporaryDirectory() as tmp:
            ico_path = Path(tmp) / "favicon.ico"
            result = generate_favicon_ico(ico_path, config)
            self.assertEqual(result, ico_path)
            raw = ico_path.read_bytes()
            reserved, ico_type, count = struct.unpack("<HHH", raw[:6])
            self.assertEqual((reserved, ico_type, count), (0, 1, 3))

            found_sizes: list[int] = []
            for idx in range(count):
                entry = raw[6 + idx * 16 : 6 + (idx + 1) * 16]
                w, h, _cc, _res, planes, bpp, bytes_in_res, img_offset = struct.unpack("<BBBBHHII", entry)
                self.assertEqual(w, h)
                self.assertEqual((planes, bpp), (1, 32))
                self.assertLessEqual(img_offset + bytes_in_res, len(raw))
                dib_size, dib_w, dib_h, dib_planes, dib_bpp = struct.unpack(
                    "<IIIHH", raw[img_offset : img_offset + 16]
                )
                self.assertEqual((dib_size, dib_w, dib_h, dib_planes, dib_bpp), (40, w, w * 2, 1, 32))
                found_sizes.append(w)

            self.assertEqual(found_sizes, [16, 32, 48])


class TestContentToolsCLI(unittest.TestCase):
    def _run_tool(self, script_rel: str, *args: str) -> subprocess.CompletedProcess[str]:
        script = PROJECT_ROOT / script_rel
        return subprocess.run(
            [sys.executable, str(script), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )

    def test_validate_content_cli_passes_on_valid_and_fails_on_invalid(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_synthetic_workspace(root)

            ok_res = self._run_tool("tools/validate_content.py", "--root", str(root))
            self.assertEqual(ok_res.returncode, 0, ok_res.stderr)
            self.assertIn("Каталог валиден", ok_res.stdout)

            # Нарушение авторского права
            bad_poet = make_sample_poet(poet_id="pushkin", death_year=1960)
            (root / "data" / "poets.json").write_text(
                json.dumps([bad_poet], ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            bad_res = self._run_tool("tools/validate_content.py", "--root", str(root))
            self.assertNotEqual(bad_res.returncode, 0)
            self.assertIn("1954", bad_res.stderr)

            # Битый JSON
            (root / "data" / "poems" / "pushkin.json").write_text("{broken json", encoding="utf-8")
            broken_res = self._run_tool("tools/validate_content.py", "--root", str(root))
            self.assertNotEqual(broken_res.returncode, 0)
            self.assertIn("pushkin.json", broken_res.stderr)

    def test_add_poem_cli_help_adds_valid_poem_and_rejects_duplicate(self) -> None:
        help_res = self._run_tool("tools/add_poem.py", "--help")
        self.assertEqual(help_res.returncode, 0, help_res.stderr)
        self.assertIn("--poet", help_res.stdout)
        self.assertIn("--title", help_res.stdout)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_synthetic_workspace(root)
            poem_txt = root / "new_poem.txt"
            poem_txt.write_text(
                "Буря мглою небо кроет,\n"
                "Вихри снежные крутя;\n"
                "То, как зверь, она завоет,\n"
                "То заплачет, как дитя.\n",
                encoding="utf-8",
            )

            add_args = [
                "--root",
                str(root),
                "--poet",
                "pushkin",
                "--title",
                "Зимний вечер",
                "--year",
                "1825",
                "--grades",
                "3,4",
                "--themes",
                "pro-zimu",
                "--text-file",
                str(poem_txt),
                "--analysis-theme",
                "Зимняя буря и душевное тепло рядом с няней.",
                "--analysis-idea",
                "Дружеское участие и песня помогают пережить тревогу.",
                "--analysis-meter",
                "Четырёхстопный хорей",
                "--analysis-rhyme",
                "Перекрёстная (АБАБ)",
                "--analysis-summary",
                "Поэт обращается к старой няне в ветреный зимний вечер.",
                "--analysis-devices",
                "олицетворение; сравнение; эпитеты",
                "--analysis-memorize-tip",
                "Учите по контрастным образам бури за окном и уюта в доме.",
            ]
            add_res = self._run_tool("tools/add_poem.py", *add_args)
            self.assertEqual(add_res.returncode, 0, add_res.stderr)
            self.assertIn("zimniy-vecher", add_res.stdout)

            stored = json.loads((root / "data" / "poems" / "pushkin.json").read_text(encoding="utf-8"))
            self.assertEqual(len(stored), 2)
            self.assertEqual(stored[1]["id"], "zimniy-vecher")
            self.assertEqual(stored[1]["grades"], [3, 4])
            self.assertEqual(stored[1]["analysis"]["devices"], ["олицетворение", "сравнение", "эпитеты"])

            val_res = self._run_tool("tools/validate_content.py", "--root", str(root))
            self.assertEqual(val_res.returncode, 0, val_res.stderr)

            # Повторное добавление дубликата отклоняется без повреждения файла
            dup_res = self._run_tool("tools/add_poem.py", *add_args)
            self.assertNotEqual(dup_res.returncode, 0)
            stored_after = json.loads(
                (root / "data" / "poems" / "pushkin.json").read_text(encoding="utf-8")
            )
            self.assertEqual(len(stored_after), 2)

    def test_wikisource_cleaner_and_orthography_filters(self) -> None:
        self.assertTrue(is_pre_reform_orthography("Стихотворение (Пушкин)/ДО", "<poem>Текст</poem>"))
        self.assertTrue(is_pre_reform_orthography("Стихотворение", "<poem>Бѣлѣетъ парусъ одинокой</poem>"))
        self.assertFalse(is_pre_reform_orthography("Парус (Лермонтов)", "<poem>Белеет парус одинокой</poem>"))

        wikitext = (
            "{{О тексте\n"
            "| НАЗВАНИЕ = Зимний вечер\n"
            "| ДАТАСОЗДАНИЯ = 1825\n"
            "}}\n"
            "<poem>\n"
            "Буря мглою [[небо]] кроет,<ref>Сноска</ref>\n"
            "Вихри снежные крутя;<br/>\n"
            "''То, как зверь, она завоет,''\n"
            "То заплачет, как дитя.\n"
            "</poem>\n"
        )
        text, err = clean_wikisource_poem(wikitext)
        self.assertIsNone(err)
        assert text is not None
        self.assertIn("Буря мглою небо кроет,", text)
        self.assertNotIn("<ref>", text)
        self.assertNotIn("''", text)
        self.assertEqual(clean_poem_title("Зимний вечер (Пушкин)", wikitext), "Зимний вечер")
        self.assertEqual(extract_year_from_wikitext(wikitext, min_year=1809, max_year=1837), 1825)

        dirty_text, dirty_err = clean_wikisource_poem("<poem>Строка {{неизвестный_шаблон}}</poem>")
        self.assertIsNone(dirty_text)
        self.assertIsNotNone(dirty_err)

        poemx_wt = (
            "{{Отексте\n"
            "| НАЗВАНИЕ = Весна\n"
            "| ДАТАСОЗДАНИЯ = 1861\n"
            "}}\n"
            "{{poemx|Весна|\n"
            "Песни жаворонков снова\n"
            "{{indent|3|Зазвенели в вышине.}}\n"
            "{{№|5}}Гостья милая, здорово!\n"
            "|1861}}\n"
        )
        px_text, px_err = clean_wikisource_poem(poemx_wt)
        self.assertIsNone(px_err)
        assert px_text is not None
        self.assertIn("Зазвенели в вышине.", px_text)
        self.assertIn("Гостья милая, здорово!", px_text)
        self.assertNotIn("{{", px_text)
        self.assertEqual(extract_year_from_wikitext(poemx_wt, min_year=1825, max_year=1893), 1861)


if __name__ == "__main__":
    unittest.main()
