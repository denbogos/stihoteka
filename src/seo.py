"""SEO-слой: URL, Schema.org JSON-LD, FAQ, sitemap.xml, robots.txt, llms.txt и search-index.json."""

from __future__ import annotations

import json
import re
from typing import Any
from xml.sax.saxutils import escape as xml_escape

from src.content import Catalog, compute_poem_metrics, normalize_newlines


def _pluralize_ru(count: int, one: str, few: str, many: str) -> str:
    abs_n = abs(count)
    mod100 = abs_n % 100
    mod10 = abs_n % 10
    if 11 <= mod100 <= 14:
        return many
    if mod10 == 1:
        return one
    if 2 <= mod10 <= 4:
        return few
    return many


def normalize_search_text(text: str) -> str:
    cleaned = text.lower().replace("ё", "е")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def build_url(config: dict[str, Any], rel_path: str, absolute: bool = False) -> str:
    raw_base = str(config.get("base_path") or "").strip()
    base_prefix = "" if raw_base in ("", "/") else "/" + raw_base.strip("/")

    cleaned_rel = rel_path.strip()
    if cleaned_rel in ("", "/"):
        path = f"{base_prefix}/" if base_prefix else "/"
    else:
        if not cleaned_rel.startswith("/"):
            cleaned_rel = "/" + cleaned_rel
        path = f"{base_prefix}{cleaned_rel}"

    if not absolute:
        return path

    site_url = str(config.get("site_url") or "").strip().rstrip("/")
    return f"{site_url}{path}"


def _format_grades_ru(grades: list[int]) -> str:
    sorted_grades = sorted(set(grades))
    if not sorted_grades:
        return ""
    if len(sorted_grades) == 1:
        return f"{sorted_grades[0]} классе"
    if len(sorted_grades) == 2:
        return f"{sorted_grades[0]} и {sorted_grades[1]} классах"
    head = ", ".join(str(g) for g in sorted_grades[:-1])
    return f"{head} и {sorted_grades[-1]} классах"


def build_poem_faq(
    poem: dict[str, Any],
    poet: dict[str, Any],
    themes: list[dict[str, Any]],
) -> list[dict[str, str]]:
    title = str(poem.get("title", "")).strip()
    year = poem.get("year", "")
    analysis = poem.get("analysis") or {}

    line_count = poem.get("line_count")
    stanza_count = poem.get("stanza_count")
    if line_count is None or stanza_count is None:
        metrics = compute_poem_metrics(str(poem.get("text", "")))
        line_count = metrics["line_count"]
        stanza_count = metrics["stanza_count"]

    lines_word = _pluralize_ru(int(line_count), "строка", "строки", "строк")
    stanzas_word = _pluralize_ru(int(stanza_count), "строфа", "строфы", "строф")

    year_str = str(year).strip()
    if year_str.isdigit():
        year_answer = f"Стихотворение «{title}» написано в {year_str} году."
    else:
        year_answer = f"Время написания стихотворения «{title}» — {year_str}."

    grades = [g for g in (poem.get("grades") or []) if isinstance(g, int)]
    if grades:
        grades_answer = (
            f"По школьной программе стихотворение «{title}» обычно изучают "
            f"и учат наизусть в {_format_grades_ru(grades)}."
        )
    else:
        grades_answer = (
            f"Стихотворение «{title}» входит в круг внеклассного чтения "
            "русской классической поэзии."
        )

    theme_titles = [str(t.get("title", "")).strip() for t in themes if t.get("title")]
    theme_suffix = (
        f" Подборки: {', '.join(theme_titles)}."
        if theme_titles
        else ""
    )

    meter = str(analysis.get("meter", "")).strip()
    rhyme = str(analysis.get("rhyme", "")).strip()
    theme_text = str(analysis.get("theme", "")).strip()
    idea_text = str(analysis.get("idea", "")).strip()

    if theme_text and not theme_text.endswith((".", "!", "?")):
        theme_text += "."
    if idea_text and not idea_text.endswith((".", "!", "?")):
        idea_text += "."

    theme_parts: list[str] = []
    if theme_text:
        theme_parts.append(f"Главная тема — {theme_text}")
    if idea_text:
        theme_parts.append(idea_text)
    theme_answer = f"{' '.join(theme_parts)}{theme_suffix}".strip()

    return [
        {
            "question": f"Кто написал стихотворение «{title}»?",
            "answer": (
                f"Автор стихотворения «{title}» — {poet['name']} "
                f"({poet['birth_year']}–{poet['death_year']})."
            ),
        },
        {
            "question": f"В каком году написано стихотворение «{title}»?",
            "answer": year_answer,
        },
        {
            "question": f"Какой стихотворный размер у стихотворения «{title}»?",
            "answer": (
                f"Стихотворный размер — {meter}; рифмовка — {rhyme}. "
                f"Объём произведения: {line_count} {lines_word} ({stanza_count} {stanzas_word})."
            ),
        },
        {
            "question": f"В каком классе изучают стихотворение «{title}»?",
            "answer": grades_answer,
        },
        {
            "question": f"Какая главная тема стихотворения «{title}»?",
            "answer": theme_answer,
        },
    ]


def render_json_ld(objects: list[dict[str, Any]]) -> str:
    blocks: list[str] = []
    for obj in objects:
        if not obj:
            continue
        serialized = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
        safe_json = serialized.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
        blocks.append(f'<script type="application/ld+json">{safe_json}</script>')
    return "\n".join(blocks)


def schema_website(config: dict[str, Any]) -> dict[str, Any]:
    site_root = build_url(config, "/", absolute=True)
    search_url = build_url(config, "/search/", absolute=True)
    return {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": config.get("brand_name", "Стихотека"),
        "description": config.get("tagline", ""),
        "url": site_root,
        "inLanguage": config.get("language", "ru"),
        "potentialAction": {
            "@type": "SearchAction",
            "target": f"{search_url}?q={{search_term_string}}",
            "query-input": "required name=search_term_string",
        },
    }


def schema_breadcrumbs(config: dict[str, Any], items: list[tuple[str, str]]) -> dict[str, Any]:
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": idx,
                "name": name,
                "item": build_url(config, rel_path, absolute=True),
            }
            for idx, (name, rel_path) in enumerate(items, start=1)
        ],
    }


def schema_poet(
    config: dict[str, Any],
    poet: dict[str, Any],
    poems: list[dict[str, Any]],
) -> dict[str, Any]:
    poet_url = build_url(config, f"/poets/{poet['id']}/", absolute=True)
    data: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "Person",
        "name": poet["name"],
        "alternateName": poet["short_name"],
        "description": poet.get("bio_short", ""),
        "url": poet_url,
        "birthDate": str(poet["birth_year"]),
        "deathDate": str(poet["death_year"]),
        "mainEntityOfPage": poet_url,
    }
    if poems:
        data["workExample"] = [
            {
                "@type": "CreativeWork",
                "name": p["title"],
                "url": build_url(config, f"/poems/{p['id']}/", absolute=True),
            }
            for p in poems[:25]
        ]
    return data


def schema_poem(
    config: dict[str, Any],
    poem: dict[str, Any],
    poet: dict[str, Any],
    themes: list[dict[str, Any]],
) -> dict[str, Any]:
    poem_url = build_url(config, f"/poems/{poem['id']}/", absolute=True)
    poet_url = build_url(config, f"/poets/{poet['id']}/", absolute=True)
    analysis = poem.get("analysis") or {}
    keywords = ", ".join(str(t["title"]) for t in themes if t.get("title"))

    data: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "CreativeWork",
        "additionalType": "https://www.wikidata.org/wiki/Q5185279",
        "name": poem["title"],
        "headline": f"{poem['title']} — {poet['short_name']}",
        "url": poem_url,
        "mainEntityOfPage": poem_url,
        "inLanguage": config.get("language", "ru"),
        "genre": "Поэзия",
        "dateCreated": str(poem["year"]),
        "description": analysis.get("summary", ""),
        "isAccessibleForFree": True,
        "license": "https://creativecommons.org/publicdomain/mark/1.0/",
        "author": {
            "@type": "Person",
            "name": poet["name"],
            "url": poet_url,
        },
        "text": poem.get("text", ""),
    }
    if keywords:
        data["keywords"] = keywords
    if poem.get("word_count") is not None:
        data["wordCount"] = int(poem["word_count"])
    return data


def schema_faq(faq_items: list[dict[str, str]]) -> dict[str, Any]:
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": item["question"],
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": item["answer"],
                },
            }
            for item in faq_items
            if item.get("question") and item.get("answer")
        ],
    }


def schema_collection(
    config: dict[str, Any],
    title: str,
    description: str,
    rel_path: str,
    poems: list[dict[str, Any]],
) -> dict[str, Any]:
    page_url = build_url(config, rel_path, absolute=True)
    return {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": title,
        "description": description,
        "url": page_url,
        "inLanguage": config.get("language", "ru"),
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(poems),
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": idx,
                    "name": poem["title"],
                    "url": build_url(config, f"/poems/{poem['id']}/", absolute=True),
                }
                for idx, poem in enumerate(poems, start=1)
            ],
        },
    }


def render_sitemap_xml(config: dict[str, Any], url_entries: list[dict[str, Any]]) -> str:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for entry in url_entries:
        raw_loc = str(entry.get("loc", "")).strip()
        if not raw_loc:
            continue
        if raw_loc.startswith(("http://", "https://")):
            loc = raw_loc
        else:
            loc = build_url(config, raw_loc, absolute=True)

        lines.append("  <url>")
        lines.append(f"    <loc>{xml_escape(loc)}</loc>")
        lastmod = entry.get("lastmod")
        if lastmod:
            lines.append(f"    <lastmod>{xml_escape(str(lastmod))}</lastmod>")
        changefreq = entry.get("changefreq")
        if changefreq:
            lines.append(f"    <changefreq>{xml_escape(str(changefreq))}</changefreq>")
        priority = entry.get("priority")
        if priority is not None and str(priority).strip():
            lines.append(f"    <priority>{xml_escape(str(priority))}</priority>")
        lines.append("  </url>")

    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def render_robots_txt(config: dict[str, Any]) -> str:
    sitemap_url = build_url(config, "/sitemap.xml", absolute=True)
    return (
        "User-agent: *\n"
        "Allow: /\n"
        "\n"
        f"Sitemap: {sitemap_url}\n"
    )


def render_llms_txt(config: dict[str, Any], catalog: Catalog) -> str:
    brand = config.get("brand_name", "Стихотека")
    tagline = config.get("tagline", "")
    lines: list[str] = [
        f"# {brand}",
        "",
        f"> {tagline}",
        "",
        (
            f"Каталог русской классической поэзии в общественном достоянии: "
            f"{len(catalog.poems)} стихотворений, {len(catalog.poets)} поэтов, "
            f"{len(catalog.grades)} школьных классов и {len(catalog.themes)} тематических подборок. "
            "На каждой странице доступны канонический текст, краткий литературный разбор, FAQ и тренажёр заучивания наизусть."
        ),
        "",
        "## Основные разделы",
        f"- [Главная]({build_url(config, '/', absolute=True)}): обзор каталога, поиск и «Стих дня»",
        f"- [Поэты]({build_url(config, '/poets/', absolute=True)}): каталог русских поэтов-классиков",
        f"- [Школьные классы]({build_url(config, '/grades/', absolute=True)}): программа с 1 по 11 класс",
        f"- [Темы и подборки]({build_url(config, '/themes/', absolute=True)}): тематические коллекции стихов",
        f"- [По длине]({build_url(config, '/length/', absolute=True)}): короткие, средние и длинные стихи",
        f"- [Алфавитный указатель]({build_url(config, '/alphabet/', absolute=True)}): указатель А–Я",
        f"- [Поиск по стихам]({build_url(config, '/search/', absolute=True)}): мгновенный поиск по строчке и фильтрам",
        "",
        "## Поэты",
    ]
    for poet in catalog.poets:
        count = len(catalog.poems_by_poet.get(poet["id"], []))
        poet_url = build_url(config, f"/poets/{poet['id']}/", absolute=True)
        lines.append(
            f"- [{poet['name']}]({poet_url}) ({poet['birth_year']}–{poet['death_year']}): "
            f"{count} {_pluralize_ru(count, 'стихотворение', 'стихотворения', 'стихотворений')}"
        )

    lines.append("")
    lines.append("## Школьные классы")
    for grade in sorted(catalog.grades, key=lambda g: g.get("grade", 0)):
        grade_url = build_url(config, f"/grades/{grade['id']}/", absolute=True)
        lines.append(f"- [{grade['title']}]({grade_url})")

    lines.append("")
    lines.append("## Тематические подборки")
    for theme in catalog.themes:
        theme_url = build_url(config, f"/themes/{theme['id']}/", absolute=True)
        lines.append(f"- [{theme['title']}]({theme_url}): {theme.get('description', '')}")

    featured_poems = [p for p in catalog.poems if p.get("featured")]
    highlight = featured_poems if featured_poems else catalog.poems[:15]
    lines.append("")
    lines.append("## Избранные стихотворения")
    for poem in highlight[:25]:
        poet = catalog.poets_by_id.get(poem["poet_id"], {})
        poet_short = poet.get("short_name", poem["poet_id"])
        poem_url = build_url(config, f"/poems/{poem['id']}/", absolute=True)
        lines.append(f"- [{poem['title']} — {poet_short}]({poem_url}) ({poem['year']})")

    return "\n".join(lines) + "\n"


def _build_poem_snippet(text: str, max_lines: int = 3) -> str:
    non_empty = [
        line.strip()
        for line in normalize_newlines(text).split("\n")
        if line.strip()
    ]
    return "\n".join(non_empty[:max_lines])


def build_search_index(config: dict[str, Any], catalog: Catalog) -> list[dict[str, Any]]:
    index: list[dict[str, Any]] = []
    for poem in catalog.poems:
        poet = catalog.poets_by_id.get(poem["poet_id"], {})
        poet_name = str(poet.get("name", ""))
        poet_short = str(poet.get("short_name", ""))
        raw_text = str(poem.get("text", ""))
        searchable_blob = " ".join(
            [
                str(poem.get("title", "")),
                poet_name,
                poet_short,
                raw_text,
            ]
        )
        index.append(
            {
                "id": poem["id"],
                "title": poem["title"],
                "url": build_url(config, f"/poems/{poem['id']}/", absolute=False),
                "poet_id": poem["poet_id"],
                "poet_name": poet_name,
                "poet_short": poet_short,
                "year": poem["year"],
                "grades": list(poem.get("grades", [])),
                "themes": list(poem.get("themes", [])),
                "length_category": poem.get("length_category", "short"),
                "line_count": int(poem.get("line_count", 0)),
                "first_line": str(poem.get("first_line", "")),
                "snippet": _build_poem_snippet(raw_text, max_lines=3),
                "normalized_text": normalize_search_text(searchable_blob),
                "featured": bool(poem.get("featured", False)),
            }
        )
    return index
