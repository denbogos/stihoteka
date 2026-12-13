"""Слой загрузки, метрик и валидации поэтического каталога «Стихотека»."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
import re
from typing import Any

PUBLIC_DOMAIN_MAX_DEATH_YEAR = 1954

LENGTH_BOUNDS: dict[str, tuple[int, int | None]] = {
    "short": (1, 12),
    "medium": (13, 28),
    "long": (29, None),
}

LENGTH_SLUGS: dict[str, str] = {
    "short": "korotkie",
    "medium": "srednie",
    "long": "dlinnye",
}

LENGTH_LABELS: dict[str, str] = {
    "short": "Короткие стихи",
    "medium": "Средние стихи",
    "long": "Длинные стихи",
}

_TRANSLIT_MAP: dict[str, str] = {
    "а": "a",
    "б": "b",
    "в": "v",
    "г": "g",
    "д": "d",
    "е": "e",
    "ё": "e",
    "ж": "zh",
    "з": "z",
    "и": "i",
    "й": "y",
    "к": "k",
    "л": "l",
    "м": "m",
    "н": "n",
    "о": "o",
    "п": "p",
    "р": "r",
    "с": "s",
    "т": "t",
    "у": "u",
    "ф": "f",
    "х": "kh",
    "ц": "ts",
    "ч": "ch",
    "ш": "sh",
    "щ": "shch",
    "ъ": "",
    "ы": "y",
    "ь": "",
    "э": "e",
    "ю": "yu",
    "я": "ya",
}

_RUSSIAN_ALPHABET_ORDER = "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
_RUSSIAN_ORDER_MAP = {ch: idx for idx, ch in enumerate(_RUSSIAN_ALPHABET_ORDER)}
_WORD_RE = re.compile(r"[A-Za-zА-Яа-яЁё0-9]+(?:-[A-Za-zА-Яа-яЁё0-9]+)*")
_SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_PLACEHOLDER_RE = re.compile(
    r"(?:^|[^A-Za-zА-Яа-яЁё0-9])(?:TODO|TBD|FIXME|XXX|PLACEHOLDER|LOREM\s+IPSUM)(?:$|[^A-Za-zА-Яа-яЁё0-9])",
    re.IGNORECASE,
)
_YEAR_IN_STR_RE = re.compile(r"(?<!\d)(\d{4})(?!\d)")

_POET_REQUIRED_STR_FIELDS = (
    "id",
    "name",
    "short_name",
    "genitive_name",
    "era",
    "bio_short",
    "bio_full",
    "seo_description",
)
_THEME_REQUIRED_STR_FIELDS = (
    "id",
    "title",
    "h1",
    "description",
    "seo_title",
    "seo_description",
    "intro",
)
_GRADE_REQUIRED_STR_FIELDS = (
    "id",
    "title",
    "h1",
    "seo_title",
    "seo_description",
    "intro",
)
_ANALYSIS_REQUIRED_STR_FIELDS = (
    "theme",
    "idea",
    "meter",
    "rhyme",
    "summary",
    "memorize_tip",
)


class CatalogLoadError(ValueError):
    """Ошибка чтения или разбора JSON-файлов конфигурации или каталога."""


@dataclass
class Catalog:
    poets: list[dict[str, Any]]
    themes: list[dict[str, Any]]
    grades: list[dict[str, Any]]
    poems: list[dict[str, Any]]
    poets_by_id: dict[str, dict[str, Any]] = field(default_factory=dict)
    themes_by_id: dict[str, dict[str, Any]] = field(default_factory=dict)
    grades_by_num: dict[int, dict[str, Any]] = field(default_factory=dict)
    poems_by_id: dict[str, dict[str, Any]] = field(default_factory=dict)
    poems_by_poet: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    poems_by_theme: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    poems_by_grade: dict[int, list[dict[str, Any]]] = field(default_factory=dict)
    poems_by_length: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    poems_by_letter: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    poem_sources: dict[int, str] = field(default_factory=dict)


def _read_json_file(path: Path, expected_type: type) -> Any:
    if not path.exists():
        raise CatalogLoadError(f"Файл не найден: {path}")
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise CatalogLoadError(f"Не удалось прочитать файл {path}: {exc}") from exc
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise CatalogLoadError(
            f"Ошибка синтаксиса JSON в файле {path} (строка {exc.lineno}, столбец {exc.colno}): {exc.msg}"
        ) from exc
    if not isinstance(data, expected_type):
        expected_name = "объект" if expected_type is dict else "список"
        raise CatalogLoadError(
            f"Неверная структура файла {path}: ожидался JSON-{expected_name}."
        )
    return data


def _extract_first_letter(text: str) -> str:
    for ch in text:
        if ch.isalpha():
            return ch.upper()
    return ""


def _alphabet_sort_key(letter: str) -> tuple[int, int, str]:
    if letter in _RUSSIAN_ORDER_MAP:
        return (0, _RUSSIAN_ORDER_MAP[letter], letter)
    return (1, ord(letter[0]) if letter else 0, letter)


def normalize_newlines(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def split_stanzas(text: str) -> list[list[str]]:
    normalized = normalize_newlines(text).strip()
    if not normalized:
        return []
    blocks = re.split(r"\n[ \t]*\n+", normalized)
    stanzas: list[list[str]] = []
    for block in blocks:
        lines = [line.strip() for line in block.split("\n") if line.strip()]
        if lines:
            stanzas.append(lines)
    return stanzas


def load_site_config(root: Path, config_path: Path | None = None) -> dict[str, Any]:
    root_path = Path(root)
    target = Path(config_path) if config_path is not None else root_path / "site.json"
    data = _read_json_file(target, dict)

    config = dict(data)
    analytics = config.get("analytics")
    if analytics is None:
        config["analytics"] = {
            "yandex_metrika_id": "",
            "yandex_webmaster_verification": "",
            "google_site_verification": "",
        }
    elif isinstance(analytics, dict):
        config["analytics"] = {
            "yandex_metrika_id": "",
            "yandex_webmaster_verification": "",
            "google_site_verification": "",
            **analytics,
        }

    monetization = config.get("monetization")
    if monetization is None:
        config["monetization"] = {
            "ad_slots_enabled": False,
            "ad_provider": "rsya",
            "slots": {
                "poem_below_text": "",
                "hub_mid_feed": "",
            },
        }
    elif isinstance(monetization, dict):
        slots = monetization.get("slots")
        merged_slots = {
            "poem_below_text": "",
            "hub_mid_feed": "",
            **(slots if isinstance(slots, dict) else {}),
        }
        config["monetization"] = {
            "ad_slots_enabled": False,
            "ad_provider": "rsya",
            **monetization,
            "slots": merged_slots,
        }

    return config


def slugify_ru(text: str) -> str:
    lowered = text.lower().strip()
    pieces: list[str] = []
    for ch in lowered:
        if ch in _TRANSLIT_MAP:
            pieces.append(_TRANSLIT_MAP[ch])
        elif ("a" <= ch <= "z") or ("0" <= ch <= "9"):
            pieces.append(ch)
        else:
            pieces.append("-")
    slug = re.sub(r"-+", "-", "".join(pieces)).strip("-")
    return slug


def compute_poem_metrics(text: str) -> dict[str, Any]:
    normalized = normalize_newlines(text)
    stanzas = split_stanzas(normalized)
    lines = [line for stanza in stanzas for line in stanza]
    line_count = len(lines)
    stanza_count = len(stanzas)
    word_count = len(_WORD_RE.findall(normalized))

    if line_count <= LENGTH_BOUNDS["short"][1]:  # type: ignore[operator]
        length_category = "short"
    elif line_count <= LENGTH_BOUNDS["medium"][1]:  # type: ignore[operator]
        length_category = "medium"
    else:
        length_category = "long"

    reading_seconds = max(10, round(word_count / 2.2)) if word_count > 0 else 0
    first_line = lines[0] if lines else ""
    first_letter = _extract_first_letter(first_line)

    return {
        "line_count": line_count,
        "stanza_count": stanza_count,
        "word_count": word_count,
        "length_category": length_category,
        "reading_seconds": reading_seconds,
        "first_line": first_line,
        "first_letter": first_letter,
    }


def load_catalog(root: Path) -> Catalog:
    root_path = Path(root)
    data_dir = root_path / "data"
    poets = _read_json_file(data_dir / "poets.json", list)
    themes = _read_json_file(data_dir / "themes.json", list)
    grades = _read_json_file(data_dir / "grades.json", list)

    poems_dir = data_dir / "poems"
    if not poems_dir.exists() or not poems_dir.is_dir():
        raise CatalogLoadError(f"Папка со стихотворениями не найдена: {poems_dir}")

    poems: list[dict[str, Any]] = []
    poem_sources: dict[int, str] = {}
    for poem_file in sorted(poems_dir.glob("*.json")):
        items = _read_json_file(poem_file, list)
        rel_source = f"data/poems/{poem_file.name}"
        for raw_item in items:
            if isinstance(raw_item, dict):
                poem = dict(raw_item)
                raw_text = poem.get("text")
                if isinstance(raw_text, str):
                    poem["text"] = normalize_newlines(raw_text).strip("\n")
                    metrics = compute_poem_metrics(poem["text"])
                else:
                    metrics = compute_poem_metrics("")
                poem.update(metrics)
            else:
                poem = raw_item  # type: ignore[assignment]
            poem_sources[len(poems)] = rel_source
            poems.append(poem)

    poets_by_id: dict[str, dict[str, Any]] = {}
    for poet in poets:
        if isinstance(poet, dict) and isinstance(poet.get("id"), str) and poet["id"]:
            poets_by_id[poet["id"]] = poet

    themes_by_id: dict[str, dict[str, Any]] = {}
    for theme in themes:
        if isinstance(theme, dict) and isinstance(theme.get("id"), str) and theme["id"]:
            themes_by_id[theme["id"]] = theme

    grades_by_num: dict[int, dict[str, Any]] = {}
    for grade in grades:
        if (
            isinstance(grade, dict)
            and isinstance(grade.get("grade"), int)
            and not isinstance(grade.get("grade"), bool)
        ):
            grades_by_num[grade["grade"]] = grade

    poems_by_id: dict[str, dict[str, Any]] = {}
    poems_by_poet: dict[str, list[dict[str, Any]]] = {pid: [] for pid in poets_by_id}
    poems_by_theme: dict[str, list[dict[str, Any]]] = {tid: [] for tid in themes_by_id}
    poems_by_grade: dict[int, list[dict[str, Any]]] = {g: [] for g in sorted(grades_by_num)}
    poems_by_length: dict[str, list[dict[str, Any]]] = {
        "short": [],
        "medium": [],
        "long": [],
    }
    raw_by_letter: dict[str, list[dict[str, Any]]] = {}

    for poem in poems:
        if not isinstance(poem, dict):
            continue
        pid = poem.get("id")
        if isinstance(pid, str) and pid and pid not in poems_by_id:
            poems_by_id[pid] = poem

        poet_id = poem.get("poet_id")
        if isinstance(poet_id, str) and poet_id:
            poems_by_poet.setdefault(poet_id, []).append(poem)

        poem_themes = poem.get("themes")
        if isinstance(poem_themes, list):
            for theme_id in poem_themes:
                if isinstance(theme_id, str) and theme_id:
                    poems_by_theme.setdefault(theme_id, []).append(poem)

        poem_grades = poem.get("grades")
        if isinstance(poem_grades, list):
            for grade_num in poem_grades:
                if isinstance(grade_num, int) and not isinstance(grade_num, bool):
                    poems_by_grade.setdefault(grade_num, []).append(poem)

        length_cat = poem.get("length_category")
        if length_cat in poems_by_length:
            poems_by_length[length_cat].append(poem)

        title_str = poem.get("title") if isinstance(poem.get("title"), str) else ""
        letter = _extract_first_letter(title_str) or poem.get("first_letter", "")
        if letter:
            raw_by_letter.setdefault(letter, []).append(poem)

    poems_by_letter = {
        letter: sorted(
            items,
            key=lambda item: (str(item.get("title", "")).lower(), str(item.get("id", ""))),
        )
        for letter, items in sorted(raw_by_letter.items(), key=lambda pair: _alphabet_sort_key(pair[0]))
    }

    return Catalog(
        poets=poets,
        themes=themes,
        grades=grades,
        poems=poems,
        poets_by_id=poets_by_id,
        themes_by_id=themes_by_id,
        grades_by_num=grades_by_num,
        poems_by_id=poems_by_id,
        poems_by_poet=poems_by_poet,
        poems_by_theme=poems_by_theme,
        poems_by_grade=poems_by_grade,
        poems_by_length=poems_by_length,
        poems_by_letter=poems_by_letter,
        poem_sources=poem_sources,
    )


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _has_letters(text: str) -> bool:
    return any(ch.isalpha() for ch in text)


def _contains_placeholder(text: str) -> bool:
    stripped = text.strip()
    if not stripped:
        return True
    if not _has_letters(stripped):
        return True
    if _PLACEHOLDER_RE.search(stripped):
        return True
    return False


def _normalize_title_key(title: str) -> str:
    collapsed = re.sub(r"\s+", " ", title.strip().lower())
    return collapsed.replace("ё", "е")


def validate_catalog(
    catalog: Catalog,
    config: dict[str, Any],
    strict_coverage: bool = True,
) -> list[str]:
    errors: list[str] = []

    # 1. Проверка конфигурации site.json
    if not isinstance(config, dict):
        errors.append("site.json: конфигурация должна быть JSON-объектом.")
    else:
        brand = config.get("brand_name")
        if not isinstance(brand, str) or not brand.strip():
            errors.append("site.json: поле brand_name должно быть непустой строкой.")
        site_url = config.get("site_url")
        if not isinstance(site_url, str) or not site_url.startswith(("http://", "https://")):
            errors.append("site.json: поле site_url должно начинаться с http:// или https://.")
        language = config.get("language")
        if not isinstance(language, str) or not language.strip():
            errors.append("site.json: поле language должно быть непустой строкой.")
        analytics = config.get("analytics")
        if analytics is not None and not isinstance(analytics, dict):
            errors.append("site.json: поле analytics должно быть объектом.")
        monetization = config.get("monetization")
        if monetization is not None:
            if not isinstance(monetization, dict):
                errors.append("site.json: поле monetization должно быть объектом.")
            elif "ad_slots_enabled" in monetization and not isinstance(
                monetization["ad_slots_enabled"], bool
            ):
                errors.append("site.json: поле monetization.ad_slots_enabled должно быть булевым.")

    # 2. Проверка поэтов (data/poets.json)
    seen_poet_ids: set[str] = set()
    if not catalog.poets:
        errors.append("data/poets.json: список поэтов не может быть пустым.")
    for idx, poet in enumerate(catalog.poets):
        if not isinstance(poet, dict):
            errors.append(f"data/poets.json[#{idx}]: запись поэта должна быть JSON-объектом.")
            continue
        poet_id = poet.get("id")
        label = f"data/poets.json (id={poet_id!r})"
        for field_name in _POET_REQUIRED_STR_FIELDS:
            val = poet.get(field_name)
            if not isinstance(val, str) or _contains_placeholder(val):
                errors.append(f"{label}: поле {field_name} пустое или содержит заглушку.")
        if isinstance(poet_id, str) and poet_id:
            if not _SLUG_RE.match(poet_id):
                errors.append(f"{label}: ID поэта должен быть в формате kebab-case (латиница/цифры).")
            if poet_id in seen_poet_ids:
                errors.append(f"{label}: Дубликат ID поэта '{poet_id}'.")
            seen_poet_ids.add(poet_id)

        birth_year = poet.get("birth_year")
        death_year = poet.get("death_year")
        if not _is_int(birth_year):
            errors.append(f"{label}: поле birth_year должно быть целым числом.")
        if not _is_int(death_year):
            errors.append(f"{label}: поле death_year должно быть целым числом.")
        if _is_int(birth_year) and _is_int(death_year):
            if birth_year >= death_year:
                errors.append(
                    f"{label}: birth_year ({birth_year}) должен быть меньше death_year ({death_year})."
                )
        if _is_int(death_year) and death_year > PUBLIC_DOMAIN_MAX_DEATH_YEAR:
            errors.append(
                f"{label}: поэт '{poet.get('name', poet_id)}' умер в {death_year} году — "
                f"нарушение правила общественного достояния (death_year должен быть <= {PUBLIC_DOMAIN_MAX_DEATH_YEAR})."
            )

    # 3. Проверка тем (data/themes.json)
    seen_theme_ids: set[str] = set()
    if not catalog.themes:
        errors.append("data/themes.json: список тем не может быть пустым.")
    for idx, theme in enumerate(catalog.themes):
        if not isinstance(theme, dict):
            errors.append(f"data/themes.json[#{idx}]: запись темы должна быть JSON-объектом.")
            continue
        theme_id = theme.get("id")
        label = f"data/themes.json (id={theme_id!r})"
        for field_name in _THEME_REQUIRED_STR_FIELDS:
            val = theme.get(field_name)
            if not isinstance(val, str) or _contains_placeholder(val):
                errors.append(f"{label}: поле {field_name} пустое или содержит заглушку.")
        if isinstance(theme_id, str) and theme_id:
            if not _SLUG_RE.match(theme_id):
                errors.append(f"{label}: ID темы должен быть в формате kebab-case.")
            if theme_id in seen_theme_ids:
                errors.append(f"{label}: Дубликат ID темы '{theme_id}'.")
            seen_theme_ids.add(theme_id)

    # 4. Проверка классов (data/grades.json)
    seen_grade_ids: set[str] = set()
    seen_grade_nums: set[int] = set()
    for idx, grade in enumerate(catalog.grades):
        if not isinstance(grade, dict):
            errors.append(f"data/grades.json[#{idx}]: запись класса должна быть JSON-объектом.")
            continue
        grade_num = grade.get("grade")
        grade_id = grade.get("id")
        label = f"data/grades.json (grade={grade_num!r})"
        for field_name in _GRADE_REQUIRED_STR_FIELDS:
            val = grade.get(field_name)
            if not isinstance(val, str) or _contains_placeholder(val):
                errors.append(f"{label}: поле {field_name} пустое или содержит заглушку.")
        if not _is_int(grade_num) or not (1 <= grade_num <= 11):
            errors.append(f"{label}: поле grade должно быть целым числом от 1 до 11.")
        else:
            if grade_num in seen_grade_nums:
                errors.append(f"{label}: Дубликат номера класса {grade_num}.")
            seen_grade_nums.add(grade_num)
            expected_id = f"{grade_num}-klass"
            if grade_id != expected_id:
                errors.append(
                    f"{label}: ID класса должен быть '{expected_id}', получено {grade_id!r}."
                )
        if isinstance(grade_id, str) and grade_id:
            if grade_id in seen_grade_ids:
                errors.append(f"{label}: Дубликат ID класса '{grade_id}'.")
            seen_grade_ids.add(grade_id)

    if strict_coverage:
        missing_grade_defs = [g for g in range(1, 12) if g not in seen_grade_nums]
        if missing_grade_defs:
            errors.append(
                f"data/grades.json: отсутствуют описания школьных классов: {missing_grade_defs}."
            )

    # 5. Проверка стихотворений (data/poems/*.json)
    seen_poem_ids: set[str] = set()
    seen_poet_titles: set[tuple[str, str]] = set()
    if not catalog.poems:
        errors.append("data/poems/: в каталоге нет ни одного стихотворения.")

    for idx, poem in enumerate(catalog.poems):
        source = catalog.poem_sources.get(idx, "data/poems/*.json")
        if not isinstance(poem, dict):
            errors.append(f"{source}[#{idx}]: запись стихотворения должна быть JSON-объектом.")
            continue

        poem_id = poem.get("id")
        label = f"{source} (id={poem_id!r})"

        if not isinstance(poem_id, str) or not poem_id.strip():
            errors.append(f"{label}: поле id должно быть непустой строкой.")
        else:
            if not _SLUG_RE.match(poem_id):
                errors.append(f"{label}: ID стихотворения должен быть в формате kebab-case.")
            if poem_id in seen_poem_ids:
                errors.append(f"{label}: Дубликат ID стихотворения '{poem_id}'.")
            seen_poem_ids.add(poem_id)

        poet_id = poem.get("poet_id")
        if not isinstance(poet_id, str) or not poet_id.strip():
            errors.append(f"{label}: поле poet_id обязательно.")
        elif poet_id not in seen_poet_ids:
            errors.append(f"{label}: указан несуществующий поэт poet_id='{poet_id}'.")

        title = poem.get("title")
        if not isinstance(title, str) or _contains_placeholder(title):
            errors.append(f"{label}: поле title пустое или содержит заглушку.")
        elif isinstance(poet_id, str) and poet_id:
            title_key = (poet_id, _normalize_title_key(title))
            if title_key in seen_poet_titles:
                errors.append(
                    f"{label}: Дубликат названия '{title}' у поэта '{poet_id}'."
                )
            seen_poet_titles.add(title_key)

        year = poem.get("year")
        if _is_int(year):
            if not (1500 <= year <= PUBLIC_DOMAIN_MAX_DEATH_YEAR):
                errors.append(
                    f"{label}: некорректный год написания {year} (ожидается 1500..{PUBLIC_DOMAIN_MAX_DEATH_YEAR})."
                )
        elif isinstance(year, str):
            found_years = [int(match) for match in _YEAR_IN_STR_RE.findall(year)]
            if _PLACEHOLDER_RE.search(year) or not found_years:
                errors.append(
                    f"{label}: поле year '{year}' должно содержать корректный четырёхзначный год."
                )
            else:
                out_of_range = [
                    y for y in found_years if not (1500 <= y <= PUBLIC_DOMAIN_MAX_DEATH_YEAR)
                ]
                if out_of_range:
                    errors.append(
                        f"{label}: некорректный год написания {out_of_range[0]} в поле year '{year}' "
                        f"(ожидается 1500..{PUBLIC_DOMAIN_MAX_DEATH_YEAR})."
                    )
        else:
            errors.append(f"{label}: поле year должно быть числом или строкой с годом написания.")

        text = poem.get("text")
        if not isinstance(text, str) or not text.strip():
            errors.append(f"{label}: текст стихотворения (text) пустой.")
        else:
            metrics = compute_poem_metrics(text)
            if metrics["line_count"] < 2:
                errors.append(
                    f"{label}: текст стихотворения должен содержать не менее 2 непустых строк "
                    f"(найдено: {metrics['line_count']})."
                )
            if _contains_placeholder(text):
                errors.append(
                    f"{label}: текст стихотворения содержит заглушку (TODO/TBD или отсутствие букв)."
                )
            else:
                non_empty_lines = [
                    line.strip()
                    for line in normalize_newlines(text).split("\n")
                    if line.strip()
                ]
                meaningful_lines = [line for line in non_empty_lines if _has_letters(line)]
                if len(meaningful_lines) < 2:
                    errors.append(
                        f"{label}: текст стихотворения содержит менее 2 содержательных строк."
                    )

        grades_list = poem.get("grades")
        if not isinstance(grades_list, list):
            errors.append(f"{label}: поле grades должно быть списком номеров классов.")
        else:
            seen_poem_grades: set[int] = set()
            for g in grades_list:
                if not _is_int(g) or not (1 <= g <= 11):
                    errors.append(
                        f"{label}: недопустимый номер класса {g!r} в поле grades (ожидается 1..11)."
                    )
                else:
                    if g in seen_poem_grades:
                        errors.append(f"{label}: дублирующийся класс {g} в поле grades.")
                    seen_poem_grades.add(g)
                    if seen_grade_nums and g not in seen_grade_nums:
                        errors.append(
                            f"{label}: класс {g} отсутствует в data/grades.json."
                        )

        themes_list = poem.get("themes")
        if not isinstance(themes_list, list) or not themes_list:
            errors.append(f"{label}: поле themes должно быть непустым списком ID тем.")
        else:
            seen_poem_themes: set[str] = set()
            for tid in themes_list:
                if not isinstance(tid, str) or not tid.strip():
                    errors.append(f"{label}: пустой элемент в поле themes.")
                elif tid not in seen_theme_ids:
                    errors.append(f"{label}: указана несуществующая тема '{tid}'.")
                elif tid in seen_poem_themes:
                    errors.append(f"{label}: дублирующаяся тема '{tid}' в поле themes.")
                else:
                    seen_poem_themes.add(tid)

        if not isinstance(poem.get("featured"), bool):
            errors.append(f"{label}: поле featured должно быть булевым (true/false).")

        analysis = poem.get("analysis")
        if not isinstance(analysis, dict):
            errors.append(f"{label}: поле analysis должно быть объектом.")
        else:
            for field_name in _ANALYSIS_REQUIRED_STR_FIELDS:
                val = analysis.get(field_name)
                if not isinstance(val, str) or _contains_placeholder(val):
                    errors.append(
                        f"{label}: поле analysis.{field_name} пустое или содержит заглушку."
                    )
            devices = analysis.get("devices")
            if not isinstance(devices, list) or not devices:
                errors.append(
                    f"{label}: поле analysis.devices должно быть непустым списком художественных средств."
                )
            else:
                for d_idx, device in enumerate(devices):
                    if not isinstance(device, str) or _contains_placeholder(device):
                        errors.append(
                            f"{label}: элемент analysis.devices[{d_idx}] пустой или содержит заглушку."
                        )

    # 6. Покрытие всех классов 1..11 и всех тем (в строгом режиме)
    if strict_coverage:
        for grade_num in range(1, 12):
            if not catalog.poems_by_grade.get(grade_num):
                errors.append(
                    f"Покрытие каталога: для {grade_num} класса нет ни одного стихотворения."
                )
        for theme_id in sorted(seen_theme_ids):
            if not catalog.poems_by_theme.get(theme_id):
                errors.append(
                    f"Покрытие каталога: для темы '{theme_id}' нет ни одного стихотворения."
                )

    return errors
