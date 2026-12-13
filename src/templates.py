"""HTML-шаблоны всех страниц статического сайта «Стихотека»."""

from __future__ import annotations

from html import escape
import json
import re
from typing import Any

from src.content import (
    LENGTH_BOUNDS,
    LENGTH_LABELS,
    LENGTH_SLUGS,
    Catalog,
    split_stanzas,
)
from src.seo import (
    build_poem_faq,
    build_url,
    render_json_ld,
    schema_breadcrumbs,
    schema_collection,
    schema_faq,
    schema_poem,
    schema_poet,
    schema_website,
)

LENGTH_DESCRIPTIONS: dict[str, dict[str, str]] = {
    "short": {
        "title": "Короткие стихи (до 12 строк)",
        "h1": "Короткие стихи русских поэтов (до 12 строк)",
        "seo_title": "Короткие стихи до 12 строк — легко выучить наизусть",
        "seo_description": "Подборка коротких стихотворений русских классиков до 12 строк: быстрые тексты для заучивания в школе с разборами и тренажёром.",
        "intro": "Короткие стихотворения объёмом до 12 строк удобно учить наизусть за один вечер. Здесь собраны лаконичные жемчужины классической поэзии с разбором и тренажёром.",
        "badge": "До 12 строк",
    },
    "medium": {
        "title": "Средние стихи (13–28 строк)",
        "h1": "Средние стихи русских поэтов (13–28 строк)",
        "seo_title": "Средние стихи 13–28 строк — классика для школы и души",
        "seo_description": "Классические стихотворения среднего объёма (13–28 строк): Пушкин, Лермонтов, Есенин, Тютчев, Фет и другие поэты с разборами и тренажёром.",
        "intro": "Стихотворения среднего объёма (от 13 до 28 строк) составляют основу школьной программы. Учите их по строфам во встроенном тренажёре.",
        "badge": "13–28 строк",
    },
    "long": {
        "title": "Длинные стихи (от 29 строк)",
        "h1": "Длинные стихи и басни русских поэтов (от 29 строк)",
        "seo_title": "Длинные стихи от 29 строк — басни, баллады и крупные стихотворения",
        "seo_description": "Крупные стихотворения, баллады и басни русских классиков от 29 строк с каноническими текстами, разборами и пошаговым тренажёром по строфам.",
        "intro": "В этом разделе собраны развёрнутые стихотворения, баллады и басни объёмом от 29 строк. Разбейте заучивание на строфы с помощью интерактивного тренажёра.",
        "badge": "От 29 строк",
    },
}

_NAV_ITEMS: tuple[tuple[str, str, str], ...] = (
    ("poets", "Поэты", "/poets/"),
    ("grades", "Классы", "/grades/"),
    ("themes", "Темы", "/themes/"),
    ("length", "По длине", "/length/"),
    ("alphabet", "Алфавит", "/alphabet/"),
    ("search", "Поиск", "/search/"),
)


def _esc(value: Any) -> str:
    return escape(str(value if value is not None else ""), quote=True)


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


def _safe_json(data: Any) -> str:
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return raw.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def _excerpt_lines(text: str, limit: int = 3) -> str:
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    return "\n".join(lines[:limit])


def _format_reading_time(seconds: int) -> str:
    if seconds < 60:
        return f"~{seconds} сек чтения"
    minutes = max(1, round(seconds / 60))
    return f"~{minutes} мин чтения"


def _letter_anchor(letter: str) -> str:
    return f"letter-{ord(letter):x}" if letter else "letter-0"


def _render_metrika_head(metrika_id: str) -> str:
    cleaned = metrika_id.strip()
    if not cleaned:
        return ""
    numeric_id = re.sub(r"[^0-9]", "", cleaned)
    if not numeric_id:
        return ""
    return (
        "<script>"
        "window.ym=window.ym||function(){(window.ym.a=window.ym.a||[]).push(arguments);};"
        "window.ym.l=1*new Date();"
        '(function(){var s=document.createElement("script");s.async=true;'
        's.src="https://mc.yandex.ru/metrika/tag.js";'
        "document.head.appendChild(s);})();"
        f"window.ym({numeric_id},'init',{{clickmap:true,trackLinks:true,accurateTrackBounce:true}});"
        "</script>"
        f'<noscript><div><img src="https://mc.yandex.ru/watch/{numeric_id}" '
        'style="position:absolute;left:-9999px;" alt=""></div></noscript>'
    )


def render_ad_slot(config: dict[str, Any], slot_key: str) -> str:
    monetization = config.get("monetization") or {}
    if monetization.get("ad_slots_enabled") is not True:
        return ""
    slots = monetization.get("slots") or {}
    slot_code = str(slots.get(slot_key) or "").strip()
    if not slot_code:
        return ""
    provider = str(monetization.get("ad_provider") or "rsya").strip() or "rsya"
    return (
        f'<aside class="ad-slot" data-ad-slot="{_esc(slot_key)}" '
        f'data-ad-provider="{_esc(provider)}" data-ad-code="{_esc(slot_code)}" '
        'aria-label="Рекламный блок">'
        '<span class="ad-slot-label">Реклама</span>'
        f'<div id="ad-{_esc(slot_key)}" data-rsya-block="{_esc(slot_code)}"></div>'
        "</aside>"
    )


def render_breadcrumbs(config: dict[str, Any], items: list[tuple[str, str]]) -> str:
    parts: list[str] = []
    last_idx = len(items) - 1
    for idx, (label, rel_path) in enumerate(items):
        if idx == last_idx:
            parts.append(f'<li aria-current="page"><span>{_esc(label)}</span></li>')
        else:
            href = build_url(config, rel_path, absolute=False)
            parts.append(f'<li><a href="{_esc(href)}">{_esc(label)}</a></li>')
    return (
        '<nav class="breadcrumbs" aria-label="Хлебные крошки">'
        f"<ol>{''.join(parts)}</ol>"
        "</nav>"
    )


def render_poem_card(config: dict[str, Any], catalog: Catalog, poem: dict[str, Any]) -> str:
    poet = catalog.poets_by_id.get(poem["poet_id"], {})
    poet_short = str(poet.get("short_name") or poem["poet_id"])
    poem_url = build_url(config, f"/poems/{poem['id']}/", absolute=False)
    trainer_url = f"{poem_url}#trainer"
    line_count = int(poem.get("line_count", 0))
    lines_word = _pluralize_ru(line_count, "строка", "строки", "строк")
    grades = poem.get("grades") or []
    grades_badge = (
        f'<span class="badge">{_esc(", ".join(str(g) for g in sorted(grades)))} кл.</span>'
        if grades
        else ""
    )
    excerpt = _excerpt_lines(str(poem.get("text", "")), limit=2)
    return (
        '<article class="card">'
        f'<h3 class="card-title"><a href="{_esc(poem_url)}">{_esc(poem["title"])}</a></h3>'
        '<div class="card-meta">'
        f'<span>{_esc(poet_short)}, {_esc(poem["year"])}</span>'
        f'<span class="badge">{line_count} {lines_word}</span>'
        f"{grades_badge}"
        f'<span class="badge badge--learned" data-learned-badge="{_esc(poem["id"])}" hidden>Выучено</span>'
        "</div>"
        f'<p class="card-excerpt">{_esc(excerpt)}</p>'
        '<div class="card-actions">'
        f'<a class="btn btn--primary btn--sm" href="{_esc(poem_url)}">Читать</a>'
        f'<a class="btn btn--sm" href="{_esc(trainer_url)}">Учить</a>'
        "</div>"
        "</article>"
    )


def _render_poem_grid_with_optional_ad(
    config: dict[str, Any],
    catalog: Catalog,
    poems: list[dict[str, Any]],
) -> str:
    ad_html = render_ad_slot(config, "hub_mid_feed")
    if not ad_html or len(poems) < 4:
        cards = "".join(render_poem_card(config, catalog, p) for p in poems)
        grid_html = f'<div class="card-grid">{cards}</div>{ad_html}'
    else:
        split_at = min(6, len(poems) // 2)
        first_cards = "".join(render_poem_card(config, catalog, p) for p in poems[:split_at])
        rest_cards = "".join(render_poem_card(config, catalog, p) for p in poems[split_at:])
        grid_html = (
            f'<div class="card-grid">{first_cards}</div>'
            f"{ad_html}"
            f'<div class="card-grid">{rest_cards}</div>'
        )
    if len(poems) > 40:
        return f'<div class="poem-feed" data-collapsible-list data-page-size="40">{grid_html}</div>'
    return grid_html


def render_page(
    config: dict[str, Any],
    *,
    title: str,
    description: str,
    rel_path: str,
    body_html: str,
    active_nav: str = "",
    og_type: str = "website",
    json_ld: list[dict[str, Any]] | None = None,
    extra_scripts: list[str] | None = None,
    noindex: bool = False,
) -> str:
    brand = str(config.get("brand_name") or "Стихотека").strip() or "Стихотека"
    brand_mark = brand[0].upper()
    tagline = str(config.get("tagline") or "")
    copyright_note = str(config.get("copyright_note") or "")
    lang = str(config.get("language") or "ru")
    locale = str(config.get("locale") or "ru_RU")
    theme_color = str(config.get("theme_color") or "#7A1F2B")
    raw_base = str(config.get("base_path") or "").strip()
    base_path = "" if raw_base in ("", "/") else "/" + raw_base.strip("/")

    canonical_url = "" if noindex else build_url(config, rel_path, absolute=True)
    og_url = canonical_url or build_url(config, "/", absolute=True)
    og_image = build_url(config, "/assets/og-image.png", absolute=True)

    analytics = config.get("analytics") or {}
    ym_verify = str(analytics.get("yandex_webmaster_verification") or "").strip()
    gsc_verify = str(analytics.get("google_site_verification") or "").strip()
    metrika_id = str(analytics.get("yandex_metrika_id") or "").strip()

    head_extras: list[str] = []
    if noindex:
        head_extras.append('<meta name="robots" content="noindex, follow">')
    if canonical_url:
        head_extras.append(f'<link rel="canonical" href="{_esc(canonical_url)}">')
    if ym_verify:
        head_extras.append(f'<meta name="yandex-verification" content="{_esc(ym_verify)}">')
    if gsc_verify:
        head_extras.append(f'<meta name="google-site-verification" content="{_esc(gsc_verify)}">')

    json_ld_html = render_json_ld(json_ld or [])
    metrika_html = _render_metrika_head(metrika_id)

    fouc_script = (
        "<script>(function(){try{"
        'var t=localStorage.getItem("stihoteka:theme");'
        'if(t==="light"||t==="sepia"||t==="dark"){'
        'document.documentElement.setAttribute("data-theme",t);'
        'var m=document.querySelector(\'meta[name="theme-color"]\');'
        'if(m){m.setAttribute("content",t==="dark"?"#161412":t==="sepia"?"#6E241C":"#7A1F2B");}'
        "}"
        'var f=localStorage.getItem("stihoteka:fontSize");'
        'if(f==="sm"||f==="md"||f==="lg"||f==="xl"){'
        'document.documentElement.setAttribute("data-font-size",f);'
        "}"
        "}catch(e){}})();</script>"
    )

    nav_links: list[str] = []
    for nav_key, nav_label, nav_path in _NAV_ITEMS:
        href = build_url(config, nav_path, absolute=False)
        is_active = active_nav == nav_key
        cls = "nav-link is-active" if is_active else "nav-link"
        current_attr = ' aria-current="page"' if is_active else ""
        nav_links.append(f'<a class="{cls}" href="{_esc(href)}"{current_attr}>{_esc(nav_label)}</a>')

    fav_href = build_url(config, "/favorites/", absolute=False)
    fav_active = active_nav == "favorites"
    fav_cls = "nav-link is-active" if fav_active else "nav-link"
    fav_current = ' aria-current="page"' if fav_active else ""
    nav_links.append(
        f'<a class="{fav_cls}" href="{_esc(fav_href)}"{fav_current}>'
        'Избранное <span class="fav-count-badge" data-fav-count data-empty="true">0</span>'
        "</a>"
    )

    scripts_list = ["/assets/app.js", *(extra_scripts or [])]
    scripts_html = "\n".join(
        f'<script src="{_esc(build_url(config, src, absolute=False))}" defer></script>'
        for src in scripts_list
    )

    home_href = build_url(config, "/", absolute=False)
    styles_href = build_url(config, "/assets/styles.css", absolute=False)
    manifest_href = build_url(config, "/manifest.webmanifest", absolute=False)
    favicon_ico_href = build_url(config, "/favicon.ico", absolute=False)
    icon_svg_href = build_url(config, "/assets/icon.svg", absolute=False)
    favicon_32_href = build_url(config, "/assets/favicon-32.png", absolute=False)
    favicon_48_href = build_url(config, "/assets/favicon-48.png", absolute=False)
    favicon_120_href = build_url(config, "/assets/favicon-120.png", absolute=False)
    apple_icon_href = build_url(config, "/assets/icon-192.png", absolute=False)

    return (
        "<!DOCTYPE html>\n"
        f'<html lang="{_esc(lang)}" data-theme="light" data-font-size="md">\n'
        "<head>\n"
        '  <meta charset="utf-8">\n'
        '  <meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"  <title>{_esc(title)}</title>\n"
        f'  <meta name="description" content="{_esc(description)}">\n'
        f'  <meta name="stihoteka-base-path" content="{_esc(base_path)}">\n'
        f'  <meta name="theme-color" content="{_esc(theme_color)}">\n'
        + "".join(f"  {tag}\n" for tag in head_extras)
        + f'  <meta property="og:title" content="{_esc(title)}">\n'
        f'  <meta property="og:description" content="{_esc(description)}">\n'
        f'  <meta property="og:type" content="{_esc(og_type)}">\n'
        f'  <meta property="og:url" content="{_esc(og_url)}">\n'
        f'  <meta property="og:image" content="{_esc(og_image)}">\n'
        f'  <meta property="og:locale" content="{_esc(locale)}">\n'
        f'  <meta property="og:site_name" content="{_esc(brand)}">\n'
        '  <meta name="twitter:card" content="summary_large_image">\n'
        f'  <meta name="twitter:title" content="{_esc(title)}">\n'
        f'  <meta name="twitter:description" content="{_esc(description)}">\n'
        f'  <meta name="twitter:image" content="{_esc(og_image)}">\n'
        f'  <link rel="manifest" href="{_esc(manifest_href)}">\n'
        f'  <link rel="icon" href="{_esc(favicon_ico_href)}" sizes="any">\n'
        f'  <link rel="shortcut icon" href="{_esc(favicon_ico_href)}">\n'
        f'  <link rel="icon" type="image/svg+xml" href="{_esc(icon_svg_href)}">\n'
        f'  <link rel="icon" type="image/png" sizes="32x32" href="{_esc(favicon_32_href)}">\n'
        f'  <link rel="icon" type="image/png" sizes="48x48" href="{_esc(favicon_48_href)}">\n'
        f'  <link rel="icon" type="image/png" sizes="120x120" href="{_esc(favicon_120_href)}">\n'
        f'  <link rel="apple-touch-icon" sizes="192x192" href="{_esc(apple_icon_href)}">\n'
        f"  {fouc_script}\n"
        f'  <link rel="stylesheet" href="{_esc(styles_href)}">\n'
        + (f"  {json_ld_html}\n" if json_ld_html else "")
        + (f"  {metrika_html}\n" if metrika_html else "")
        + "</head>\n"
        "<body>\n"
        '  <a class="skip-link" href="#main-content">Перейти к содержанию</a>\n'
        '  <header class="site-header">\n'
        '    <div class="container site-header-inner">\n'
        f'      <a class="brand" href="{_esc(home_href)}">'
        f'<span class="brand-mark" aria-hidden="true">{_esc(brand_mark)}</span>'
        f"<span>{_esc(brand)}</span></a>\n"
        '      <button type="button" class="nav-toggle" data-nav-toggle aria-expanded="false" '
        'aria-controls="site-nav" aria-label="Открыть меню навигации">☰</button>\n'
        '      <nav class="site-nav" id="site-nav" data-nav-menu aria-label="Основная навигация">\n'
        f"        {''.join(nav_links)}\n"
        "      </nav>\n"
        "    </div>\n"
        "  </header>\n"
        '  <div class="offline-banner" data-offline-banner role="status" aria-live="polite" hidden>'
        "Нет подключения к сети — доступны сохранённые и ранее открытые стихи."
        "</div>\n"
        '  <main id="main-content">\n'
        f"{body_html}\n"
        "  </main>\n"
        '  <footer class="site-footer">\n'
        '    <div class="container">\n'
        '      <div class="footer-grid">\n'
        "        <div>\n"
        f'          <a class="brand" href="{_esc(home_href)}">'
        f'<span class="brand-mark" aria-hidden="true">{_esc(brand_mark)}</span>'
        f"<span>{_esc(brand)}</span></a>\n"
        f'          <p class="muted" style="margin-top:0.5rem;">{_esc(tagline)}</p>\n'
        '          <div class="control-group" role="group" aria-label="Тема оформления" style="margin-top:0.75rem;">\n'
        '            <button type="button" class="theme-btn" data-theme-btn="light" aria-pressed="true">Светлая</button>\n'
        '            <button type="button" class="theme-btn" data-theme-btn="sepia" aria-pressed="false">Сепия</button>\n'
        '            <button type="button" class="theme-btn" data-theme-btn="dark" aria-pressed="false">Тёмная</button>\n'
        "          </div>\n"
        "        </div>\n"
        "        <div>\n"
        "          <h3>Каталог</h3>\n"
        '          <ul class="footer-links">\n'
        f'            <li><a href="{_esc(build_url(config, "/poets/"))}">Русские поэты-классики</a></li>\n'
        f'            <li><a href="{_esc(build_url(config, "/grades/"))}">Школьная программа 1–11 классов</a></li>\n'
        f'            <li><a href="{_esc(build_url(config, "/themes/"))}">Тематические подборки</a></li>\n'
        f'            <li><a href="{_esc(build_url(config, "/alphabet/"))}">Алфавитный указатель А–Я</a></li>\n'
        "          </ul>\n"
        "        </div>\n"
        "        <div>\n"
        "          <h3>Для учёбы и чтения</h3>\n"
        '          <ul class="footer-links">\n'
        f'            <li><a href="{_esc(build_url(config, "/search/"))}">Поиск по строчке и фильтрам</a></li>\n'
        f'            <li><a href="{_esc(build_url(config, "/favorites/"))}">Избранные стихи</a></li>\n'
        f'            <li><a href="{_esc(build_url(config, "/length/korotkie/"))}">Короткие стихи (до 12 строк)</a></li>\n'
        f'            <li><a href="{_esc(build_url(config, "/length/srednie/"))}">Средние стихи (13–28 строк)</a></li>\n'
        f'            <li><a href="{_esc(build_url(config, "/length/dlinnye/"))}">Длинные стихи (от 29 строк)</a></li>\n'
        "          </ul>\n"
        "        </div>\n"
        "      </div>\n"
        '      <div class="footer-bottom">\n'
        f"        <span>{_esc(copyright_note)}</span>\n"
        "      </div>\n"
        "    </div>\n"
        "  </footer>\n"
        f"  {scripts_html}\n"
        "</body>\n"
        "</html>\n"
    )


def render_home_page(config: dict[str, Any], catalog: Catalog) -> str:
    brand = str(config.get("brand_name") or "Стихотека").strip() or "Стихотека"
    poems_count = len(catalog.poems)
    poets_count = len(catalog.poets)
    themes_count = len(catalog.themes)

    title = f"{brand} — русская классическая поэзия: стихи, разборы и тренажёр заучивания"
    description = (
        f"Библиотека русской классической поэзии: {poems_count} канонических стихотворений "
        f"{poets_count} поэтов, школьная программа 1–11 классов, {themes_count} тем, "
        "краткие разборы и тренажёр заучивания наизусть."
    )

    featured_poems = [p for p in catalog.poems if p.get("featured")] or list(catalog.poems)
    pod = featured_poems[0]
    pod_poet = catalog.poets_by_id.get(pod["poet_id"], {})
    pod_poet_label = str(pod_poet.get("short_name") or pod["poet_id"])
    pod_url = build_url(config, f"/poems/{pod['id']}/", absolute=False)
    pod_excerpt = _excerpt_lines(str(pod.get("text", "")), limit=3)

    grade_chips = []
    for grade in sorted(catalog.grades, key=lambda g: g["grade"]):
        g_count = len(catalog.poems_by_grade.get(grade["grade"], []))
        g_url = build_url(config, f"/grades/{grade['id']}/", absolute=False)
        grade_chips.append(
            f'<li><a class="chip" href="{_esc(g_url)}">'
            f'{grade["grade"]} класс <span class="chip-count">{g_count}</span>'
            "</a></li>"
        )

    poet_cards = []
    for poet in catalog.poets[:8]:
        p_count = len(catalog.poems_by_poet.get(poet["id"], []))
        p_url = build_url(config, f"/poets/{poet['id']}/", absolute=False)
        p_word = _pluralize_ru(p_count, "стих", "стиха", "стихов")
        poet_cards.append(
            '<article class="card">'
            f'<h3 class="card-title"><a href="{_esc(p_url)}">{_esc(poet["name"])}</a></h3>'
            '<div class="card-meta">'
            f'<span>{poet["birth_year"]}–{poet["death_year"]}</span>'
            f'<span class="badge">{p_count} {p_word}</span>'
            "</div>"
            f'<p class="muted" style="font-size:0.9rem;">{_esc(poet["bio_short"])}</p>'
            "</article>"
        )

    theme_chips = []
    for theme in catalog.themes:
        t_count = len(catalog.poems_by_theme.get(theme["id"], []))
        t_url = build_url(config, f"/themes/{theme['id']}/", absolute=False)
        theme_chips.append(
            f'<li><a class="chip" href="{_esc(t_url)}">'
            f'{_esc(theme["title"])} <span class="chip-count">{t_count}</span>'
            "</a></li>"
        )

    short_and_featured: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for p in catalog.poems_by_length.get("short", []):
        if p.get("featured") and p["id"] not in seen_ids:
            short_and_featured.append(p)
            seen_ids.add(p["id"])
    for p in featured_poems:
        if len(short_and_featured) >= 6:
            break
        if p["id"] not in seen_ids:
            short_and_featured.append(p)
            seen_ids.add(p["id"])

    popular_cards = "".join(render_poem_card(config, catalog, p) for p in short_and_featured[:6])

    length_cards = []
    for key in ("short", "medium", "long"):
        meta = LENGTH_DESCRIPTIONS[key]
        slug = LENGTH_SLUGS[key]
        count = len(catalog.poems_by_length.get(key, []))
        word = _pluralize_ru(count, "стихотворение", "стихотворения", "стихотворений")
        href = build_url(config, f"/length/{slug}/", absolute=False)
        length_cards.append(
            '<article class="card">'
            f'<h3 class="card-title"><a href="{_esc(href)}">{_esc(meta["title"])}</a></h3>'
            f'<div class="card-meta"><span class="badge badge--gold">{_esc(meta["badge"])}</span>'
            f'<span>{count} {word}</span></div>'
            f'<p class="muted" style="font-size:0.92rem;">{_esc(meta["intro"])}</p>'
            f'<div class="card-actions"><a class="btn btn--sm" href="{_esc(href)}">Открыть подборку</a></div>'
            "</article>"
        )

    search_action = build_url(config, "/search/", absolute=False)
    body_html = (
        '<section class="hero">'
        '  <div class="container hero-grid">'
        "    <div>"
        '      <span class="eyebrow">Русская классическая поэзия</span>'
        f'      <h1 class="hero-title">{_esc(brand)}: стихи, разборы и тренажёр заучивания</h1>'
        '      <p class="hero-subtitle">Канонические тексты русских классиков для школы и души: '
        "ищите стих по первой строчке, читайте в удобном режиме и учите наизусть.</p>"
        f'      <form class="quick-search" action="{_esc(search_action)}" method="get" data-quick-search role="search">'
        '        <div class="search-input-wrap">'
        '          <label class="sr-only" for="hero-search-input">Поиск стихов по строчке, названию или поэту</label>'
        '          <input id="hero-search-input" class="search-input" type="search" name="q" '
        '            data-quick-search-input placeholder="Первая строчка, слово, название или поэт…" autocomplete="off">'
        '          <button type="submit" class="btn btn--primary">Найти</button>'
        "        </div>"
        '        <div class="quick-search-results" data-quick-search-results hidden></div>'
        "      </form>"
        '      <div class="hero-stats">'
        f'        <span><strong class="num">{poems_count}</strong> {_pluralize_ru(poems_count, "стих", "стиха", "стихов")}</span>'
        f'        <span><strong class="num">{poets_count}</strong> {_pluralize_ru(poets_count, "поэт", "поэта", "поэтов")}</span>'
        '        <span><strong class="num">1–11</strong> классы</span>'
        f'        <span><strong class="num">{themes_count}</strong> тем</span>'
        "      </div>"
        "    </div>"
        '    <article class="poem-of-day" data-poem-of-day>'
        '      <div class="poem-of-day-head">'
        '        <span class="eyebrow">Стих дня</span>'
        '        <span class="poem-of-day-date">Классика</span>'
        "      </div>"
        f'      <h2 class="poem-of-day-title"><a href="{_esc(pod_url)}">{_esc(pod["title"])}</a></h2>'
        f'      <p class="poem-of-day-poet">{_esc(pod_poet_label)}, {_esc(pod["year"])}</p>'
        f'      <blockquote class="poem-of-day-excerpt">{_esc(pod_excerpt)}</blockquote>'
        '      <div class="poem-of-day-actions">'
        f'        <a class="btn btn--primary btn--sm" href="{_esc(pod_url)}">Читать</a>'
        f'        <a class="btn btn--gold btn--sm" href="{_esc(pod_url)}#trainer">Учить наизусть</a>'
        '        <button type="button" class="btn btn--sm" data-fav-toggle '
        f'          data-poem-id="{_esc(pod["id"])}" data-poem-title="{_esc(pod["title"])}" '
        f'          data-poem-poet="{_esc(pod_poet_label)}" data-poem-url="{_esc(pod_url)}" '
        f'          data-poem-first-line="{_esc(pod.get("first_line", ""))}" '
        f'          data-poem-lines="{_esc(pod.get("line_count", 0))}" aria-pressed="false">'
        '          <span data-fav-label>В избранное</span>'
        "        </button>"
        "      </div>"
        "    </article>"
        "  </div>"
        "</section>"
        '<section class="section">'
        '  <div class="container">'
        '    <div class="section-head">'
        "      <h2>Стихи по школьным классам</h2>"
        f'      <a class="section-link" href="{_esc(build_url(config, "/grades/"))}">Вся программа 1–11 →</a>'
        "    </div>"
        f'    <ul class="chip-list">{"".join(grade_chips)}</ul>'
        "  </div>"
        "</section>"
        '<section class="section">'
        '  <div class="container">'
        '    <div class="section-head">'
        "      <h2>Популярные поэты</h2>"
        f'      <a class="section-link" href="{_esc(build_url(config, "/poets/"))}">Все {poets_count} поэтов →</a>'
        "    </div>"
        f'    <div class="card-grid card-grid--compact">{"".join(poet_cards)}</div>'
        "  </div>"
        "</section>"
        '<section class="section">'
        '  <div class="container">'
        '    <div class="section-head">'
        "      <h2>Тематические подборки</h2>"
        f'      <a class="section-link" href="{_esc(build_url(config, "/themes/"))}">Все {themes_count} тем →</a>'
        "    </div>"
        f'    <ul class="chip-list">{"".join(theme_chips)}</ul>'
        "  </div>"
        "</section>"
        '<section class="section">'
        '  <div class="container">'
        '    <div class="section-head">'
        "      <h2>Популярные стихи для чтения и заучивания</h2>"
        f'      <a class="section-link" href="{_esc(build_url(config, "/alphabet/"))}">Весь каталог А–Я →</a>'
        "    </div>"
        f'    <div class="card-grid">{popular_cards}</div>'
        "  </div>"
        "</section>"
        '<section class="section">'
        '  <div class="container">'
        '    <div class="section-head">'
        "      <h2>Подборки по длине стихотворений</h2>"
        f'      <a class="section-link" href="{_esc(build_url(config, "/length/"))}">Все подборки по объёму →</a>'
        "    </div>"
        f'    <div class="card-grid">{"".join(length_cards)}</div>'
        "  </div>"
        "</section>"
    )

    return render_page(
        config,
        title=title,
        description=description,
        rel_path="/",
        body_html=body_html,
        active_nav="home",
        json_ld=[schema_website(config)],
        extra_scripts=["/assets/search.js"],
    )


def render_poets_index_page(config: dict[str, Any], catalog: Catalog) -> str:
    brand = str(config.get("brand_name") or "Стихотека").strip() or "Стихотека"
    title = f"Русские поэты-классики — каталог авторов | {brand}"
    description = (
        f"Каталог из {len(catalog.poets)} русских поэтов-классиков в общественном достоянии: "
        "краткие биографии, годы жизни и лучшие стихи с разборами."
    )
    crumbs = [("Главная", "/"), ("Поэты", "/poets/")]

    cards = []
    for poet in catalog.poets:
        poems = catalog.poems_by_poet.get(poet["id"], [])
        count = len(poems)
        word = _pluralize_ru(count, "стихотворение", "стихотворения", "стихотворений")
        href = build_url(config, f"/poets/{poet['id']}/", absolute=False)
        cards.append(
            '<article class="card">'
            f'<h2 class="card-title"><a href="{_esc(href)}">{_esc(poet["name"])}</a></h2>'
            '<div class="card-meta">'
            f'<span>{poet["birth_year"]}–{poet["death_year"]}</span>'
            f'<span class="badge">{_esc(poet["era"])}</span>'
            f'<span class="badge badge--gold">{count} {word}</span>'
            "</div>"
            f'<p class="muted">{_esc(poet["bio_short"])}</p>'
            f'<div class="card-actions"><a class="btn btn--primary btn--sm" href="{_esc(href)}">Читать стихи</a></div>'
            "</article>"
        )

    body_html = (
        '<div class="container">'
        f"{render_breadcrumbs(config, crumbs)}"
        '<header class="page-header">'
        '<span class="eyebrow">Авторы каталога</span>'
        "<h1>Русские поэты-классики</h1>"
        '<p class="lead">Все авторы в каталоге — классики русской словесности, чьи произведения '
        "находятся в общественном достоянии и входят в золотой фонд поэзии.</p>"
        "</header>"
        f'<section class="section"><div class="card-grid">{"".join(cards)}</div></section>'
        "</div>"
    )
    return render_page(
        config,
        title=title,
        description=description,
        rel_path="/poets/",
        body_html=body_html,
        active_nav="poets",
        json_ld=[
            schema_breadcrumbs(config, crumbs),
            schema_collection(config, "Русские поэты-классики", description, "/poets/", catalog.poems),
        ],
    )


def render_poet_page(config: dict[str, Any], catalog: Catalog, poet: dict[str, Any]) -> str:
    brand = str(config.get("brand_name") or "Стихотека").strip() or "Стихотека"
    poems = catalog.poems_by_poet.get(poet["id"], [])
    rel_path = f"/poets/{poet['id']}/"
    title = f"{poet['name']} — стихи, биография и разборы | {brand}"
    description = str(poet.get("seo_description") or poet.get("bio_short") or title)
    crumbs = [("Главная", "/"), ("Поэты", "/poets/"), (poet["short_name"], rel_path)]

    count = len(poems)
    word = _pluralize_ru(count, "стихотворение", "стихотворения", "стихотворений")

    same_era = [p for p in catalog.poets if p["id"] != poet["id"] and p.get("era") == poet.get("era")]
    other_poets = [p for p in catalog.poets if p["id"] != poet["id"] and p not in same_era]
    related_poets = (same_era + other_poets)[:6]
    related_chip_items = []
    for rp in related_poets:
        rp_href = build_url(config, f"/poets/{rp['id']}/")
        related_chip_items.append(
            f'<li><a class="chip" href="{_esc(rp_href)}">'
            f'{_esc(rp["short_name"])} <span class="chip-count">{rp["birth_year"]}–{rp["death_year"]}</span>'
            "</a></li>"
        )
    related_chips = "".join(related_chip_items)

    body_html = (
        '<div class="container">'
        f"{render_breadcrumbs(config, crumbs)}"
        '<header class="page-header">'
        f'<span class="eyebrow">{_esc(poet["era"])}</span>'
        f'<h1>{_esc(poet["name"])}</h1>'
        '<div class="meta-row">'
        f'<span class="badge">{poet["birth_year"]}–{poet["death_year"]}</span>'
        f'<span class="badge badge--gold">{count} {word} в каталоге</span>'
        "</div>"
        f'<p class="lead" style="margin-top:0.85rem;">{_esc(poet["bio_full"])}</p>'
        "</header>"
        '<section class="section">'
        f'<h2>Стихотворения {_esc(poet["genitive_name"])}</h2>'
        f"{_render_poem_grid_with_optional_ad(config, catalog, poems)}"
        "</section>"
        '<section class="section related-section">'
        "<h2>Другие русские поэты</h2>"
        f'<ul class="chip-list">{related_chips}</ul>'
        "</section>"
        "</div>"
    )

    return render_page(
        config,
        title=title,
        description=description,
        rel_path=rel_path,
        body_html=body_html,
        active_nav="poets",
        og_type="profile",
        json_ld=[
            schema_breadcrumbs(config, crumbs),
            schema_poet(config, poet, poems),
        ],
    )


def render_poem_page(config: dict[str, Any], catalog: Catalog, poem: dict[str, Any]) -> str:
    brand = str(config.get("brand_name") or "Стихотека").strip() or "Стихотека"
    poet = catalog.poets_by_id[poem["poet_id"]]
    poem_themes = [catalog.themes_by_id[tid] for tid in poem.get("themes", []) if tid in catalog.themes_by_id]
    rel_path = f"/poems/{poem['id']}/"
    poem_url = build_url(config, rel_path, absolute=False)
    poet_url = build_url(config, f"/poets/{poet['id']}/", absolute=False)

    line_count = int(poem.get("line_count", 0))
    stanza_count = int(poem.get("stanza_count", 0))
    reading_seconds = int(poem.get("reading_seconds", 15))
    lines_word = _pluralize_ru(line_count, "строка", "строки", "строк")
    stanzas_word = _pluralize_ru(stanza_count, "строфа", "строфы", "строф")
    length_cat = str(poem.get("length_category") or "short")
    length_slug = LENGTH_SLUGS.get(length_cat, "korotkie")
    length_label = LENGTH_LABELS.get(length_cat, "Короткие стихи")

    title = f"{poem['title']} — {poet['short_name']} ({poem['year']}): текст, разбор, учить наизусть | {brand}"
    description = (
        f"«{poem['title']}» ({poet['name']}, {poem['year']}): канонический текст стихотворения "
        f"({line_count} {lines_word}), краткий литературный разбор, размер, частые вопросы и тренажёр заучивания."
    )

    crumbs = [
        ("Главная", "/"),
        ("Поэты", "/poets/"),
        (poet["short_name"], f"/poets/{poet['id']}/"),
        (poem["title"], rel_path),
    ]

    stanzas = split_stanzas(str(poem.get("text", "")))
    stanzas_html_parts: list[str] = []
    for stanza in stanzas:
        lines_html = "".join(f'<span class="poem-line">{_esc(line)}</span>' for line in stanza)
        stanzas_html_parts.append(f'<div class="poem-stanza">{lines_html}</div>')
    poem_body_html = "".join(stanzas_html_parts)

    poem_payload = {
        "id": poem["id"],
        "title": poem["title"],
        "poet": poet["short_name"],
        "stanzas": stanzas,
    }

    grades = sorted(poem.get("grades") or [])
    grade_badges_html = "".join(
        f'<a class="badge" href="{_esc(build_url(config, f"/grades/{g}-klass/"))}">{g} класс</a>'
        for g in grades
    )
    grades_text_links = (
        ", ".join(
            f'<a href="{_esc(build_url(config, f"/grades/{g}-klass/"))}">{g} класс</a>'
            for g in grades
        )
        if grades
        else "Внеклассное чтение"
    )

    analysis = poem.get("analysis") or {}
    devices_html = "".join(
        f"<li>{_esc(device)}</li>" for device in (analysis.get("devices") or [])
    )
    theme_chip_items = []
    for t in poem_themes:
        t_href = build_url(config, f"/themes/{t['id']}/")
        theme_chip_items.append(
            f'<li><a class="chip" href="{_esc(t_href)}">{_esc(t["title"])}</a></li>'
        )
    theme_chips_html = "".join(theme_chip_items)

    faq_items = build_poem_faq(poem, poet, poem_themes)
    faq_html = "".join(
        f'<details class="faq-item"{" open" if idx == 0 else ""}>'
        f"<summary>{_esc(item['question'])}</summary>"
        f'<div class="faq-answer"><p>{_esc(item["answer"])}</p></div>'
        "</details>"
        for idx, item in enumerate(faq_items)
    )

    # Контекстная перелинковка: автор, тема, класс
    used_ids: set[str] = {poem["id"]}
    by_author: list[dict[str, Any]] = []
    for candidate in catalog.poems_by_poet.get(poet["id"], []):
        if candidate["id"] not in used_ids:
            by_author.append(candidate)
            used_ids.add(candidate["id"])
        if len(by_author) >= 4:
            break

    by_theme: list[dict[str, Any]] = []
    for tid in poem.get("themes", []):
        for candidate in catalog.poems_by_theme.get(tid, []):
            if candidate["id"] not in used_ids:
                by_theme.append(candidate)
                used_ids.add(candidate["id"])
            if len(by_theme) >= 4:
                break
        if len(by_theme) >= 4:
            break

    by_grade: list[dict[str, Any]] = []
    for g in grades:
        for candidate in catalog.poems_by_grade.get(g, []):
            if candidate["id"] not in used_ids:
                by_grade.append(candidate)
                used_ids.add(candidate["id"])
            if len(by_grade) >= 4:
                break
        if len(by_grade) >= 4:
            break

    related_blocks: list[str] = []
    if by_author:
        related_blocks.append(
            f'<h3>Другие стихи {_esc(poet["genitive_name"])}</h3>'
            f'<div class="card-grid card-grid--2">{"".join(render_poem_card(config, catalog, p) for p in by_author)}</div>'
        )
    if by_theme:
        related_blocks.append(
            '<h3 style="margin-top:1.5rem;">Похожие стихи по теме</h3>'
            f'<div class="card-grid card-grid--2">{"".join(render_poem_card(config, catalog, p) for p in by_theme)}</div>'
        )
    if by_grade:
        related_blocks.append(
            '<h3 style="margin-top:1.5rem;">Другие стихи для этих же классов</h3>'
            f'<div class="card-grid card-grid--2">{"".join(render_poem_card(config, catalog, p) for p in by_grade)}</div>'
        )

    ad_html = render_ad_slot(config, "poem_below_text")

    body_html = (
        '<div class="container container--reading">'
        f"{render_breadcrumbs(config, crumbs)}"
        '<div class="reading-toolbar no-print" role="region" aria-label="Настройки чтения и действия">'
        '  <div class="reading-toolbar-group">'
        '    <div class="control-group" role="group" aria-label="Цветовая тема">'
        '      <button type="button" class="theme-btn" data-theme-btn="light" aria-pressed="true">Светлая</button>'
        '      <button type="button" class="theme-btn" data-theme-btn="sepia" aria-pressed="false">Сепия</button>'
        '      <button type="button" class="theme-btn" data-theme-btn="dark" aria-pressed="false">Тёмная</button>'
        "    </div>"
        '    <div class="control-group" role="group" aria-label="Размер шрифта">'
        '      <button type="button" class="font-btn" data-font-step="dec" aria-label="Уменьшить шрифт">А−</button>'
        '      <button type="button" class="font-btn" data-font-btn="md" aria-pressed="true" aria-label="Обычный шрифт">А</button>'
        '      <button type="button" class="font-btn" data-font-step="inc" aria-label="Увеличить шрифт">А+</button>'
        "    </div>"
        "  </div>"
        '  <div class="reading-toolbar-group">'
        '    <button type="button" class="btn btn--sm" data-fav-toggle '
        f'      data-poem-id="{_esc(poem["id"])}" data-poem-title="{_esc(poem["title"])}" '
        f'      data-poem-poet="{_esc(poet["short_name"])}" data-poem-url="{_esc(poem_url)}" '
        f'      data-poem-first-line="{_esc(poem.get("first_line", ""))}" '
        f'      data-poem-lines="{line_count}" aria-pressed="false">'
        '      <span data-fav-label>В избранное</span>'
        "    </button>"
        '    <button type="button" class="btn btn--sm" data-copy-poem>Копировать</button>'
        '    <button type="button" class="btn btn--sm" data-print-poem>Печать</button>'
        "  </div>"
        "</div>"
        '<article class="poem-sheet" data-poem-root '
        f'  data-poem-id="{_esc(poem["id"])}" data-poem-title="{_esc(poem["title"])}" '
        f'  data-poem-poet="{_esc(poet["short_name"])}" data-poem-url="{_esc(poem_url)}" '
        f'  data-poem-first-line="{_esc(poem.get("first_line", ""))}" '
        f'  data-poem-lines="{line_count}">'
        '  <header class="poem-sheet-head">'
        f'    <p class="poem-poet"><a href="{_esc(poet_url)}">{_esc(poet["name"])}</a></p>'
        f'    <h1>{_esc(poem["title"])}</h1>'
        '    <div class="meta-row">'
        f'      <span class="badge">{_esc(poem["year"])}</span>'
        f'      <span class="badge">{line_count} {lines_word} · {stanza_count} {stanzas_word}</span>'
        f'      <a class="badge" href="{_esc(build_url(config, f"/length/{length_slug}/"))}">{_esc(length_label)}</a>'
        f'      <span>{_esc(_format_reading_time(reading_seconds))}</span>'
        f"      {grade_badges_html}"
        f'      <span class="badge badge--learned" data-learned-badge="{_esc(poem["id"])}" hidden>✓ Выучено</span>'
        '      <a class="badge badge--gold" href="#trainer">Учить наизусть ↓</a>'
        "    </div>"
        "  </header>"
        f'  <div class="poem-text" data-poem-text>{poem_body_html}</div>'
        '  <div class="poem-year-sign">'
        f'    <span>{_esc(poem["year"])}</span>'
        '    <span class="no-print">Канонический текст · общественное достояние</span>'
        "  </div>"
        "</article>"
        f'<script type="application/json" id="poem-data">{_safe_json(poem_payload)}</script>'
        '<div id="trainer" data-trainer-root>'
        '  <noscript><section class="trainer-panel"><h2>Тренажёр заучивания наизусть</h2>'
        '  <p class="muted">Для работы интерактивного тренажёра включите JavaScript в браузере.</p>'
        "  </section></noscript>"
        "</div>"
        f"{ad_html}"
        '<section class="analysis-card" aria-labelledby="analysis-heading">'
        f'  <h2 id="analysis-heading">Краткий разбор стихотворения «{_esc(poem["title"])}»</h2>'
        f'  <p>{_esc(analysis.get("summary", ""))}</p>'
        '  <dl class="analysis-grid">'
        f'    <div class="analysis-item"><dt>Тема</dt><dd>{_esc(analysis.get("theme", ""))}</dd></div>'
        f'    <div class="analysis-item"><dt>Главная идея</dt><dd>{_esc(analysis.get("idea", ""))}</dd></div>'
        f'    <div class="analysis-item"><dt>Стихотворный размер</dt><dd>{_esc(analysis.get("meter", ""))}</dd></div>'
        f'    <div class="analysis-item"><dt>Рифмовка</dt><dd>{_esc(analysis.get("rhyme", ""))}</dd></div>'
        f'    <div class="analysis-item"><dt>Год написания</dt><dd>{_esc(poem["year"])}</dd></div>'
        f'    <div class="analysis-item"><dt>Школьная программа</dt><dd>{grades_text_links}</dd></div>'
        "  </dl>"
        "  <h3>Художественные средства</h3>"
        f'  <ul class="devices-list">{devices_html}</ul>'
        '  <div class="memorize-tip">'
        "    <strong>Совет по заучиванию наизусть</strong>"
        f'    <span>{_esc(analysis.get("memorize_tip", ""))}</span>'
        "  </div>"
        '  <div style="margin-top:1rem;">'
        '    <span class="eyebrow">Тематические подборки</span>'
        f'    <ul class="chip-list">{theme_chips_html}</ul>'
        "  </div>"
        "</section>"
        '<section class="section faq-section" aria-labelledby="faq-heading">'
        '  <h2 id="faq-heading">Частые вопросы о стихотворении</h2>'
        f'  <div class="faq-list">{faq_html}</div>'
        "</section>"
        '<section class="section related-section" aria-labelledby="related-heading">'
        '  <h2 id="related-heading">Что почитать и выучить дальше</h2>'
        f"  {''.join(related_blocks)}"
        "</section>"
        "</div>"
    )

    return render_page(
        config,
        title=title,
        description=description,
        rel_path=rel_path,
        body_html=body_html,
        active_nav="poets",
        og_type="article",
        json_ld=[
            schema_breadcrumbs(config, crumbs),
            schema_poem(config, poem, poet, poem_themes),
            schema_faq(faq_items),
        ],
        extra_scripts=["/assets/trainer.js"],
    )


def render_themes_index_page(config: dict[str, Any], catalog: Catalog) -> str:
    brand = str(config.get("brand_name") or "Стихотека").strip() or "Стихотека"
    title = f"Тематические подборки стихов — {len(catalog.themes)} тем русской классики | {brand}"
    description = (
        f"Каталог из {len(catalog.themes)} тематических подборок русских классических стихов: "
        "о природе, временах года, любви, Родине, дружбе, маме, свободе и для детей."
    )
    crumbs = [("Главная", "/"), ("Темы", "/themes/")]

    cards = []
    for theme in catalog.themes:
        count = len(catalog.poems_by_theme.get(theme["id"], []))
        word = _pluralize_ru(count, "стихотворение", "стихотворения", "стихотворений")
        href = build_url(config, f"/themes/{theme['id']}/", absolute=False)
        cards.append(
            '<article class="card">'
            f'<h2 class="card-title"><a href="{_esc(href)}">{_esc(theme["title"])}</a></h2>'
            f'<div class="card-meta"><span class="badge badge--gold">{count} {word}</span></div>'
            f'<p class="muted">{_esc(theme["description"])}</p>'
            f'<div class="card-actions"><a class="btn btn--primary btn--sm" href="{_esc(href)}">Открыть тему</a></div>'
            "</article>"
        )

    body_html = (
        '<div class="container">'
        f"{render_breadcrumbs(config, crumbs)}"
        '<header class="page-header">'
        '<span class="eyebrow">Тематический каталог</span>'
        "<h1>Стихи по темам и поводам</h1>"
        '<p class="lead">Подборки классических стихотворений для уроков литературы, праздников, '
        "конкурсов чтецов и чтения для души.</p>"
        "</header>"
        f'<section class="section"><div class="card-grid">{"".join(cards)}</div></section>'
        "</div>"
    )
    return render_page(
        config,
        title=title,
        description=description,
        rel_path="/themes/",
        body_html=body_html,
        active_nav="themes",
        json_ld=[
            schema_breadcrumbs(config, crumbs),
            schema_collection(config, "Стихи по темам", description, "/themes/", catalog.poems),
        ],
    )


def render_theme_page(config: dict[str, Any], catalog: Catalog, theme: dict[str, Any]) -> str:
    poems = catalog.poems_by_theme.get(theme["id"], [])
    rel_path = f"/themes/{theme['id']}/"
    crumbs = [("Главная", "/"), ("Темы", "/themes/"), (theme["title"], rel_path)]
    count = len(poems)
    word = _pluralize_ru(count, "стихотворение", "стихотворения", "стихотворений")

    other_theme_items = []
    for t in catalog.themes:
        if t["id"] == theme["id"]:
            continue
        t_href = build_url(config, f"/themes/{t['id']}/")
        t_cnt = len(catalog.poems_by_theme.get(t["id"], []))
        other_theme_items.append(
            f'<li><a class="chip" href="{_esc(t_href)}">'
            f'{_esc(t["title"])} <span class="chip-count">{t_cnt}</span>'
            "</a></li>"
        )
    other_themes = "".join(other_theme_items)

    body_html = (
        '<div class="container">'
        f"{render_breadcrumbs(config, crumbs)}"
        '<header class="page-header">'
        '<span class="eyebrow">Тематическая подборка</span>'
        f'<h1>{_esc(theme["h1"])}</h1>'
        f'<div class="meta-row"><span class="badge badge--gold">{count} {word}</span></div>'
        f'<p class="lead" style="margin-top:0.85rem;">{_esc(theme["intro"])}</p>'
        "</header>"
        '<section class="section">'
        f"{_render_poem_grid_with_optional_ad(config, catalog, poems)}"
        "</section>"
        '<section class="section related-section">'
        "<h2>Другие тематические подборки</h2>"
        f'<ul class="chip-list">{other_themes}</ul>'
        "</section>"
        "</div>"
    )

    return render_page(
        config,
        title=str(theme["seo_title"]),
        description=str(theme["seo_description"]),
        rel_path=rel_path,
        body_html=body_html,
        active_nav="themes",
        json_ld=[
            schema_breadcrumbs(config, crumbs),
            schema_collection(config, theme["h1"], theme["seo_description"], rel_path, poems),
        ],
    )


def render_grades_index_page(config: dict[str, Any], catalog: Catalog) -> str:
    brand = str(config.get("brand_name") or "Стихотека").strip() or "Стихотека"
    title = f"Стихи по школьной программе с 1 по 11 класс | {brand}"
    description = (
        "Школьная программа по чтению и литературе с 1 по 11 класс: "
        "канонические стихи русских классиков с разборами, размерами и тренажёром."
    )
    crumbs = [("Главная", "/"), ("Классы", "/grades/")]

    cards = []
    for grade in sorted(catalog.grades, key=lambda g: g["grade"]):
        count = len(catalog.poems_by_grade.get(grade["grade"], []))
        word = _pluralize_ru(count, "стихотворение", "стихотворения", "стихотворений")
        href = build_url(config, f"/grades/{grade['id']}/", absolute=False)
        cards.append(
            '<article class="card">'
            f'<h2 class="card-title"><a href="{_esc(href)}">{_esc(grade["title"])}</a></h2>'
            f'<div class="card-meta"><span class="badge badge--gold">{count} {word}</span></div>'
            f'<p class="muted">{_esc(grade["intro"])}</p>'
            f'<div class="card-actions"><a class="btn btn--primary btn--sm" href="{_esc(href)}">Открыть {grade["grade"]} класс</a></div>'
            "</article>"
        )

    body_html = (
        '<div class="container">'
        f"{render_breadcrumbs(config, crumbs)}"
        '<header class="page-header">'
        '<span class="eyebrow">Школьная программа</span>'
        "<h1>Стихи для 1–11 классов</h1>"
        '<p class="lead">Выберите нужный класс — на странице каждого стихотворения доступны '
        "полный текст, литературный разбор и тренажёр заучивания наизусть.</p>"
        "</header>"
        f'<section class="section"><div class="card-grid">{"".join(cards)}</div></section>'
        "</div>"
    )
    return render_page(
        config,
        title=title,
        description=description,
        rel_path="/grades/",
        body_html=body_html,
        active_nav="grades",
        json_ld=[
            schema_breadcrumbs(config, crumbs),
            schema_collection(config, "Стихи для 1–11 классов", description, "/grades/", catalog.poems),
        ],
    )


def render_grade_page(config: dict[str, Any], catalog: Catalog, grade: dict[str, Any]) -> str:
    poems = catalog.poems_by_grade.get(grade["grade"], [])
    rel_path = f"/grades/{grade['id']}/"
    crumbs = [("Главная", "/"), ("Классы", "/grades/"), (f"{grade['grade']} класс", rel_path)]
    count = len(poems)
    word = _pluralize_ru(count, "стихотворение", "стихотворения", "стихотворений")

    grade_nav_items = []
    for g in sorted(catalog.grades, key=lambda item: item["grade"]):
        is_curr = g["grade"] == grade["grade"]
        g_href = build_url(config, f"/grades/{g['id']}/")
        curr_cls = " is-active" if is_curr else ""
        curr_aria = ' aria-current="page"' if is_curr else ""
        grade_nav_items.append(
            f'<li><a class="chip{curr_cls}" href="{_esc(g_href)}"{curr_aria}>{g["grade"]} класс</a></li>'
        )
    grade_nav = "".join(grade_nav_items)

    body_html = (
        '<div class="container">'
        f"{render_breadcrumbs(config, crumbs)}"
        '<header class="page-header">'
        '<span class="eyebrow">Школьная программа</span>'
        f'<h1>{_esc(grade["h1"])}</h1>'
        f'<div class="meta-row"><span class="badge badge--gold">{count} {word}</span></div>'
        f'<p class="lead" style="margin-top:0.85rem;">{_esc(grade["intro"])}</p>'
        f'<ul class="chip-list" style="margin-top:1rem;">{grade_nav}</ul>'
        "</header>"
        '<section class="section">'
        f"{_render_poem_grid_with_optional_ad(config, catalog, poems)}"
        "</section>"
        "</div>"
    )

    return render_page(
        config,
        title=str(grade["seo_title"]),
        description=str(grade["seo_description"]),
        rel_path=rel_path,
        body_html=body_html,
        active_nav="grades",
        json_ld=[
            schema_breadcrumbs(config, crumbs),
            schema_collection(config, grade["h1"], grade["seo_description"], rel_path, poems),
        ],
    )


def render_length_index_page(config: dict[str, Any], catalog: Catalog) -> str:
    brand = str(config.get("brand_name") or "Стихотека").strip() or "Стихотека"
    title = f"Стихи по длине — короткие, средние и длинные стихотворения | {brand}"
    description = (
        "Подборки классических стихов по числу строк: короткие до 12 строк для быстрого заучивания, "
        "средние 13–28 строк и длинные произведения от 29 строк."
    )
    crumbs = [("Главная", "/"), ("По длине", "/length/")]

    cards = []
    for key in ("short", "medium", "long"):
        meta = LENGTH_DESCRIPTIONS[key]
        slug = LENGTH_SLUGS[key]
        count = len(catalog.poems_by_length.get(key, []))
        word = _pluralize_ru(count, "стихотворение", "стихотворения", "стихотворений")
        href = build_url(config, f"/length/{slug}/", absolute=False)
        cards.append(
            '<article class="card">'
            f'<h2 class="card-title"><a href="{_esc(href)}">{_esc(meta["title"])}</a></h2>'
            f'<div class="card-meta"><span class="badge badge--gold">{_esc(meta["badge"])}</span>'
            f'<span>{count} {word}</span></div>'
            f'<p class="muted">{_esc(meta["intro"])}</p>'
            f'<div class="card-actions"><a class="btn btn--primary btn--sm" href="{_esc(href)}">Смотреть стихи</a></div>'
            "</article>"
        )

    body_html = (
        '<div class="container">'
        f"{render_breadcrumbs(config, crumbs)}"
        '<header class="page-header">'
        '<span class="eyebrow">Выбор по объёму</span>'
        "<h1>Стихи по длине</h1>"
        '<p class="lead">Объём каждого стихотворения вычисляется автоматически по числу строк — '
        "удобно подобрать короткий текст для быстрого заучивания или крупную балладу.</p>"
        "</header>"
        f'<section class="section"><div class="card-grid">{"".join(cards)}</div></section>'
        "</div>"
    )
    return render_page(
        config,
        title=title,
        description=description,
        rel_path="/length/",
        body_html=body_html,
        active_nav="length",
        json_ld=[
            schema_breadcrumbs(config, crumbs),
            schema_collection(config, "Стихи по длине", description, "/length/", catalog.poems),
        ],
    )


def render_length_bucket_page(config: dict[str, Any], catalog: Catalog, length_key: str) -> str:
    brand = str(config.get("brand_name") or "Стихотека").strip() or "Стихотека"
    meta = LENGTH_DESCRIPTIONS[length_key]
    slug = LENGTH_SLUGS[length_key]
    rel_path = f"/length/{slug}/"
    poems = catalog.poems_by_length.get(length_key, [])
    crumbs = [("Главная", "/"), ("По длине", "/length/"), (LENGTH_LABELS[length_key], rel_path)]
    title = f"{meta['seo_title']} | {brand}"
    count = len(poems)
    word = _pluralize_ru(count, "стихотворение", "стихотворения", "стихотворений")

    min_l, max_l = LENGTH_BOUNDS[length_key]
    bounds_label = f"{min_l}–{max_l} строк" if max_l is not None else f"от {min_l} строк"

    switcher_items = []
    for key in ("short", "medium", "long"):
        is_curr = key == length_key
        k_href = build_url(config, f"/length/{LENGTH_SLUGS[key]}/")
        k_cnt = len(catalog.poems_by_length.get(key, []))
        curr_cls = " is-active" if is_curr else ""
        curr_aria = ' aria-current="page"' if is_curr else ""
        switcher_items.append(
            f'<li><a class="chip{curr_cls}" href="{_esc(k_href)}"{curr_aria}>'
            f'{_esc(LENGTH_LABELS[key])} <span class="chip-count">{k_cnt}</span>'
            "</a></li>"
        )
    switcher = "".join(switcher_items)

    body_html = (
        '<div class="container">'
        f"{render_breadcrumbs(config, crumbs)}"
        '<header class="page-header">'
        f'<span class="eyebrow">Подборка по объёму · {_esc(bounds_label)}</span>'
        f'<h1>{_esc(meta["h1"])}</h1>'
        f'<div class="meta-row"><span class="badge badge--gold">{count} {word}</span></div>'
        f'<p class="lead" style="margin-top:0.85rem;">{_esc(meta["intro"])}</p>'
        f'<ul class="chip-list" style="margin-top:1rem;">{switcher}</ul>'
        "</header>"
        '<section class="section">'
        f"{_render_poem_grid_with_optional_ad(config, catalog, poems)}"
        "</section>"
        "</div>"
    )
    return render_page(
        config,
        title=title,
        description=meta["seo_description"],
        rel_path=rel_path,
        body_html=body_html,
        active_nav="length",
        json_ld=[
            schema_breadcrumbs(config, crumbs),
            schema_collection(config, meta["h1"], meta["seo_description"], rel_path, poems),
        ],
    )


def render_alphabet_page(config: dict[str, Any], catalog: Catalog) -> str:
    brand = str(config.get("brand_name") or "Стихотека").strip() or "Стихотека"
    title = f"Алфавитный указатель стихотворений А–Я | {brand}"
    description = (
        f"Полный алфавитный указатель всех {len(catalog.poems)} стихотворений «{brand}» от А до Я: "
        "быстрый переход по первой букве названия или первой строчки."
    )
    crumbs = [("Главная", "/"), ("Алфавит", "/alphabet/")]

    nav_links = "".join(
        f'<a class="alphabet-link" href="#{_esc(_letter_anchor(letter))}">{_esc(letter)}</a>'
        for letter in catalog.poems_by_letter
    )

    groups_html: list[str] = []
    for letter, items in catalog.poems_by_letter.items():
        anchor = _letter_anchor(letter)
        cards = "".join(render_poem_card(config, catalog, poem) for poem in items)
        groups_html.append(
            f'<section class="alphabet-group" id="{_esc(anchor)}" aria-label="Стихи на букву {_esc(letter)}">'
            f'  <h2 class="alphabet-letter">{_esc(letter)}</h2>'
            f'  <div class="card-grid">{cards}</div>'
            "</section>"
        )

    body_html = (
        '<div class="container">'
        f"{render_breadcrumbs(config, crumbs)}"
        '<header class="page-header">'
        '<span class="eyebrow">Указатель А–Я</span>'
        "<h1>Алфавитный указатель стихотворений</h1>"
        '<p class="lead">Быстрый переход к любому стихотворению каталога по первой букве названия '
        "или начальной строки.</p>"
        "</header>"
        '<section class="section">'
        f'  <nav class="alphabet-nav" aria-label="Навигация по буквам алфавита">{nav_links}</nav>'
        f"  {''.join(groups_html)}"
        "</section>"
        "</div>"
    )
    return render_page(
        config,
        title=title,
        description=description,
        rel_path="/alphabet/",
        body_html=body_html,
        active_nav="alphabet",
        json_ld=[
            schema_breadcrumbs(config, crumbs),
            schema_collection(config, "Алфавитный указатель стихотворений", description, "/alphabet/", catalog.poems),
        ],
    )


def render_search_page(config: dict[str, Any], catalog: Catalog) -> str:
    brand = str(config.get("brand_name") or "Стихотека").strip() or "Стихотека"
    title = f"Поиск стихов по строчке, названию, поэту и фильтрам | {brand}"
    description = (
        "Мгновенный поиск по каталогу русской классической поэзии: "
        "найдите стихотворение по первой строчке, фрагменту текста, автору, теме, классу или длине."
    )
    crumbs = [("Главная", "/"), ("Поиск", "/search/")]

    poet_options = "".join(
        f'<option value="{_esc(p["id"])}">{_esc(p["short_name"])}</option>'
        for p in sorted(catalog.poets, key=lambda x: x["short_name"])
    )
    grade_options = "".join(
        f'<option value="{g["grade"]}">{g["grade"]} класс</option>'
        for g in sorted(catalog.grades, key=lambda x: x["grade"])
    )
    theme_options = "".join(
        f'<option value="{_esc(t["id"])}">{_esc(t["title"])}</option>'
        for t in sorted(catalog.themes, key=lambda x: x["title"])
    )

    body_html = (
        '<div class="container">'
        f"{render_breadcrumbs(config, crumbs)}"
        '<header class="page-header">'
        '<span class="eyebrow">Мгновенный поиск</span>'
        "<h1>Поиск по стихотворениям</h1>"
        '<p class="lead">Ищите по первой строчке, любому слову из текста, названию или имени поэта — '
        "работает нормализация букв «ё» и «е» и комбинированные фильтры.</p>"
        "</header>"
        '<section class="section" data-search-app>'
        '  <form class="search-panel" data-search-form role="search">'
        '    <div class="search-input-wrap">'
        '      <label class="sr-only" for="stihoteka-search-input">Поиск по строчке, названию или поэту</label>'
        '      <input id="stihoteka-search-input" class="search-input" type="search" name="q" data-search-input '
        '        placeholder="Введите первую строчку, слово из стиха, название или поэта…" autocomplete="off">'
        '      <button type="submit" class="btn btn--primary">Найти</button>'
        "    </div>"
        '    <div class="search-filters">'
        '      <div class="filter-field">'
        '        <label for="filter-poet">Поэт</label>'
        '        <select id="filter-poet" class="filter-select" name="poet" data-filter-poet>'
        '          <option value="">Все поэты</option>'
        f"          {poet_options}"
        "        </select>"
        "      </div>"
        '      <div class="filter-field">'
        '        <label for="filter-grade">Класс</label>'
        '        <select id="filter-grade" class="filter-select" name="grade" data-filter-grade>'
        '          <option value="">Любой класс</option>'
        f"          {grade_options}"
        "        </select>"
        "      </div>"
        '      <div class="filter-field">'
        '        <label for="filter-theme">Тема</label>'
        '        <select id="filter-theme" class="filter-select" name="theme" data-filter-theme>'
        '          <option value="">Все темы</option>'
        f"          {theme_options}"
        "        </select>"
        "      </div>"
        '      <div class="filter-field">'
        '        <label for="filter-length">Длина</label>'
        '        <select id="filter-length" class="filter-select" name="length" data-filter-length>'
        '          <option value="">Любая длина</option>'
        '          <option value="short">Короткие (до 12 строк)</option>'
        '          <option value="medium">Средние (13–28 строк)</option>'
        '          <option value="long">Длинные (от 29 строк)</option>'
        "        </select>"
        "      </div>"
        "    </div>"
        "  </form>"
        '  <div class="search-toolbar">'
        '    <div class="search-status" data-search-status aria-live="polite">Загрузка каталога…</div>'
        '    <button type="button" class="btn btn--ghost btn--sm" data-search-reset hidden>Сбросить фильтры</button>'
        "  </div>"
        '  <div data-search-results>'
        '    <noscript><div class="empty-state"><h2>Включите JavaScript для интерактивного поиска</h2>'
        f'    <p>Вы можете открыть <a href="{_esc(build_url(config, "/alphabet/"))}">алфавитный указатель</a> '
        f'    или <a href="{_esc(build_url(config, "/poets/"))}">каталог поэтов</a>.</p></div></noscript>'
        "  </div>"
        "</section>"
        "</div>"
    )
    return render_page(
        config,
        title=title,
        description=description,
        rel_path="/search/",
        body_html=body_html,
        active_nav="search",
        json_ld=[schema_breadcrumbs(config, crumbs)],
        extra_scripts=["/assets/search.js"],
    )


def render_favorites_page(config: dict[str, Any]) -> str:
    brand = str(config.get("brand_name") or "Стихотека").strip() or "Стихотека"
    title = f"Избранные стихотворения — сохранённая подборка | {brand}"
    description = (
        f"Ваш личный список избранных стихотворений в «{brand}» "
        "для быстрого чтения, повторения наизусть и офлайн-доступа."
    )
    crumbs = [("Главная", "/"), ("Избранное", "/favorites/")]

    body_html = (
        '<div class="container">'
        f"{render_breadcrumbs(config, crumbs)}"
        '<header class="page-header">'
        '<span class="eyebrow">Личная полка</span>'
        "<h1>Избранные стихи</h1>"
        '<p class="lead">Стихотворения, которые вы отметили звёздочкой, сохраняются в вашем браузере '
        "и доступны для быстрого повторения.</p>"
        "</header>"
        '<section class="section">'
        '  <div class="search-toolbar">'
        '    <div class="search-status" data-favorites-summary aria-live="polite">Список избранного пока пуст</div>'
        '    <button type="button" class="btn btn--ghost btn--sm" data-favorites-clear hidden>Очистить избранное</button>'
        "  </div>"
        '  <div data-favorites-list>'
        '    <div class="empty-state">'
        '      <div class="empty-state-icon" aria-hidden="true">☆</div>'
        "      <h2>В избранном пока нет стихов</h2>"
        "      <p>Нажимайте кнопку «В избранное» на странице любого стихотворения — оно сохранится здесь.</p>"
        '      <div class="empty-state-actions">'
        f'        <a class="btn btn--primary" href="{_esc(build_url(config, "/poets/"))}">Выбрать поэта</a>'
        f'        <a class="btn" href="{_esc(build_url(config, "/grades/"))}">Школьная программа</a>'
        f'        <a class="btn" href="{_esc(build_url(config, "/search/"))}">Поиск по стихам</a>'
        "      </div>"
        "    </div>"
        "  </div>"
        "</section>"
        "</div>"
    )
    return render_page(
        config,
        title=title,
        description=description,
        rel_path="/favorites/",
        body_html=body_html,
        active_nav="favorites",
        json_ld=[schema_breadcrumbs(config, crumbs)],
    )


def render_404_page(config: dict[str, Any]) -> str:
    brand = str(config.get("brand_name") or "Стихотека").strip() or "Стихотека"
    title = f"Страница не найдена (404) | {brand}"
    description = (
        f"Запрошенная страница не найдена в «{brand}». "
        "Воспользуйтесь поиском по стихам или перейдите в основные разделы библиотеки."
    )
    search_action = build_url(config, "/search/", absolute=False)

    body_html = (
        '<div class="container container--narrow">'
        '<section class="section">'
        '  <div class="empty-state">'
        '    <div class="empty-state-icon" aria-hidden="true">404</div>'
        "    <h1>Страница не найдена</h1>"
        "    <p>Возможно, ссылка устарела или в адресе закралась опечатка. "
        "Найдите нужное стихотворение по строчке или выберите раздел каталога.</p>"
        f'    <form class="quick-search" action="{_esc(search_action)}" method="get" data-quick-search role="search" '
        '      style="max-width:480px;margin:0 auto 1.25rem;text-align:left;">'
        '      <div class="search-input-wrap">'
        '        <label class="sr-only" for="notfound-search-input">Поиск стихотворения</label>'
        '        <input id="notfound-search-input" class="search-input" type="search" name="q" '
        '          data-quick-search-input placeholder="Введите строчку или название стиха…" autocomplete="off">'
        '        <button type="submit" class="btn btn--primary">Найти</button>'
        "      </div>"
        '      <div class="quick-search-results" data-quick-search-results hidden></div>'
        "    </form>"
        '    <div class="empty-state-actions">'
        f'      <a class="btn btn--primary" href="{_esc(build_url(config, "/"))}">На главную</a>'
        f'      <a class="btn" href="{_esc(build_url(config, "/poets/"))}">Поэты</a>'
        f'      <a class="btn" href="{_esc(build_url(config, "/grades/"))}">Классы 1–11</a>'
        f'      <a class="btn" href="{_esc(build_url(config, "/themes/"))}">Темы</a>'
        f'      <a class="btn" href="{_esc(build_url(config, "/alphabet/"))}">Алфавит</a>'
        "    </div>"
        "  </div>"
        "</section>"
        "</div>"
    )
    return render_page(
        config,
        title=title,
        description=description,
        rel_path="/404.html",
        body_html=body_html,
        noindex=True,
        extra_scripts=["/assets/search.js"],
    )
