"""Переиспользуемый импортёр канонических стихотворений из русской Викитеки."""

from __future__ import annotations

import argparse
from collections import Counter
import html
import json
from pathlib import Path
import re
import sys
import time
from typing import Any
import urllib.error
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.content import (  # noqa: E402
    PUBLIC_DOMAIN_MAX_DEATH_YEAR,
    compute_poem_metrics,
    normalize_newlines,
)
from src.seo import normalize_search_text  # noqa: E402


def _configure_utf8_io() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except OSError:
                pass

WIKISOURCE_API = "https://ru.wikisource.org/w/api.php"
USER_AGENT = "StihotekaCatalogTool/1.0 (+https://stihlab.ru)"

_OLD_ORTHO_CHARS_RE = re.compile(r"[ѣѢіІѳѲѵѴ]")
_HARD_SIGN_RE = re.compile(r"[бвгджзклмнпрстфхцчшщ]ъ\b", re.IGNORECASE)
_OLD_ORTHO_TITLE_RE = re.compile(r"(/ДО\b|\(ДО\)|дореформенн)", re.IGNORECASE)
_INDEX_TITLE_RE = re.compile(
    r"(^Категория:|^Викитека:|^Индекс:|\(значения\)$|/Список\b|Сочинения\b|Собрание сочинений)",
    re.IGNORECASE,
)
_POEM_TAG_RE = re.compile(r"<poem(?:\s[^>]*)?>(.*?)</poem>", re.IGNORECASE | re.DOTALL)
_STIHI_TEMPLATE_RE = re.compile(r"\{\{\s*стих[иа]?\s*\|", re.IGNORECASE)
_REF_BLOCK_RE = re.compile(r"<ref(?:\s[^>]*)?>.*?</ref>", re.IGNORECASE | re.DOTALL)
_REF_SELF_RE = re.compile(r"<ref[^>]*/\s*>", re.IGNORECASE)
_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
_DROP_TEMPLATES_RE = re.compile(
    r"\{\{\s*(?:страница|anchor|sfn|переход|якорь|примечание|сноска|indent|nr|отступ|номер строки|poem-on|poem-off|poem-title|эпиграф|посвящение)\b[^{}]*\}\}"
    r"|\{\{\s*(?:№|\*{3})(?:\|[^{}]*)?\}\}",
    re.IGNORECASE,
)
_INDENT_TEXT_RE = re.compile(r"\{\{\s*(?:indent|отступ)\s*\|\s*[^|{}]+\|\s*([^{}]*)\}\}", re.IGNORECASE)
_SUMAROKOV_TPL_RE = re.compile(r"\{\{\s*Стихотворение Сумарокова\b", re.IGNORECASE)
_BR_RE = re.compile(r"<br\s*/?>", re.IGNORECASE)
_HTML_TAG_RE = re.compile(r"</?[a-zA-Z][a-zA-Z0-9]*(?:\s[^>]*)?>")
_WIKI_LINK_PIPE_RE = re.compile(r"\[\[[^\[\]|]+\|([^\[\]]+)\]\]")
_WIKI_LINK_SIMPLE_RE = re.compile(r"\[\[([^\[\]|]+)\]\]")
_WIKI_QUOTES_RE = re.compile(r"'{2,5}")
_DIRTY_REMAINS_RE = re.compile(r"(\{\{|\}\}|\[\[|\]\]|[<>])")
_YEAR_RE = re.compile(r"\b(1[5-9]\d{2})\b")
_TRAILING_DATE_LINE_RE = re.compile(
    r"^(?:[\[\(]?\s*(?:\d{1,2}\s+[а-яё]+\s+)?\d{4}(?:\s*г\.?)?\s*[\]\)]?|<small>.*?</small>)$",
    re.IGNORECASE,
)
_ABOUT_TEXT_RE = re.compile(r"\{\{\s*О\s*тексте\b(.*?)\n\}\}", re.IGNORECASE | re.DOTALL)
_POEM_TEMPLATE_START_RE = re.compile(r"\{\{\s*(?:poemx|f|f1|f2)\s*\|", re.IGNORECASE)


def is_pre_reform_orthography(title: str, wikitext: str) -> bool:
    """Определяет дореформенную орфографию по заголовку и характерным признакам текста."""
    if _OLD_ORTHO_TITLE_RE.search(title):
        return True
    if _OLD_ORTHO_CHARS_RE.search(wikitext):
        return True
    if len(_HARD_SIGN_RE.findall(wikitext)) >= 3:
        return True
    return False


def _extract_about_field(wikitext: str, field_name: str) -> str:
    m_block = _ABOUT_TEXT_RE.search(wikitext)
    if not m_block:
        return ""
    block = m_block.group(1)
    m_field = re.search(
        rf"^\s*\|\s*{re.escape(field_name)}\s*=\s*(.+)$",
        block,
        re.IGNORECASE | re.MULTILINE,
    )
    if not m_field:
        return ""
    val = m_field.group(1).strip()
    val = _WIKI_LINK_PIPE_RE.sub(r"\1", val)
    val = _WIKI_LINK_SIMPLE_RE.sub(r"\1", val)
    val = _COMMENT_RE.sub("", val).strip()
    return html.unescape(val)


def clean_poem_title(page_title: str, wikitext: str = "") -> str:
    """Возвращает чистое название стихотворения без уточнений автора в скобках."""
    from_tpl = _extract_about_field(wikitext, "НАЗВАНИЕ") if wikitext else ""
    if not from_tpl and wikitext:
        m_t = re.search(r"^\s*\|\s*НАЗВАНИЕ\s*=\s*(.+)$", wikitext, re.IGNORECASE | re.MULTILINE)
        if m_t:
            raw_t = _WIKI_LINK_PIPE_RE.sub(r"\1", m_t.group(1).strip())
            from_tpl = html.unescape(_WIKI_LINK_SIMPLE_RE.sub(r"\1", raw_t))
    # Убираем шаблоны-обёртки в названиях (например <br> или <...>)
    if from_tpl and not _DIRTY_REMAINS_RE.search(from_tpl) and "<" not in from_tpl:
        candidate = from_tpl
    else:
        candidate = page_title
        if "/" in candidate:
            candidate = candidate.split("/")[-1]
        candidate = re.sub(r"\s*\([^()]*\)\s*$", "", candidate).strip()
    candidate = _WIKI_QUOTES_RE.sub("", candidate).strip()
    return re.sub(r"\s+", " ", candidate)


def _extract_sumarokov_block(wikitext: str) -> str | None:
    """Извлекает поле ТЕКСТ из шаблона {{Стихотворение Сумарокова|...|ТЕКСТ=...}}."""
    m = _SUMAROKOV_TPL_RE.search(wikitext)
    if not m:
        return None
    i = m.end()
    depth = 2
    n = len(wikitext)
    start = i
    while i < n and depth > 0:
        two = wikitext[i : i + 2]
        if two == "{{":
            depth += 2
            i += 2
            continue
        if two == "}}":
            depth -= 2
            if depth == 0:
                inner = wikitext[start:i]
                m_text = re.search(r"^\s*\|\s*ТЕКСТ\s*=\s*(.+)$", inner, re.IGNORECASE | re.DOTALL | re.MULTILINE)
                if m_text:
                    return m_text.group(1)
                return None
            i += 2
            continue
        i += 1
    return None


def _extract_poemx_blocks(wikitext: str) -> tuple[list[str], list[str]]:
    """Извлекает позиционные параметры тела и хвоста из шаблонов {{poemx|...}} и {{f|...}}."""
    bodies: list[str] = []
    tails: list[str] = []
    pos = 0
    while True:
        match = _POEM_TEMPLATE_START_RE.search(wikitext, pos)
        if not match:
            break
        start = match.end()
        depth = 2
        link_depth = 0
        params: list[str] = []
        buf_start = start
        i = start
        n = len(wikitext)
        while i < n and depth > 0:
            two = wikitext[i : i + 2]
            if two == "{{":
                depth += 2
                i += 2
                continue
            if two == "}}":
                depth -= 2
                if depth == 0:
                    params.append(wikitext[buf_start:i])
                    i += 2
                    break
                i += 2
                continue
            if two == "[[":
                link_depth += 1
                i += 2
                continue
            if two == "]]" and link_depth > 0:
                link_depth -= 1
                i += 2
                continue
            if wikitext[i] == "|" and depth == 2 and link_depth == 0:
                params.append(wikitext[buf_start:i])
                buf_start = i + 1
            i += 1
        pos = i
        if len(params) >= 2:
            # Убираем именованные параметры (например |стиль=...); берём первый непустой блок после заголовка
            positional = [p for p in params[1:] if not re.match(r"^\s*[а-яёa-z0-9_-]+\s*=", p, re.IGNORECASE)]
            if positional and positional[0].strip():
                bodies.append(positional[0])
                if len(positional) > 1 and positional[1].strip():
                    tails.append(positional[1].strip())
    return bodies, tails


def extract_year_from_wikitext(
    wikitext: str,
    *,
    min_year: int = 1500,
    max_year: int = PUBLIC_DOMAIN_MAX_DEATH_YEAR,
) -> int | None:
    """Пытается извлечь достоверный год написания из шаблона {{Отексте}} или концовки."""
    for field in ("ДАТАСОЗДАНИЯ", "ДАТАПУБЛИКАЦИИ", "ГОДСОЗДАНИЯ"):
        raw_val = _extract_about_field(wikitext, field)
        if not raw_val:
            continue
        for match in _YEAR_RE.findall(raw_val):
            year = int(match)
            if min_year <= year <= max_year:
                return year

    # Для {{Стихотворение Сумарокова}} поле ДАТАПУБЛИКАЦИИ может быть вне {{Отексте}}
    m_pub = re.search(r"^\s*\|\s*(?:ДАТАПУБЛИКАЦИИ|ГОДСОЗДАНИЯ|ДАТАСОЗДАНИЯ)\s*=\s*(.+)$", wikitext, re.IGNORECASE | re.MULTILINE)
    if m_pub:
        for match in _YEAR_RE.findall(m_pub.group(1)):
            year = int(match)
            if min_year <= year <= max_year:
                return year

    poem_blocks = _POEM_TAG_RE.findall(wikitext)
    if poem_blocks:
        tail_lines = [ln.strip() for ln in poem_blocks[-1].splitlines() if ln.strip()][-3:]
        for line in reversed(tail_lines):
            if _TRAILING_DATE_LINE_RE.match(line):
                m_year = _YEAR_RE.search(line)
                if m_year:
                    year = int(m_year.group(1))
                    if min_year <= year <= max_year:
                        return year

    _, poemx_tails = _extract_poemx_blocks(wikitext)
    for tail in poemx_tails:
        for match in _YEAR_RE.findall(tail):
            year = int(match)
            if min_year <= year <= max_year:
                return year
    return None


def clean_wikisource_poem(wikitext: str) -> tuple[str | None, str | None]:
    """Извлекает и очищает текст из <poem>...</poem> или {{poemx|...}}/{{f|...}}. Возвращает (текст, причина_отказа)."""
    if not wikitext or not wikitext.strip():
        return None, "пустая страница"

    blocks = _POEM_TAG_RE.findall(wikitext)
    if not blocks:
        blocks, _ = _extract_poemx_blocks(wikitext)
    if not blocks:
        sum_block = _extract_sumarokov_block(wikitext)
        if sum_block:
            blocks = [sum_block]
    if not blocks:
        if _STIHI_TEMPLATE_RE.search(wikitext):
            return None, "шаблон {{стих}} без <poem>"
        return None, "нет тега <poem> или {{poemx}} (возможно индекс, проза или перевод)"

    cleaned_blocks: list[str] = []
    for raw_block in blocks:
        text = normalize_newlines(raw_block)
        text = _COMMENT_RE.sub("", text)
        text = _REF_BLOCK_RE.sub("", text)
        text = _REF_SELF_RE.sub("", text)
        text = _INDENT_TEXT_RE.sub(r"\1", text)
        text = _DROP_TEMPLATES_RE.sub("", text)
        text = _BR_RE.sub("\n", text)
        text = _WIKI_LINK_PIPE_RE.sub(r"\1", text)
        text = _WIKI_LINK_SIMPLE_RE.sub(r"\1", text)
        text = _HTML_TAG_RE.sub("", text)
        text = _WIKI_QUOTES_RE.sub("", text)
        text = html.unescape(text)
        # Заменяем табы/неразрывные пробелы на обычные пробелы, убираем хвостовые пробелы
        lines = [
            re.sub(r"[ \t\u00a0]+", " ", ln.lstrip(": ")).rstrip()
            for ln in text.split("\n")
        ]
        # Убираем служебную строку даты в самом конце, если она одиночная и выглядит как дата
        while lines and not lines[-1]:
            lines.pop()
        if lines and _TRAILING_DATE_LINE_RE.match(lines[-1]):
            lines.pop()
        while lines and not lines[0]:
            lines.pop(0)
        while lines and not lines[-1]:
            lines.pop()

        # Сжимаем множественные пустые строки внутри строф в одну пустую строку
        normalized_lines: list[str] = []
        prev_blank = False
        for ln in lines:
            if not ln:
                if not prev_blank and normalized_lines:
                    normalized_lines.append("")
                prev_blank = True
            else:
                normalized_lines.append(ln)
                prev_blank = False
        if normalized_lines:
            cleaned_blocks.append("\n".join(normalized_lines))

    if not cleaned_blocks:
        return None, "пустой текст после очистки <poem>"

    full_text = "\n\n".join(cleaned_blocks).strip()
    if _DIRTY_REMAINS_RE.search(full_text):
        return None, "остались неразобранные элементы вики-разметки/HTML"
    if _OLD_ORTHO_CHARS_RE.search(full_text) or len(_HARD_SIGN_RE.findall(full_text)) >= 3:
        return None, "дореформенная орфография внутри текста"

    return full_text, None


def _api_get(params: dict[str, str], *, max_retries: int = 4) -> dict[str, Any]:
    encoded = urllib.parse.urlencode({**params, "format": "json"})
    use_post = len(encoded) > 1500
    retryable_codes = {429, 500, 502, 503, 504}
    for attempt in range(max_retries + 1):
        if use_post:
            req = urllib.request.Request(
                WIKISOURCE_API,
                data=encoded.encode("utf-8"),
                headers={"User-Agent": USER_AGENT, "Content-Type": "application/x-www-form-urlencoded"},
            )
        else:
            req = urllib.request.Request(f"{WIKISOURCE_API}?{encoded}", headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code not in retryable_codes or attempt >= max_retries:
                raise
            retry_after_raw = exc.headers.get("Retry-After") if exc.headers else None
            wait_seconds = 2.0 * (2**attempt)
            if retry_after_raw:
                try:
                    wait_seconds = max(wait_seconds, float(retry_after_raw))
                except ValueError:
                    pass
            time.sleep(wait_seconds)
    raise RuntimeError("Недостижимое состояние при запросе к API Викитеки")


def fetch_category_titles(category_name: str, *, delay: float = 0.25) -> list[str]:
    """Получает список названий страниц из категории ru.wikisource.org."""
    clean_cat = category_name.strip()
    if not clean_cat.lower().startswith("категория:"):
        clean_cat = f"Категория:{clean_cat}"

    titles: list[str] = []
    cmcontinue: str | None = None
    while True:
        params = {
            "action": "query",
            "list": "categorymembers",
            "cmtitle": clean_cat,
            "cmnamespace": "0",
            "cmlimit": "500",
        }
        if cmcontinue:
            params["cmcontinue"] = cmcontinue
        data = _api_get(params)
        for item in data.get("query", {}).get("categorymembers", []):
            title = item.get("title")
            if isinstance(title, str) and title:
                titles.append(title)
        cmcontinue = data.get("continue", {}).get("cmcontinue")
        if not cmcontinue:
            break
        if delay > 0:
            time.sleep(delay)
    return titles


def fetch_pages_wikitext(titles: list[str], *, delay: float = 0.25) -> dict[str, str]:
    """Загружает исходный wikitext для списка страниц пакетами по 25."""
    result: dict[str, str] = {}
    batch_size = 25
    for start in range(0, len(titles), batch_size):
        batch = titles[start : start + batch_size]
        data = _api_get(
            {
                "action": "query",
                "prop": "revisions",
                "rvprop": "content",
                "rvslots": "main",
                "redirects": "1",
                "titles": "|".join(batch),
            }
        )
        query_obj = data.get("query", {})
        pages = query_obj.get("pages", {})
        loaded_by_title: dict[str, str] = {}
        for page in pages.values():
            if "missing" in page:
                continue
            title = page.get("title")
            revs = page.get("revisions", [])
            if not title or not revs:
                continue
            slot_main = revs[0].get("slots", {}).get("main", {})
            content = slot_main.get("*") or revs[0].get("*") or ""
            if isinstance(content, str):
                result[title] = content
                loaded_by_title[title] = content

        # Строим цепочку normalized -> redirects -> канонический title,
        # чтобы исходные запрошенные заголовки тоже находились в result.
        norm_map = {
            item["from"]: item["to"]
            for item in query_obj.get("normalized", [])
            if isinstance(item, dict) and item.get("from") and item.get("to")
        }
        redir_map = {
            item["from"]: item["to"]
            for item in query_obj.get("redirects", [])
            if isinstance(item, dict) and item.get("from") and item.get("to")
        }
        for orig_title in batch:
            resolved = norm_map.get(orig_title, orig_title)
            seen_chain: set[str] = set()
            while resolved in redir_map and resolved not in seen_chain:
                seen_chain.add(resolved)
                resolved = redir_map[resolved]
            if resolved in loaded_by_title and orig_title not in result:
                result[orig_title] = loaded_by_title[resolved]

        if delay > 0 and start + batch_size < len(titles):
            time.sleep(delay)
    return result


def _load_existing_dedup_sets(root: Path, poet_id: str) -> tuple[set[str], set[str]]:
    poem_file = root / "data" / "poems" / f"{poet_id}.json"
    norm_titles: set[str] = set()
    norm_first_lines: set[str] = set()
    if not poem_file.is_file():
        return norm_titles, norm_first_lines

    poems = json.loads(poem_file.read_text(encoding="utf-8"))
    for poem in poems:
        if not isinstance(poem, dict):
            continue
        title = str(poem.get("title", "")).strip()
        if title:
            norm_titles.add(normalize_search_text(title))
        text = str(poem.get("text", ""))
        first = next((ln.strip() for ln in normalize_newlines(text).split("\n") if ln.strip()), "")
        if first:
            norm_first_lines.add(normalize_search_text(first))
    return norm_titles, norm_first_lines


def collect_candidates(
    *,
    root: Path,
    poet_id: str,
    categories: list[str],
    explicit_titles: list[str],
    limit: int,
    min_lines: int,
    max_lines: int,
    delay: float,
) -> tuple[list[dict[str, Any]], Counter[str]]:
    poets_raw = json.loads((root / "data" / "poets.json").read_text(encoding="utf-8"))
    poets = {p["id"]: p for p in poets_raw if isinstance(p, dict) and p.get("id")}
    if poet_id not in poets:
        raise ValueError(f"Поэт '{poet_id}' не найден в data/poets.json")
    poet = poets[poet_id]
    birth_year = int(poet["birth_year"])
    death_year = int(poet["death_year"])
    min_year = max(1500, birth_year + 10)
    max_year = min(PUBLIC_DOMAIN_MAX_DEATH_YEAR, death_year)

    raw_titles: list[str] = list(explicit_titles)
    for cat in categories:
        raw_titles.extend(fetch_category_titles(cat, delay=delay))

    # Убираем дубли страниц и заведомо неподходящие заголовки до сетевой загрузки
    seen_raw: set[str] = set()
    filtered_titles: list[str] = []
    stats: Counter[str] = Counter()
    for t in raw_titles:
        if t in seen_raw:
            continue
        seen_raw.add(t)
        if _OLD_ORTHO_TITLE_RE.search(t):
            stats["дореформенный заголовок"] += 1
            continue
        if _INDEX_TITLE_RE.search(t):
            stats["служебная/индексная страница"] += 1
            continue
        filtered_titles.append(t)

    seen_titles, seen_first_lines = _load_existing_dedup_sets(root, poet_id)
    candidates: list[dict[str, Any]] = []

    # Загружаем пакетами и останавливаемся, как только собрали limit чистых стихов
    batch_size = 25
    for start in range(0, len(filtered_titles), batch_size):
        if len(candidates) >= limit:
            break
        batch = filtered_titles[start : start + batch_size]
        pages_map = fetch_pages_wikitext(batch, delay=delay)
        for page_title in batch:
            if len(candidates) >= limit:
                break
            wikitext = pages_map.get(page_title)
            if wikitext is None:
                stats["страница не найдена"] += 1
                continue
            stats["проверено страниц"] += 1

            if is_pre_reform_orthography(page_title, wikitext):
                stats["дореформенная орфография"] += 1
                continue

            text, reason = clean_wikisource_poem(wikitext)
            if text is None:
                stats[reason or "ошибка очистки"] += 1
                continue

            metrics = compute_poem_metrics(text)
            line_count = metrics["line_count"]
            if line_count < min_lines or line_count > max_lines:
                stats[f"длина вне диапазона ({min_lines}..{max_lines})"] += 1
                continue

            clean_title = clean_poem_title(page_title, wikitext)
            if not clean_title:
                stats["пустой заголовок"] += 1
                continue

            norm_t = normalize_search_text(clean_title)
            norm_fl = normalize_search_text(metrics["first_line"])
            if norm_t in seen_titles or (norm_fl and norm_fl in seen_first_lines):
                stats["дубликат по названию или первой строке"] += 1
                continue

            year = extract_year_from_wikitext(wikitext, min_year=min_year, max_year=max_year)
            seen_titles.add(norm_t)
            if norm_fl:
                seen_first_lines.add(norm_fl)

            candidates.append(
                {
                    "poet_id": poet_id,
                    "source_title": page_title,
                    "title": clean_title,
                    "year": year,
                    "line_count": line_count,
                    "stanza_count": metrics["stanza_count"],
                    "length_category": metrics["length_category"],
                    "text": text,
                }
            )
            stats["отобрано чистых"] += 1

    return candidates, stats


def main(argv: list[str] | None = None) -> int:
    _configure_utf8_io()
    parser = argparse.ArgumentParser(
        description="Импорт канонических стихотворений из русской Викитеки (ru.wikisource.org)."
    )
    parser.add_argument("--root", type=Path, default=ROOT, help="Корень проекта Стихотека.")
    parser.add_argument("--poet-id", required=True, help="ID поэта из data/poets.json.")
    parser.add_argument(
        "--category",
        action="append",
        default=[],
        help="Категория на ru.wikisource.org (можно указать несколько раз).",
    )
    parser.add_argument(
        "--title",
        action="append",
        default=[],
        help="Точное название страницы на Викитеке (можно указать несколько раз).",
    )
    parser.add_argument("--titles-file", type=Path, help="Файл со списком названий страниц (по одному на строку).")
    parser.add_argument("--limit", type=int, default=30, help="Максимум чистых кандидатов (по умолчанию 30).")
    parser.add_argument("--min-lines", type=int, default=4, help="Минимум строк (по умолчанию 4).")
    parser.add_argument("--max-lines", type=int, default=100, help="Максимум строк (по умолчанию 100).")
    parser.add_argument("--delay", type=float, default=0.6, help="Пауза между запросами API в секундах.")
    parser.add_argument("--out", type=Path, required=True, help="Путь к выходному JSON-файлу кандидатов.")
    args = parser.parse_args(argv)

    explicit_titles = list(args.title)
    if args.titles_file:
        explicit_titles.extend(
            ln.strip()
            for ln in args.titles_file.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.strip().startswith("#")
        )

    if not args.category and not explicit_titles:
        print("Укажите хотя бы одну --category, --title или --titles-file.", file=sys.stderr)
        return 2

    candidates, stats = collect_candidates(
        root=args.root.resolve(),
        poet_id=args.poet_id,
        categories=args.category,
        explicit_titles=explicit_titles,
        limit=args.limit,
        min_lines=args.min_lines,
        max_lines=args.max_lines,
        delay=args.delay,
    )

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(candidates, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"Поэт: {args.poet_id} | Сохранено кандидатов: {len(candidates)} -> {args.out}")
    for key, val in stats.items():
        print(f"  - {key}: {val}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
