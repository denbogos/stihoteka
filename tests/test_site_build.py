"""Сквозные SEO-, PWA- и интеграционные тесты генератора сайта «Стихотека»."""

from __future__ import annotations

from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

from src.content import LENGTH_SLUGS, load_catalog, load_site_config, validate_catalog

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class _HtmlInspector(HTMLParser):
    """Лёгкий парсер HTML для проверки ссылок, метатегов, JSON-LD, ID и классов."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_head = False
        self.in_title = False
        self.title_parts: list[str] = []
        self.meta_by_name: dict[str, list[str]] = {}
        self.meta_by_property: dict[str, list[str]] = {}
        self.links_by_rel: dict[str, list[dict[str, str]]] = {}
        self.hrefs: list[str] = []
        self.srcs: list[str] = []
        self.ids: set[str] = set()
        self.classes: set[str] = set()
        self.attrs_seen: set[str] = set()
        self.tag_class_counts: dict[str, int] = {}
        self.head_scripts: list[str] = []
        self.json_ld_raw: list[str] = []
        self.poem_data_raw: str | None = None
        self._capture_script_kind: str | None = None
        self._script_buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k.lower(): (v if v is not None else "") for k, v in attrs}
        for k in attr_map:
            self.attrs_seen.add(k)
        if "id" in attr_map and attr_map["id"]:
            self.ids.add(attr_map["id"])
        if "class" in attr_map and attr_map["class"]:
            for cls in attr_map["class"].split():
                self.classes.add(cls)
                self.tag_class_counts[cls] = self.tag_class_counts.get(cls, 0) + 1

        if tag == "head":
            self.in_head = True
        elif tag == "title":
            self.in_title = True
        elif tag == "meta":
            name = attr_map.get("name", "").lower()
            prop = attr_map.get("property", "").lower()
            content = attr_map.get("content", "")
            if name:
                self.meta_by_name.setdefault(name, []).append(content)
            if prop:
                self.meta_by_property.setdefault(prop, []).append(content)
        elif tag == "link":
            rel = attr_map.get("rel", "").lower()
            href = attr_map.get("href", "")
            if rel:
                for token in rel.split():
                    self.links_by_rel.setdefault(token, []).append(attr_map)
            if href and rel not in ("canonical", "preconnect", "dns-prefetch"):
                self.hrefs.append(href)
        elif tag == "a":
            href = attr_map.get("href", "")
            if href:
                self.hrefs.append(href)
        elif tag in ("img", "script", "source"):
            src = attr_map.get("src", "")
            if src:
                self.srcs.append(src)

        if tag == "script":
            script_type = attr_map.get("type", "").lower()
            script_id = attr_map.get("id", "")
            if script_type == "application/ld+json":
                self._capture_script_kind = "json_ld"
                self._script_buf = []
            elif script_type == "application/json" and script_id == "poem-data":
                self._capture_script_kind = "poem_data"
                self._script_buf = []
            elif self.in_head and not attr_map.get("src"):
                self._capture_script_kind = "head_inline"
                self._script_buf = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "head":
            self.in_head = False
        elif tag == "title":
            self.in_title = False
        elif tag == "script" and self._capture_script_kind is not None:
            content = "".join(self._script_buf)
            if self._capture_script_kind == "json_ld":
                self.json_ld_raw.append(content)
            elif self._capture_script_kind == "poem_data":
                self.poem_data_raw = content
            elif self._capture_script_kind == "head_inline":
                self.head_scripts.append(content)
            self._capture_script_kind = None
            self._script_buf = []

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if self._capture_script_kind is not None:
            self._script_buf.append(data)

    @property
    def title(self) -> str:
        return "".join(self.title_parts).strip()

    @property
    def canonical(self) -> str:
        entries = self.links_by_rel.get("canonical", [])
        return entries[0].get("href", "") if entries else ""

    @property
    def description(self) -> str:
        vals = self.meta_by_name.get("description", [])
        return vals[0].strip() if vals else ""


def _parse_html(path: Path) -> _HtmlInspector:
    parser = _HtmlInspector()
    parser.feed(path.read_text(encoding="utf-8"))
    parser.close()
    return parser


class TestRealCatalogIntegrity(unittest.TestCase):
    def test_real_catalog_passes_strict_validation_and_coverage(self) -> None:
        config = load_site_config(PROJECT_ROOT)
        catalog = load_catalog(PROJECT_ROOT)
        errors = validate_catalog(catalog, config, strict_coverage=True)
        self.assertEqual(errors, [], f"Ошибки валидации реального каталога: {errors}")
        self.assertGreaterEqual(len(catalog.poems), 70)
        self.assertGreaterEqual(len(catalog.poets), 14)
        self.assertEqual(len(catalog.grades), 11)
        self.assertEqual(len(catalog.themes), 18)

        for poet in catalog.poets:
            self.assertGreaterEqual(
                len(catalog.poems_by_poet.get(poet["id"], [])),
                1,
                f"У поэта {poet['id']} нет ни одного стихотворения",
            )

        for grade_num in range(1, 12):
            self.assertGreaterEqual(
                len(catalog.poems_by_grade.get(grade_num, [])),
                3,
                f"В {grade_num} классе меньше 3 стихотворений",
            )
        for theme in catalog.themes:
            self.assertGreaterEqual(
                len(catalog.poems_by_theme.get(theme["id"], [])),
                2,
                f"В теме {theme['id']} меньше 2 стихотворений",
            )
        for length_key in ("short", "medium", "long"):
            self.assertGreater(
                len(catalog.poems_by_length.get(length_key, [])),
                0,
                f"Пустая категория длины: {length_key}",
            )


class TestSiteBuildEndToEnd(unittest.TestCase):
    _tmpdir: tempfile.TemporaryDirectory[str]
    dist_dir: Path
    summary: dict
    catalog: object
    config: dict

    @classmethod
    def setUpClass(cls) -> None:
        from build import build_site

        cls._tmpdir = tempfile.TemporaryDirectory()
        cls.dist_dir = Path(cls._tmpdir.name) / "dist"
        cls.config = load_site_config(PROJECT_ROOT)
        cls.catalog = load_catalog(PROJECT_ROOT)
        cls.summary = build_site(PROJECT_ROOT, out_dir=cls.dist_dir)

    @classmethod
    def tearDownClass(cls) -> None:
        cls._tmpdir.cleanup()

    def test_build_creates_all_routes_root_artifacts_and_clean_defaults(self) -> None:
        self.assertEqual(self.summary["poems_count"], len(self.catalog.poems))
        self.assertEqual(self.summary["poets_count"], len(self.catalog.poets))
        self.assertGreaterEqual(self.summary["pages_count"], 120)
        self.assertEqual(Path(self.summary["out_dir"]).resolve(), self.dist_dir.resolve())

        expected_pages = [
            "index.html",
            "poets/index.html",
            "themes/index.html",
            "grades/index.html",
            "length/index.html",
            "length/korotkie/index.html",
            "length/srednie/index.html",
            "length/dlinnye/index.html",
            "alphabet/index.html",
            "search/index.html",
            "favorites/index.html",
            "404.html",
        ]
        for poet in self.catalog.poets:
            expected_pages.append(f"poets/{poet['id']}/index.html")
        for poem in self.catalog.poems:
            expected_pages.append(f"poems/{poem['id']}/index.html")
        for theme in self.catalog.themes:
            expected_pages.append(f"themes/{theme['id']}/index.html")
        for grade in self.catalog.grades:
            expected_pages.append(f"grades/{grade['id']}/index.html")

        for rel in expected_pages:
            self.assertTrue((self.dist_dir / rel).is_file(), f"Не найдена страница: {rel}")

        expected_root_files = [
            "favicon.ico",
            "sitemap.xml",
            "robots.txt",
            "llms.txt",
            "manifest.webmanifest",
            "sw.js",
            "search-index.json",
            "assets/styles.css",
            "assets/app.js",
            "assets/trainer.js",
            "assets/search.js",
            "assets/icon.svg",
            "assets/favicon-32.png",
            "assets/favicon-48.png",
            "assets/favicon-120.png",
            "assets/icon-192.png",
            "assets/icon-512.png",
            "assets/og-image.png",
        ]
        for rel in expected_root_files:
            self.assertTrue((self.dist_dir / rel).is_file(), f"Не найден артефакт: {rel}")

        # CNAME создаётся ровно тогда, когда в site.json заполнен cname
        cname = self.config.get("cname", "").strip()
        if cname:
            self.assertTrue((self.dist_dir / "CNAME").is_file())
            self.assertEqual((self.dist_dir / "CNAME").read_text(encoding="utf-8").strip(), cname)
        else:
            self.assertFalse((self.dist_dir / "CNAME").exists())

        manifest = json.loads((self.dist_dir / "manifest.webmanifest").read_text(encoding="utf-8"))
        self.assertEqual(manifest["name"], "Стихотека")
        self.assertEqual(manifest["display"], "standalone")
        self.assertEqual(manifest["theme_color"], "#7A1F2B")
        self.assertEqual(manifest["background_color"], "#FAF6EE")
        self.assertGreaterEqual(len(manifest["icons"]), 2)

        sw_text = (self.dist_dir / "sw.js").read_text(encoding="utf-8")
        self.assertIn("stihoteka-shell-", sw_text)
        self.assertIn("assets/styles.css", sw_text)
        self.assertIn("search-index.json", sw_text)
        self.assertGreaterEqual(sw_text.count("event.waitUntil(networkFetch)"), 2)

        home_html = (self.dist_dir / "index.html").read_text(encoding="utf-8")
        self.assertIn("favicon.ico", home_html)
        self.assertIn("favicon-32.png", home_html)
        self.assertIn("favicon-120.png", home_html)
        self.assertNotIn("Карта сайта", home_html)
        self.assertNotIn("/llms.txt", home_html)

        search_index = json.loads((self.dist_dir / "search-index.json").read_text(encoding="utf-8"))
        self.assertEqual(len(search_index), len(self.catalog.poems))

        nature_html = (self.dist_dir / "themes" / "o-prirode" / "index.html").read_text(
            encoding="utf-8"
        )
        self.assertIn("data-collapsible-list", nature_html)

        htaccess_path = self.dist_dir.parent / "beget" / ".htaccess"
        if htaccess_path.is_file():
            self.assertIn("AddOutputFilterByType DEFLATE", htaccess_path.read_text(encoding="utf-8"))

        for sample_path in (
            self.dist_dir / "index.html",
            self.dist_dir / "poems" / self.catalog.poems[0]["id"] / "index.html",
            self.dist_dir / "themes" / self.catalog.themes[0]["id"] / "index.html",
        ):
            raw_html = sample_path.read_text(encoding="utf-8")
            self.assertNotIn("mc.yandex.ru", raw_html)
            self.assertNotIn("yandex-verification", raw_html)
            self.assertNotIn("google-site-verification", raw_html)
            self.assertNotIn('class="ad-slot"', raw_html)

    def test_zero_broken_internal_links_and_assets_across_dist(self) -> None:
        html_files = sorted(self.dist_dir.rglob("*.html"))
        self.assertGreaterEqual(len(html_files), 120)

        broken: list[str] = []
        for html_file in html_files:
            rel_file = html_file.relative_to(self.dist_dir).as_posix()
            parsed = _parse_html(html_file)
            for ref in parsed.hrefs + parsed.srcs:
                if ref.startswith(("http://", "https://", "mailto:", "tel:", "javascript:", "data:")):
                    continue
                if ref.startswith("#"):
                    anchor = ref[1:]
                    if anchor and anchor not in parsed.ids:
                        broken.append(f"{rel_file}: битый локальный якорь {ref}")
                    continue

                split = urlsplit(ref)
                path_part = split.path
                if not path_part.startswith("/"):
                    broken.append(f"{rel_file}: относительная ссылка без ведущего /: {ref}")
                    continue
                base_path = self.config.get("base_path", "")
                if base_path:
                    if path_part == base_path:
                        path_part = "/"
                    elif path_part.startswith(base_path + "/"):
                        path_part = path_part[len(base_path):]
                    else:
                        broken.append(f"{rel_file}: ссылка без префикса base_path ({base_path}): {ref}")
                        continue
                stripped = path_part.lstrip("/")
                if not stripped:
                    target = self.dist_dir / "index.html"
                elif path_part.endswith("/"):
                    target = self.dist_dir / stripped / "index.html"
                else:
                    target = self.dist_dir / stripped
                    if not target.is_file() and (self.dist_dir / stripped / "index.html").is_file():
                        target = self.dist_dir / stripped / "index.html"
                if not target.is_file():
                    broken.append(f"{rel_file}: битая ссылка {ref} -> {target}")

        self.assertEqual(broken, [], "Найдены битые ссылки:\n" + "\n".join(broken[:25]))

    def test_unique_seo_meta_fouc_guard_and_valid_json_ld_on_all_pages(self) -> None:
        html_files = sorted(self.dist_dir.rglob("*.html"))
        titles: dict[str, str] = {}
        descriptions: dict[str, str] = {}
        canonicals: dict[str, str] = {}

        for html_file in html_files:
            rel_file = html_file.relative_to(self.dist_dir).as_posix()
            parsed = _parse_html(html_file)

            # 0-FOUC скрипт и обязательные meta в head на каждой странице
            head_inline = "\n".join(parsed.head_scripts)
            self.assertIn("stihoteka:theme", head_inline, rel_file)
            self.assertIn("stihoteka:fontSize", head_inline, rel_file)
            self.assertIn("stihoteka-base-path", parsed.meta_by_name, rel_file)
            self.assertIn("theme-color", parsed.meta_by_name, rel_file)
            self.assertIn("manifest", parsed.links_by_rel, rel_file)
            self.assertIn("apple-touch-icon", parsed.links_by_rel, rel_file)

            self.assertTrue(parsed.title, f"Пустой title: {rel_file}")
            self.assertTrue(parsed.description, f"Пустой description: {rel_file}")

            if rel_file == "404.html":
                continue

            self.assertTrue(parsed.canonical, f"Пустой canonical: {rel_file}")
            self.assertTrue(
                parsed.canonical.startswith(self.config["site_url"]),
                f"Неверный canonical на {rel_file}: {parsed.canonical}",
            )

            # Уникальность title, description и canonical
            self.assertNotIn(
                parsed.title,
                titles,
                f"Дубликат title на {rel_file} и {titles.get(parsed.title)}: {parsed.title}",
            )
            titles[parsed.title] = rel_file

            self.assertNotIn(
                parsed.description,
                descriptions,
                f"Дубликат description на {rel_file} и {descriptions.get(parsed.description)}",
            )
            descriptions[parsed.description] = rel_file

            self.assertNotIn(
                parsed.canonical,
                canonicals,
                f"Дубликат canonical на {rel_file} и {canonicals.get(parsed.canonical)}",
            )
            canonicals[parsed.canonical] = rel_file

            # OpenGraph и Twitter Card
            for og_key in (
                "og:title",
                "og:description",
                "og:type",
                "og:url",
                "og:image",
                "og:locale",
                "og:site_name",
            ):
                self.assertIn(og_key, parsed.meta_by_property, f"{rel_file}: отсутствует {og_key}")
            self.assertIn("twitter:card", parsed.meta_by_name, f"{rel_file}: отсутствует twitter:card")

            # Валидный JSON-LD на каждой странице
            self.assertGreaterEqual(len(parsed.json_ld_raw), 1, f"{rel_file}: нет JSON-LD")
            ld_objects = [json.loads(raw) for raw in parsed.json_ld_raw]
            ld_types = {obj.get("@type") for obj in ld_objects}

            if rel_file == "index.html":
                self.assertIn("WebSite", ld_types)
            elif rel_file.startswith("poets/") and rel_file != "poets/index.html":
                self.assertIn("Person", ld_types)
                self.assertIn("BreadcrumbList", ld_types)
            elif rel_file.startswith(("themes/", "grades/", "length/")) and rel_file.count("/") == 2:
                self.assertIn("CollectionPage", ld_types)
                self.assertIn("BreadcrumbList", ld_types)

    def test_all_70_poem_pages_have_trainer_analysis_faq_and_related_links(self) -> None:
        for poem in self.catalog.poems:
            poem_path = self.dist_dir / "poems" / poem["id"] / "index.html"
            raw_html = poem_path.read_text(encoding="utf-8")
            parsed = _parse_html(poem_path)

            # DOM-контракты из interfaces.md
            self.assertIn("data-poem-root", parsed.attrs_seen, poem["id"])
            self.assertIn("data-trainer-root", parsed.attrs_seen, poem["id"])
            self.assertIn("trainer", parsed.ids, poem["id"])
            for required_cls in (
                "reading-toolbar",
                "poem-sheet",
                "poem-stanza",
                "poem-line",
                "analysis-card",
                "devices-list",
                "memorize-tip",
                "faq-section",
                "faq-item",
                "related-section",
            ):
                self.assertIn(required_cls, parsed.classes, f"{poem['id']}: нет класса .{required_cls}")

            self.assertEqual(parsed.tag_class_counts.get("faq-item", 0), 5, poem["id"])

            # #poem-data JSON
            self.assertIsNotNone(parsed.poem_data_raw, f"{poem['id']}: нет #poem-data")
            poem_data = json.loads(parsed.poem_data_raw or "{}")
            self.assertEqual(poem_data["id"], poem["id"])
            self.assertEqual(poem_data["title"], poem["title"])
            self.assertTrue(isinstance(poem_data.get("stanzas"), list) and len(poem_data["stanzas"]) >= 1)

            # JSON-LD: CreativeWork + BreadcrumbList + FAQPage (5 вопросов)
            ld_objects = [json.loads(raw) for raw in parsed.json_ld_raw]
            by_type = {obj.get("@type"): obj for obj in ld_objects}
            self.assertIn("CreativeWork", by_type, poem["id"])
            self.assertIn("BreadcrumbList", by_type, poem["id"])
            self.assertIn("FAQPage", by_type, poem["id"])

            faq_entities = by_type["FAQPage"]["mainEntity"]
            self.assertEqual(len(faq_entities), 5, poem["id"])
            combined_faq_q = " ".join(item["name"].lower() for item in faq_entities)
            for keyword in ("кто написал", "в каком году", "размер", "в каком классе", "главная тема"):
                self.assertIn(keyword, combined_faq_q, f"{poem['id']}: в FAQ нет вопроса '{keyword}'")

            # Поля разбора присутствуют на странице
            self.assertIn(poem["analysis"]["meter"], raw_html, poem["id"])
            self.assertIn(poem["analysis"]["memorize_tip"][:25], raw_html, poem["id"])

    def test_sitemap_robots_and_llms_are_consistent_with_dist(self) -> None:
        sitemap_text = (self.dist_dir / "sitemap.xml").read_text(encoding="utf-8")
        root = ET.fromstring(sitemap_text)
        sitemap_locs = {
            el.text for el in root.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc") if el.text
        }
        self.assertGreaterEqual(len(sitemap_locs), 120)

        built_canonicals: set[str] = set()
        for html_file in self.dist_dir.rglob("*.html"):
            if html_file.name == "404.html":
                continue
            parsed = _parse_html(html_file)
            built_canonicals.add(parsed.canonical)

        self.assertEqual(sitemap_locs, built_canonicals)
        for loc in sitemap_locs:
            self.assertTrue(loc.startswith(self.config["site_url"]))

        site_root = f"{self.config['site_url']}{self.config.get('base_path', '')}"
        robots_text = (self.dist_dir / "robots.txt").read_text(encoding="utf-8")
        self.assertIn("User-agent: *", robots_text)
        self.assertIn(f"Sitemap: {site_root}/sitemap.xml", robots_text)

        llms_text = (self.dist_dir / "llms.txt").read_text(encoding="utf-8")
        self.assertIn("# Стихотека", llms_text)
        self.assertIn(f"{site_root}/poets/", llms_text)
        self.assertIn(f"{site_root}/poems/", llms_text)

    def test_home_search_favorites_and_alphabet_contracts(self) -> None:
        home = _parse_html(self.dist_dir / "index.html")
        self.assertIn("data-quick-search", home.attrs_seen)
        self.assertIn("data-poem-of-day", home.attrs_seen)

        search_page = _parse_html(self.dist_dir / "search" / "index.html")
        for attr in (
            "data-search-app",
            "data-search-input",
            "data-filter-poet",
            "data-filter-grade",
            "data-filter-theme",
            "data-filter-length",
            "data-search-results",
            "data-search-status",
            "data-search-reset",
        ):
            self.assertIn(attr, search_page.attrs_seen, f"/search/: нет {attr}")

        fav_page = _parse_html(self.dist_dir / "favorites" / "index.html")
        for attr in ("data-favorites-list", "data-favorites-summary", "data-favorites-clear"):
            self.assertIn(attr, fav_page.attrs_seen, f"/favorites/: нет {attr}")

        alpha_page = _parse_html(self.dist_dir / "alphabet" / "index.html")
        self.assertIn("alphabet-nav", alpha_page.classes)
        self.assertIn("alphabet-group", alpha_page.classes)

        for slug in LENGTH_SLUGS.values():
            len_page = _parse_html(self.dist_dir / "length" / slug / "index.html")
            self.assertIn("card-grid", len_page.classes)

    def test_all_70_poems_faq_grammar_punctuation_and_valid_schema(self) -> None:
        for poem in self.catalog.poems:
            poet = self.catalog.poets_by_id[poem["poet_id"]]
            poem_path = self.dist_dir / "poems" / poem["id"] / "index.html"
            raw_html = poem_path.read_text(encoding="utf-8")
            parsed = _parse_html(poem_path)
            ld_objects = [json.loads(raw) for raw in parsed.json_ld_raw]
            by_type = {obj.get("@type"): obj for obj in ld_objects}

            # 1. CreativeWork без несуществующего https://schema.org/Poem
            creative = by_type["CreativeWork"]
            self.assertEqual(creative.get("genre"), "Поэзия", poem["id"])
            self.assertNotIn("https://schema.org/Poem", json.dumps(creative, ensure_ascii=False), poem["id"])

            # 2. FAQPage и HTML: нейтральный род автора («Автор стихотворения «…» — …»)
            faq_entities = by_type["FAQPage"]["mainEntity"]
            author_answer = faq_entities[0]["acceptedAnswer"]["text"]
            expected_prefix = f"Автор стихотворения «{poem['title']}» — {poet['name']}"
            self.assertTrue(author_answer.startswith(expected_prefix), f"{poem['id']}: {author_answer}")
            self.assertNotIn("написал Марина", raw_html, poem["id"])
            self.assertIn(expected_prefix, raw_html, poem["id"])

            # 3. FAQ темы: есть завершающий знак препинания после analysis.theme (без склейки и без '..')
            theme_answer = faq_entities[4]["acceptedAnswer"]["text"]
            raw_theme = poem["analysis"]["theme"].strip()
            expected_theme = raw_theme if raw_theme.endswith((".", "!", "?")) else f"{raw_theme}."
            raw_idea = poem["analysis"]["idea"].strip()
            self.assertIn(f"{expected_theme} {raw_idea}", theme_answer, f"{poem['id']}: {theme_answer}")
            self.assertNotIn("..", theme_answer, f"{poem['id']}: {theme_answer}")

    def test_interactive_badge_links_have_44px_touch_targets_in_css(self) -> None:
        css = (self.dist_dir / "assets" / "styles.css").read_text(encoding="utf-8")
        match = re.search(r"(?:^|\n)a\.badge\s*\{([^}]*)\}", css, flags=re.DOTALL)
        self.assertIsNotNone(match, "В styles.css отсутствует правило a.badge для интерактивных тач-целей")
        rule_body = match.group(1) if match else ""
        min_h = re.search(r"min-height\s*:\s*(\d+(?:\.\d+)?)px", rule_body)
        min_w = re.search(r"min-width\s*:\s*(\d+(?:\.\d+)?)px", rule_body)
        self.assertIsNotNone(min_h, f"В a.badge не задан min-height в px: {rule_body}")
        self.assertIsNotNone(min_w, f"В a.badge не задан min-width в px: {rule_body}")
        self.assertGreaterEqual(float(min_h.group(1)), 44.0)
        self.assertGreaterEqual(float(min_w.group(1)), 44.0)
        self.assertNotIn("white-space: nowrap", rule_body)


class TestCustomConfigAndCli(unittest.TestCase):
    def test_custom_domain_cname_analytics_and_ad_slots_build(self) -> None:
        from build import build_site

        base_config = load_site_config(PROJECT_ROOT)
        custom_config = json.loads(json.dumps(base_config))
        custom_config["site_url"] = "https://my-stihi.ru"
        custom_config["base_path"] = ""
        custom_config["cname"] = "my-stihi.ru"
        custom_config["analytics"] = {
            "yandex_metrika_id": "12345678",
            "yandex_webmaster_verification": "ym-verify-token",
            "google_site_verification": "gsc-verify-token",
        }
        custom_config["monetization"] = {
            "ad_slots_enabled": True,
            "ad_provider": "rsya",
            "slots": {
                "poem_below_text": "R-A-111111-1",
                "hub_mid_feed": "R-A-111111-2",
            },
        }

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cfg_path = tmp_path / "custom_site.json"
            out_dir = tmp_path / "dist"
            cfg_path.write_text(json.dumps(custom_config, ensure_ascii=False, indent=2), encoding="utf-8")

            build_site(PROJECT_ROOT, out_dir=out_dir, config_path=cfg_path)

            cname_file = out_dir / "CNAME"
            self.assertTrue(cname_file.is_file())
            self.assertEqual(cname_file.read_text(encoding="utf-8").strip(), "my-stihi.ru")

            sitemap_text = (out_dir / "sitemap.xml").read_text(encoding="utf-8")
            self.assertIn("https://my-stihi.ru/", sitemap_text)
            self.assertNotIn("stihoteka.example", sitemap_text)

            robots_text = (out_dir / "robots.txt").read_text(encoding="utf-8")
            self.assertIn("Sitemap: https://my-stihi.ru/sitemap.xml", robots_text)

            llms_text = (out_dir / "llms.txt").read_text(encoding="utf-8")
            self.assertIn("https://my-stihi.ru/poets/", llms_text)
            self.assertNotIn("stihoteka.example", llms_text)

            home_html = (out_dir / "index.html").read_text(encoding="utf-8")
            self.assertIn('href="https://my-stihi.ru/"', home_html)
            self.assertIn('name="yandex-verification" content="ym-verify-token"', home_html)
            self.assertIn('name="google-site-verification" content="gsc-verify-token"', home_html)
            self.assertIn("mc.yandex.ru/metrika/tag.js", home_html)
            self.assertIn("12345678", home_html)

            poem_html = (out_dir / "poems" / "pushkin-zimnee-utro" / "index.html").read_text(encoding="utf-8")
            self.assertIn('class="ad-slot"', poem_html)
            self.assertIn("R-A-111111-1", poem_html)

            theme_html = (out_dir / "themes" / "pro-zimu" / "index.html").read_text(encoding="utf-8")
            self.assertIn('class="ad-slot"', theme_html)
            self.assertIn("R-A-111111-2", theme_html)

    def test_custom_brand_escaping_and_sw_offline_search_cache(self) -> None:
        from build import build_site

        base_config = load_site_config(PROJECT_ROOT)
        custom_config = json.loads(json.dumps(base_config))
        custom_brand = 'Лира & "Поэзия" <Классика>'
        custom_config["brand_name"] = custom_brand
        custom_config["base_path"] = '/stihi"x<1>'

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cfg_path = tmp_path / "brand_site.json"
            out_dir = tmp_path / "dist"
            cfg_path.write_text(json.dumps(custom_config, ensure_ascii=False, indent=2), encoding="utf-8")

            build_site(PROJECT_ROOT, out_dir=out_dir, config_path=cfg_path)

            # 1. icon.svg: валидный XML и aria-label из config["brand_name"]
            svg_text = (out_dir / "assets" / "icon.svg").read_text(encoding="utf-8")
            svg_root = ET.fromstring(svg_text)
            self.assertEqual(svg_root.attrib.get("aria-label"), custom_brand)
            self.assertNotIn("Стихотека", svg_text)

            # 2. <title> разделов /length/* подставляет config["brand_name"] с HTML-экранированием
            for slug in LENGTH_SLUGS.values():
                len_path = out_dir / "length" / slug / "index.html"
                len_raw = len_path.read_text(encoding="utf-8")
                len_parsed = _parse_html(len_path)
                self.assertIn(custom_brand, len_parsed.title, slug)
                self.assertNotIn("Стихотека", len_parsed.title, slug)
                self.assertNotIn(f"<title>{len_parsed.title}</title>", len_raw, "Ожидалось HTML-экранирование <title>")

            # 3. .brand-mark в шапке и подвале берёт первую букву бренда (не захардкоженную «С»)
            home_raw = (out_dir / "index.html").read_text(encoding="utf-8")
            brand_marks = re.findall(r'<span class="brand-mark"[^>]*>(.*?)</span>', home_raw)
            self.assertEqual(brand_marks, ["Л", "Л"])

            # 4. sw.js: OFFLINE_HTML с экранированием brand_name и home_url, ссылка на /favorites/,
            #    503 без молчаливой подмены главной, и ignoreSearch: true для /search/?q=...
            sw_text = (out_dir / "sw.js").read_text(encoding="utf-8")
            offline_match = re.search(r"const OFFLINE_HTML\s*=\s*(\".*?\");", sw_text, flags=re.DOTALL)
            self.assertIsNotNone(offline_match, "Не найдена константа OFFLINE_HTML в sw.js")
            offline_html = json.loads(offline_match.group(1))
            self.assertIn("Нет сети — Лира &amp; &quot;Поэзия&quot; &lt;Классика&gt;", offline_html)
            self.assertNotIn("Стихотека", offline_html)
            self.assertIn('href="/stihi&quot;x&lt;1&gt;/"', offline_html)
            self.assertIn('href="/stihi&quot;x&lt;1&gt;/favorites/"', offline_html)

            # Навигация офлайн не подменяет чужой URL кэшированной главной
            self.assertNotIn("caches.match(HOME_URL)", sw_text)
            self.assertIn("status: 503", sw_text)
            # Кэш-матчинг навигации игнорирует query-параметры (для /search/?q=...)
            self.assertRegex(sw_text, r"caches\.match\(\s*req\s*,\s*\{\s*ignoreSearch\s*:\s*true\s*\}\s*\)")

            # Проверка HTML-экранирования самой первой буквы .brand-mark, если бренд начинается с '<'
            lt_config = json.loads(json.dumps(base_config))
            lt_config["brand_name"] = "<Лира>"
            lt_cfg_path = tmp_path / "lt_site.json"
            lt_out_dir = tmp_path / "dist_lt"
            lt_cfg_path.write_text(json.dumps(lt_config, ensure_ascii=False, indent=2), encoding="utf-8")
            build_site(PROJECT_ROOT, out_dir=lt_out_dir, config_path=lt_cfg_path)
            lt_home = (lt_out_dir / "index.html").read_text(encoding="utf-8")
            lt_marks = re.findall(r'<span class="brand-mark"[^>]*>(.*?)</span>', lt_home)
            self.assertEqual(lt_marks, ["&lt;", "&lt;"])

    def test_build_cli_fails_with_russian_message_on_invalid_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            bad_cfg = tmp_path / "bad_site.json"
            bad_cfg.write_text(
                json.dumps({"brand_name": "", "site_url": "not-a-url", "language": "ru"}),
                encoding="utf-8",
            )
            out_dir = tmp_path / "dist"
            res = subprocess.run(
                [
                    sys.executable,
                    str(PROJECT_ROOT / "build.py"),
                    "--out",
                    str(out_dir),
                    "--config",
                    str(bad_cfg),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertNotEqual(res.returncode, 0)
            combined = res.stdout + "\n" + res.stderr
            self.assertIn("site_url", combined)
            self.assertTrue(
                bool(re.search(r"[А-Яа-яЁё]", combined)),
                f"Ожидалось понятное сообщение на русском: {combined}",
            )


if __name__ == "__main__":
    unittest.main()
