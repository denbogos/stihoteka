"""Генератор статического сайта «Стихотека» (HTML, SEO, PWA, ассеты)."""

from __future__ import annotations

import argparse
import hashlib
from html import escape as html_escape
import json
from pathlib import Path
import shutil
import sys
from typing import Any

from src.assets_gen import generate_brand_assets, generate_favicon_ico
from src.content import (
    LENGTH_SLUGS,
    CatalogLoadError,
    load_catalog,
    load_site_config,
    validate_catalog,
)
from src.seo import (
    build_search_index,
    build_url,
    render_llms_txt,
    render_robots_txt,
    render_sitemap_xml,
)
from src.templates import (
    render_404_page,
    render_alphabet_page,
    render_favorites_page,
    render_grade_page,
    render_grades_index_page,
    render_home_page,
    render_length_bucket_page,
    render_length_index_page,
    render_poem_page,
    render_poet_page,
    render_poets_index_page,
    render_search_page,
    render_theme_page,
    render_themes_index_page,
)


class BuildValidationError(ValueError):
    """Ошибка валидации каталога или конфигурации перед сборкой."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        summary = "\n".join(f"  - {err}" for err in errors)
        super().__init__(f"Сборка остановлена: найдены ошибки валидации ({len(errors)}):\n{summary}")


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def _render_manifest_json(config: dict[str, Any]) -> str:
    brand = str(config.get("brand_name") or "Стихотека")
    tagline = str(config.get("tagline") or "Библиотека русской классической поэзии")
    manifest = {
        "name": brand,
        "short_name": brand,
        "description": tagline,
        "lang": str(config.get("language") or "ru"),
        "start_url": build_url(config, "/", absolute=False),
        "scope": build_url(config, "/", absolute=False),
        "display": "standalone",
        "theme_color": str(config.get("theme_color") or "#7A1F2B"),
        "background_color": str(config.get("background_color") or "#FAF6EE"),
        "icons": [
            {
                "src": build_url(config, "/assets/icon-192.png", absolute=False),
                "sizes": "192x192",
                "type": "image/png",
                "purpose": "any maskable",
            },
            {
                "src": build_url(config, "/assets/icon-512.png", absolute=False),
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "any maskable",
            },
            {
                "src": build_url(config, "/assets/icon.svg", absolute=False),
                "sizes": "any",
                "type": "image/svg+xml",
            },
        ],
    }
    return json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"


def _render_service_worker(config: dict[str, Any], build_hash: str) -> str:
    shell_urls = [
        build_url(config, "/", absolute=False),
        build_url(config, "/search/", absolute=False),
        build_url(config, "/favorites/", absolute=False),
        build_url(config, "/assets/styles.css", absolute=False),
        build_url(config, "/assets/app.js", absolute=False),
        build_url(config, "/assets/trainer.js", absolute=False),
        build_url(config, "/assets/search.js", absolute=False),
        build_url(config, "/assets/icon.svg", absolute=False),
        build_url(config, "/assets/icon-192.png", absolute=False),
        build_url(config, "/manifest.webmanifest", absolute=False),
        build_url(config, "/search-index.json", absolute=False),
    ]
    brand = str(config.get("brand_name") or "Стихотека").strip() or "Стихотека"
    safe_comment_brand = brand.replace("*/", "* /")
    safe_brand = html_escape(brand, quote=True)
    home_url = build_url(config, "/", absolute=False)
    favorites_url = build_url(config, "/favorites/", absolute=False)
    safe_home_url = html_escape(home_url, quote=True)
    safe_favorites_url = html_escape(favorites_url, quote=True)
    shell_json = json.dumps(shell_urls, ensure_ascii=False, indent=2)
    offline_html = (
        '<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>Нет сети — {safe_brand}</title>"
        "<style>body{font-family:system-ui,sans-serif;background:#FAF6EE;color:#1F1A17;"
        "padding:2rem;max-width:540px;margin:0 auto;line-height:1.6}"
        "a{color:#7A1F2B;font-weight:600}.links{display:flex;flex-wrap:wrap;gap:1rem}</style></head><body>"
        "<h1>Нет подключения к интернету</h1>"
        "<p>Эта страница ещё не сохранена в локальном кэше. Вы можете открыть главную или ранее просмотренные стихи и раздел «Избранное».</p>"
        f'<p class="links"><a href="{safe_home_url}">Перейти на главную</a>'
        f'<a href="{safe_favorites_url}">Открыть «Избранное»</a></p></body></html>'
    )

    return f"""/* Service Worker «{safe_comment_brand}» — shell precache + stale-while-revalidate */
const SHELL_CACHE = "stihoteka-shell-{build_hash}";
const PAGES_CACHE = "stihoteka-pages-{build_hash}";
const FAVORITES_CACHE = "stihoteka-favorites-v1";
const SHELL_URLS = {shell_json};
const HOME_URL = {json.dumps(home_url, ensure_ascii=False)};
const FAVORITES_URL = {json.dumps(favorites_url, ensure_ascii=False)};

const OFFLINE_HTML = {json.dumps(offline_html, ensure_ascii=False)};

self.addEventListener("install", (event) => {{
  event.waitUntil(
    caches.open(SHELL_CACHE).then((cache) => cache.addAll(SHELL_URLS)).catch(() => undefined)
  );
  self.skipWaiting();
}});

self.addEventListener("activate", (event) => {{
  const keep = new Set([SHELL_CACHE, PAGES_CACHE, FAVORITES_CACHE]);
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => !keep.has(k)).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
}});

self.addEventListener("fetch", (event) => {{
  const req = event.request;
  if (req.method !== "GET") {{
    return;
  }}
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) {{
    return;
  }}

  if (req.mode === "navigate") {{
    const cacheKey = url.search ? url.origin + url.pathname : req;
    event.respondWith(
      caches.match(req, {{ ignoreSearch: true }}).then((cached) => {{
        const networkFetch = fetch(req)
          .then((res) => {{
            if (res && res.ok) {{
              const copy = res.clone();
              caches.open(PAGES_CACHE).then((cache) => cache.put(cacheKey, copy)).catch(() => undefined);
            }}
            return res;
          }})
          .catch(() => null);

        if (cached) {{
          event.waitUntil(networkFetch);
          return cached;
        }}
        return networkFetch.then((res) => {{
          if (res) {{
            return res;
          }}
          return new Response(OFFLINE_HTML, {{
            status: 503,
            headers: {{ "Content-Type": "text/html; charset=utf-8" }},
          }});
        }});
      }})
    );
    return;
  }}

  event.respondWith(
    caches.match(req).then((cached) => {{
      const networkFetch = fetch(req)
        .then((res) => {{
          if (res && res.ok) {{
            const copy = res.clone();
            return caches
              .open(SHELL_CACHE)
              .then((cache) => cache.put(req, copy))
              .catch(() => undefined)
              .then(() => res);
          }}
          return res;
        }})
        .catch(() => cached);
      if (cached) {{
        event.waitUntil(networkFetch);
        return cached;
      }}
      return networkFetch;
    }})
  );
}});
"""


def _compute_build_hash(static_dir: Path, search_index_json: str, config: dict[str, Any]) -> str:
    hasher = hashlib.sha256()
    hasher.update(search_index_json.encode("utf-8"))
    hasher.update(json.dumps(config, ensure_ascii=False, sort_keys=True).encode("utf-8"))
    if static_dir.is_dir():
        for file_path in sorted(static_dir.rglob("*")):
            if file_path.is_file():
                hasher.update(file_path.relative_to(static_dir).as_posix().encode("utf-8"))
                hasher.update(file_path.read_bytes())
    return hasher.hexdigest()[:10]


def build_site(
    root: Path,
    out_dir: Path | None = None,
    config_path: Path | None = None,
) -> dict[str, Any]:
    root_path = Path(root).resolve()
    target_out = Path(out_dir).resolve() if out_dir is not None else root_path / "dist"

    config = load_site_config(root_path, config_path=config_path)
    catalog = load_catalog(root_path)
    errors = validate_catalog(catalog, config, strict_coverage=True)
    if errors:
        raise BuildValidationError(errors)

    if target_out.exists():
        shutil.rmtree(target_out)
    target_out.mkdir(parents=True, exist_ok=True)

    # 1. Ассеты бренда и копирование статики
    assets_dir = target_out / "assets"
    generate_brand_assets(assets_dir, config)
    generate_favicon_ico(target_out / "favicon.ico", config)
    static_dir = root_path / "static"
    if static_dir.is_dir():
        for src_file in sorted(static_dir.rglob("*")):
            if src_file.is_file():
                rel = src_file.relative_to(static_dir)
                dst = assets_dir / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_file, dst)

    # 2. Сборка всех HTML-страниц и сбор карты сайта
    sitemap_entries: list[dict[str, Any]] = []
    pages_count = 0

    def emit_page(
        rel_url: str,
        html_content: str,
        *,
        include_in_sitemap: bool = True,
        changefreq: str = "monthly",
        priority: str = "0.7",
    ) -> None:
        nonlocal pages_count
        if rel_url == "/":
            out_file = target_out / "index.html"
        elif rel_url.endswith(".html"):
            out_file = target_out / rel_url.lstrip("/")
        else:
            out_file = target_out / rel_url.strip("/") / "index.html"
        _write_text(out_file, html_content)
        pages_count += 1
        if include_in_sitemap:
            sitemap_entries.append(
                {
                    "loc": rel_url,
                    "changefreq": changefreq,
                    "priority": priority,
                }
            )

    # Главная
    emit_page("/", render_home_page(config, catalog), changefreq="weekly", priority="1.0")

    # Поэты
    emit_page("/poets/", render_poets_index_page(config, catalog), changefreq="weekly", priority="0.9")
    for poet in catalog.poets:
        emit_page(
            f"/poets/{poet['id']}/",
            render_poet_page(config, catalog, poet),
            changefreq="monthly",
            priority="0.8",
        )

    # Стихотворения
    for poem in catalog.poems:
        emit_page(
            f"/poems/{poem['id']}/",
            render_poem_page(config, catalog, poem),
            changefreq="monthly",
            priority="0.9",
        )

    # Темы
    emit_page("/themes/", render_themes_index_page(config, catalog), changefreq="weekly", priority="0.8")
    for theme in catalog.themes:
        emit_page(
            f"/themes/{theme['id']}/",
            render_theme_page(config, catalog, theme),
            changefreq="monthly",
            priority="0.8",
        )

    # Классы
    emit_page("/grades/", render_grades_index_page(config, catalog), changefreq="weekly", priority="0.8")
    for grade in sorted(catalog.grades, key=lambda g: g["grade"]):
        emit_page(
            f"/grades/{grade['id']}/",
            render_grade_page(config, catalog, grade),
            changefreq="monthly",
            priority="0.8",
        )

    # Длина
    emit_page("/length/", render_length_index_page(config, catalog), changefreq="weekly", priority="0.7")
    for length_key in ("short", "medium", "long"):
        slug = LENGTH_SLUGS[length_key]
        emit_page(
            f"/length/{slug}/",
            render_length_bucket_page(config, catalog, length_key),
            changefreq="monthly",
            priority="0.7",
        )

    # Служебные и навигационные разделы
    emit_page("/alphabet/", render_alphabet_page(config, catalog), changefreq="weekly", priority="0.7")
    emit_page("/search/", render_search_page(config, catalog), changefreq="weekly", priority="0.6")
    emit_page("/favorites/", render_favorites_page(config), changefreq="monthly", priority="0.5")
    emit_page("/404.html", render_404_page(config), include_in_sitemap=False)

    # 3. Корневые SEO и PWA артефакты
    search_index = build_search_index(config, catalog)
    search_index_json = json.dumps(search_index, ensure_ascii=False, separators=(",", ":")) + "\n"
    _write_text(target_out / "search-index.json", search_index_json)

    _write_text(target_out / "sitemap.xml", render_sitemap_xml(config, sitemap_entries))
    _write_text(target_out / "robots.txt", render_robots_txt(config))
    _write_text(target_out / "llms.txt", render_llms_txt(config, catalog))
    _write_text(target_out / "manifest.webmanifest", _render_manifest_json(config))

    build_hash = _compute_build_hash(static_dir, search_index_json, config)
    _write_text(target_out / "sw.js", _render_service_worker(config, build_hash))

    cname = str(config.get("cname") or "").strip()
    if cname:
        _write_text(target_out / "CNAME", f"{cname}\n")

    return {
        "pages_count": pages_count,
        "poems_count": len(catalog.poems),
        "poets_count": len(catalog.poets),
        "sitemap_urls": len(sitemap_entries),
        "out_dir": str(target_out),
    }


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Сборка статического сайта «Стихотека» в папку dist/."
    )
    parser.add_argument(
        "--out",
        default="dist",
        help="Выходная папка для собранного сайта (по умолчанию: dist).",
    )
    parser.add_argument(
        "--config",
        default=None,
        help="Путь к альтернативному файлу конфигурации site.json.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    root = Path(__file__).resolve().parent
    out_path = Path(args.out)
    if not out_path.is_absolute():
        out_path = root / out_path
    config_path = Path(args.config) if args.config else None
    if config_path is not None and not config_path.is_absolute():
        config_path = (Path.cwd() / config_path).resolve()

    try:
        summary = build_site(root, out_dir=out_path, config_path=config_path)
    except (CatalogLoadError, BuildValidationError) as exc:
        print(f"Ошибка сборки: {exc}", file=sys.stderr)
        return 1

    print(
        f"Сборка «Стихотеки» завершена успешно: "
        f"страниц — {summary['pages_count']}, стихов — {summary['poems_count']}, "
        f"поэтов — {summary['poets_count']}, URL в sitemap — {summary['sitemap_urls']}. "
        f"Папка: {summary['out_dir']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
