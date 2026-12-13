"""CLI-утилита проверки каталога стихотворений «Стихотека»."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.content import CatalogLoadError, load_catalog, load_site_config, validate_catalog


def _configure_utf8_io() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except OSError:
                pass


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Проверка конфигурации и поэтического каталога «Стихотека».",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=PROJECT_ROOT,
        help="Корневая папка проекта (по умолчанию корень репозитория).",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Путь к файлу site.json (по умолчанию <root>/site.json).",
    )
    parser.add_argument(
        "--no-strict-coverage",
        action="store_true",
        help="Отключить проверку обязательного наполнения всех классов 1–11 и всех тем (для проверки отдельных батчей).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    _configure_utf8_io()
    args = build_parser().parse_args(argv)
    root = args.root.resolve()

    try:
        config = load_site_config(root, args.config)
        catalog = load_catalog(root)
    except CatalogLoadError as exc:
        print(f"Ошибка загрузки данных: {exc}", file=sys.stderr)
        return 1

    errors = validate_catalog(
        catalog,
        config,
        strict_coverage=not args.no_strict_coverage,
    )
    if errors:
        print(f"Найдено ошибок валидации: {len(errors)}", file=sys.stderr)
        for idx, err in enumerate(errors, start=1):
            print(f"  {idx}. {err}", file=sys.stderr)
        return 1

    print(
        f"Каталог валиден: поэтов — {len(catalog.poets)}, "
        f"тем — {len(catalog.themes)}, "
        f"классов — {len(catalog.grades)}, "
        f"стихотворений — {len(catalog.poems)}."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
