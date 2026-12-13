"""CLI-утилита добавления нового стихотворения в каталог «Стихотека»."""

from __future__ import annotations

import argparse
from dataclasses import replace
import json
from pathlib import Path
import sys
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.content import (
    CatalogLoadError,
    compute_poem_metrics,
    load_catalog,
    load_site_config,
    normalize_newlines,
    slugify_ru,
    validate_catalog,
)


def _configure_utf8_io() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except OSError:
                pass


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Добавление нового стихотворения в data/poems/<poet_id>.json с валидацией.",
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
        help="Путь к site.json (по умолчанию <root>/site.json).",
    )
    parser.add_argument("--poet", dest="poet_id", help="ID поэта (например, pushkin).")
    parser.add_argument("--title", help="Название стихотворения.")
    parser.add_argument("--id", dest="poem_id", help="Слаг стихотворения (если не задан — вычисляется из названия).")
    parser.add_argument("--year", help="Год написания (например, 1829 или 1829–1830).")
    parser.add_argument(
        "--grades",
        default="",
        help="Школьные классы через запятую (например, 3,5).",
    )
    parser.add_argument(
        "--themes",
        default="",
        help="ID тем через запятую (например, o-prirode,pro-zimu).",
    )
    parser.add_argument("--text", help="Текст стихотворения (переносы можно задавать как \\n).")
    parser.add_argument("--text-file", type=Path, help="Путь к UTF-8 файлу с текстом стихотворения.")
    parser.add_argument("--featured", action="store_true", help="Отметить стихотворение как избранное.")
    parser.add_argument("--analysis-theme", help="Разбор: тема стихотворения.")
    parser.add_argument("--analysis-idea", help="Разбор: главная идея.")
    parser.add_argument("--analysis-meter", help="Разбор: стихотворный размер.")
    parser.add_argument("--analysis-rhyme", help="Разбор: способ рифмовки.")
    parser.add_argument("--analysis-summary", help="Разбор: краткое содержание.")
    parser.add_argument(
        "--analysis-devices",
        help="Разбор: художественные средства через ';' или ','.",
    )
    parser.add_argument("--analysis-memorize-tip", help="Разбор: совет по заучиванию.")
    parser.add_argument(
        "--strict-coverage",
        action="store_true",
        help="Дополнительно проверять наполнение всех классов 1–11 и всех тем после добавления.",
    )
    return parser


def _parse_grades(raw: str) -> list[int]:
    if not raw.strip():
        return []
    grades: list[int] = []
    for token in raw.split(","):
        piece = token.strip()
        if not piece:
            continue
        try:
            grades.append(int(piece))
        except ValueError as exc:
            raise ValueError(f"Некорректный номер класса '{piece}' в параметре --grades.") from exc
    return grades


def _parse_list(raw: str, prefer_semicolon: bool = False) -> list[str]:
    if not raw or not raw.strip():
        return []
    delimiter = ";" if (prefer_semicolon and ";" in raw) else ","
    return [item.strip() for item in raw.split(delimiter) if item.strip()]


def _parse_year(raw: str) -> int | str:
    cleaned = raw.strip()
    if cleaned.isdigit():
        return int(cleaned)
    return cleaned


def _prompt_if_missing(value: str | None, prompt_label: str) -> str:
    if value is not None:
        return value
    if not sys.stdin.isatty():
        return ""
    return input(f"{prompt_label}: ").strip()


def _read_poem_text(args: argparse.Namespace) -> str:
    if args.text_file is not None:
        if not args.text_file.exists():
            raise ValueError(f"Файл с текстом стихотворения не найден: {args.text_file}")
        return normalize_newlines(args.text_file.read_text(encoding="utf-8")).strip("\n")
    if args.text is not None:
        return normalize_newlines(args.text.replace("\\n", "\n")).strip("\n")
    if sys.stdin.isatty():
        print("Введите текст стихотворения (для завершения введите пустую строку с точкой '.'):")
        lines: list[str] = []
        while True:
            line = input()
            if line.strip() == ".":
                break
            lines.append(line)
        return "\n".join(lines).strip("\n")
    return ""


def main(argv: list[str] | None = None) -> int:
    _configure_utf8_io()
    args = build_parser().parse_args(argv)
    root = args.root.resolve()

    try:
        config = load_site_config(root, args.config)
        catalog = load_catalog(root)
    except CatalogLoadError as exc:
        print(f"Ошибка загрузки каталога: {exc}", file=sys.stderr)
        return 1

    try:
        poet_id = _prompt_if_missing(args.poet_id, "ID поэта (например, pushkin)")
        title = _prompt_if_missing(args.title, "Название стихотворения")
        year_raw = _prompt_if_missing(args.year, "Год написания")
        grades_raw = args.grades if args.grades else _prompt_if_missing(None, "Классы через запятую")
        themes_raw = args.themes if args.themes else _prompt_if_missing(None, "ID тем через запятую")
        text = _read_poem_text(args)

        analysis_theme = _prompt_if_missing(args.analysis_theme, "Разбор — тема")
        analysis_idea = _prompt_if_missing(args.analysis_idea, "Разбор — идея")
        analysis_meter = _prompt_if_missing(args.analysis_meter, "Разбор — размер")
        analysis_rhyme = _prompt_if_missing(args.analysis_rhyme, "Разбор — рифмовка")
        analysis_summary = _prompt_if_missing(args.analysis_summary, "Разбор — краткое содержание")
        analysis_devices_raw = _prompt_if_missing(
            args.analysis_devices,
            "Разбор — художественные средства (через ';')",
        )
        analysis_tip = _prompt_if_missing(args.analysis_memorize_tip, "Разбор — совет по заучиванию")

        poem_id = (args.poem_id or slugify_ru(title)).strip()
        grades = _parse_grades(grades_raw)
        themes = _parse_list(themes_raw, prefer_semicolon=False)
        devices = _parse_list(analysis_devices_raw, prefer_semicolon=True)
        year_val: int | str = _parse_year(year_raw) if year_raw else ""
    except ValueError as exc:
        print(f"Ошибка аргументов: {exc}", file=sys.stderr)
        return 1

    new_poem_stored: dict[str, Any] = {
        "id": poem_id,
        "poet_id": poet_id,
        "title": title,
        "year": year_val,
        "text": text,
        "grades": grades,
        "themes": themes,
        "featured": bool(args.featured),
        "analysis": {
            "theme": analysis_theme,
            "idea": analysis_idea,
            "meter": analysis_meter,
            "rhyme": analysis_rhyme,
            "summary": analysis_summary,
            "devices": devices,
            "memorize_tip": analysis_tip,
        },
    }

    # Проверяем обновлённый каталог в памяти до записи на диск
    target_file = root / "data" / "poems" / f"{poet_id or 'unknown'}.json"
    rel_target = f"data/poems/{target_file.name}"

    enriched_poem = dict(new_poem_stored)
    enriched_poem.update(compute_poem_metrics(text))

    candidate_poems = [*catalog.poems, enriched_poem]
    candidate_sources = dict(catalog.poem_sources)
    candidate_sources[len(candidate_poems) - 1] = rel_target

    candidate_by_grade = {g: list(items) for g, items in catalog.poems_by_grade.items()}
    for g in grades:
        candidate_by_grade.setdefault(g, []).append(enriched_poem)
    candidate_by_theme = {t: list(items) for t, items in catalog.poems_by_theme.items()}
    for t in themes:
        candidate_by_theme.setdefault(t, []).append(enriched_poem)

    candidate_catalog = replace(
        catalog,
        poems=candidate_poems,
        poem_sources=candidate_sources,
        poems_by_grade=candidate_by_grade,
        poems_by_theme=candidate_by_theme,
    )

    errors = validate_catalog(
        candidate_catalog,
        config,
        strict_coverage=bool(args.strict_coverage),
    )
    if errors:
        print(f"Не удалось добавить стихотворение — найдено ошибок: {len(errors)}", file=sys.stderr)
        for idx, err in enumerate(errors, start=1):
            print(f"  {idx}. {err}", file=sys.stderr)
        return 1

    # Безопасная запись в data/poems/<poet_id>.json
    existing_items: list[dict[str, Any]] = []
    if target_file.exists():
        existing_items = json.loads(target_file.read_text(encoding="utf-8"))
    existing_items.append(new_poem_stored)
    target_file.parent.mkdir(parents=True, exist_ok=True)
    target_file.write_text(
        json.dumps(existing_items, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"Добавлено стихотворение '{title}' (id={poem_id}) в {rel_target}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
