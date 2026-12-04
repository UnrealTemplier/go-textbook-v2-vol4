#!/usr/bin/env python3
"""
Автолинтер стиля, структуры, KaTeX-безопасности, врезок практики и упражнений для Тома 4 (`go-textbook-v2-vol4`).

Использование:
    python3 book/tools/check_style_vol4.py sources
    python3 book/tools/check_style_vol4.py "sources/1. Природа распределённых систем, время и CAP_PACELC"
"""

import os
import re
import sys

AI_CLICHES = [
    r"в современном мире",
    r"в современном быстро меняющемся мире",
    r"в эпоху высоконагруженных",
    r"важно понимать,\s*что",
    r"стоит отметить,\s*что",
    r"давайте погрузимся",
    r"не секрет,\s*что",
    r"подводя итог",
    r"итак,\s*в этом уроке",
    r"как известно,\s*в",
    r"добро пожаловать в удивительный мир",
]

ROLEPLAY_PATTERNS = [
    r"\bмы с кеном\b",
    r"\bв моей практике\b",
    r"\bя помню\b",
    r"\bкогда я работал в bell labs\b",
    r"\bмы с деннисом\b",
]

MECH_SYMP_PATTERN = re.compile(
    r"mechanical sympathy|механическ\w+\s+сочувств\w*|механическ\w+\s+симпати\w*",
    re.I,
)

# Голые параметры $1, $2 или переменные $PATH/$HOME вне кода и LaTeX
BARE_DOLLAR_VAR_RE = re.compile(r"(?<![\\A-Za-z0-9_])\$[1-9][0-9]*(?!\s*\\)")

# Запрещённые игрушечные идентификаторы в примерах кода Go
FOO_BAR_RE = re.compile(r"\b(foo|bar|baz|MyStruct|DoSomething)\b")

# Устаревшие идиомы, запрещённые в Томе 4
DEPRECATED_GO_RE = re.compile(
    r"\bio/ioutil\b|\brand\.Seed\b|httputil\.ReverseProxy\s*\{[^}]*\bDirector\s*:|\.Temporary\(\)"
)


def strip_fences_and_inline_code(text: str) -> str:
    """Удаляет fenced code blocks (в т. ч. внутри цитат/спойлеров `> `) и inline code."""
    out_lines = []
    in_fence = False
    fence_marker = ""
    for line in text.splitlines():
        unquoted = re.sub(r"^(?:\s*>\s*)+", "", line)
        stripped = unquoted.lstrip()
        m = re.match(r"^(`{3,}|~{3,})", stripped)
        if m:
            marker = m.group(1)
            if not in_fence:
                in_fence = True
                fence_marker = marker[0]
            elif stripped.startswith(fence_marker * len(marker)):
                in_fence = False
                fence_marker = ""
            out_lines.append("")
            continue
        if in_fence:
            out_lines.append("")
            continue
        cleaned = re.sub(r"`[^`\n]+`", "", unquoted)
        out_lines.append(cleaned)
    return "\n".join(out_lines)


def extract_code_fences(text: str) -> list[tuple[int, str, str]]:
    """Возвращает список (start_line, lang, body) для всех fenced code blocks."""
    blocks = []
    in_fence = False
    fence_marker = ""
    fence_len = 0
    lang = ""
    start_line = 0
    buf: list[str] = []
    for idx, line in enumerate(text.splitlines(), 1):
        unquoted = re.sub(r"^(?:\s*>\s*)+", "", line)
        stripped = unquoted.lstrip()
        m = re.match(r"^(`{3,}|~{3,})(.*)$", stripped)
        if m:
            marker = m.group(1)
            rest = m.group(2).strip()
            if not in_fence:
                in_fence = True
                fence_marker = marker[0]
                fence_len = len(marker)
                lang = rest.split()[0].lower() if rest else ""
                start_line = idx
                buf = []
                continue
            elif marker[0] == fence_marker and len(marker) >= fence_len and not rest:
                in_fence = False
                blocks.append((start_line, lang, "\n".join(buf)))
                continue
        if in_fence:
            buf.append(unquoted)
    return blocks


def check_file(path: str) -> tuple[list[str], list[str], int]:
    """Возвращает (errors, warnings, word_count)."""
    errors: list[str] = []
    warnings: list[str] = []

    with open(path, "r", encoding="utf-8") as f:
        raw = f.read()

    words = len(raw.split())
    basename = os.path.basename(path)
    is_index = bool(re.match(r"^0+\. ", basename))

    # 1. Запрет # H1 вне fenced blocks
    no_code = strip_fences_and_inline_code(raw)
    for idx, line in enumerate(no_code.splitlines(), 1):
        if re.match(r"^#\s+", line):
            errors.append(f"L{idx}: найден заголовок '# H1' (движок генерирует H1 из имени файла)")

    # 2. Первая непустая строка должна быть курсивным подзаголовком *...*
    non_empty = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    if not non_empty:
        errors.append("пустой файл")
        return errors, warnings, 0
    first = non_empty[0]
    if not (first.startswith("*") and first.endswith("*") and len(first) > 4):
        errors.append("первая строка должна быть курсивным подзаголовком *...*")

    # 3. Запрет Mechanical Sympathy
    if MECH_SYMP_PATTERN.search(raw):
        errors.append("найден запрещённый штамп 'Mechanical Sympathy / механическое сочувствие'")

    # 4. Запрет ролеплея и 1-го лица
    for pat in ROLEPLAY_PATTERNS:
        if re.search(pat, no_code, re.I):
            errors.append(f"найден запрещённый ролеплей от 1-го лица: {pat}")

    # 5. Запрет AI-клише
    for pat in AI_CLICHES:
        if re.search(pat, no_code, re.I):
            errors.append(f"найдено AI-клише: {pat}")

    # 6. Запрет '!' в авторской прозе (игнорируем callout-теги, картинки, !=)
    for idx, line in enumerate(no_code.splitlines(), 1):
        s = line.strip()
        s = re.sub(r"^(?:>\s*)?\[![A-Za-z0-9_-]+\]", "", s)
        s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)
        s = re.sub(r"!\[\[[^\]]+\]\]", "", s)
        s = s.replace("!=", "")
        if "!" in s:
            errors.append(f"L{idx}: найден восклицательный знак '!' в прозе: {s[:80]}")

    # 7. Голые параметры $1, $2 в тексте (конфликт с KaTeX)
    no_latex = re.sub(r"\$\$[^$]+\$\$", "", no_code, flags=re.S)
    no_latex = re.sub(r"\$[^$\n]+\$", "", no_latex)
    for idx, line in enumerate(no_latex.splitlines(), 1):
        if BARE_DOLLAR_VAR_RE.search(line):
            errors.append(f"L{idx}: обнаружен голый параметр $N вне бэктиков (сломает KaTeX)")

    bare_dollar_count = no_code.count("$$")
    if bare_dollar_count % 2 != 0:
        errors.append("нечётное число '$$' в тексте (сломает KaTeX)")

    # 8. Проверка грейдов на врезках «Собеседование»
    for idx, line in enumerate(raw.splitlines(), 1):
        if re.search(r"\[!tip\]\s*Собеседован|\[!info\]\s*Собеседован|\[!check\]\s*Собеседован", line, re.I):
            if not re.search(r"\[(Junior|Middle|Senior/Staff|Senior|Staff)\]", line):
                errors.append(f"L{idx}: врезка 'Собеседование' без грейда [Junior]/[Middle]/[Senior/Staff]")

    # 9. Запрет игрушечных идентификаторов и устаревшего API в Go-коде
    for start_line, lang, body in extract_code_fences(raw):
        if lang == "go":
            m = FOO_BAR_RE.search(body)
            if m:
                errors.append(f"L{start_line}: игрушечный идентификатор '{m.group(1)}' в Go-коде (используйте домен RaftKV)")
            d = DEPRECATED_GO_RE.search(body)
            if d:
                warnings.append(f"L{start_line}: подозрение на устаревший Go API '{d.group(0)}' (проверьте, не антипаттерн ли это с пометкой)")

    # 10. Упражнения, практика и объём (только для обычных уроков, не 00. О разделе.md)
    if not is_index:
        sol_count = raw.count("> [!solution]")
        if sol_count < 2:
            errors.append(f"найдено только {sol_count} блоков '> [!solution]' (минимум 2)")
        if "> [!practice]" not in raw:
            errors.append("отсутствует врезка '> [!practice]' со ссылкой на подпапку тетради или репозиторий RaftKV")
        if words < 1200:
            errors.append(f"слишком короткий урок: {words} слов (минимум 1200, цель 1500–2300)")
        elif words < 1400:
            warnings.append(f"коротковатый урок: {words} слов (цель 1500–2300)")
        elif words > 2700:
            warnings.append(f"длинноватый урок: {words} слов (цель 1500–2300)")

    return errors, warnings, words


def main() -> int:
    targets = sys.argv[1:] or ["sources"]
    files: list[str] = []
    for t in targets:
        if os.path.isfile(t):
            files.append(t)
        elif os.path.isdir(t):
            for root, _, names in os.walk(t):
                for name in sorted(names):
                    if name.endswith(".md"):
                        files.append(os.path.join(root, name))
        else:
            print(f"ERROR: путь не найден: {t}", file=sys.stderr)
            return 2

    files.sort()
    total_err = 0
    total_warn = 0
    total_words = 0

    for fp in files:
        errs, warns, words = check_file(fp)
        total_words += words
        if errs:
            total_err += len(errs)
            print(f"FAIL {fp} ({words}w):")
            for e in errs:
                print(f"  [ERR]  {e}")
        if warns:
            total_warn += len(warns)
            if not errs:
                print(f"WARN {fp} ({words}w):")
            for w in warns:
                print(f"  [WARN] {w}")

    print(
        f"\nПроверено файлов: {len(files)}, всего слов: {total_words:,}, "
        f"ошибок: {total_err}, предупреждений: {total_warn}."
    )
    return 1 if total_err > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
