"""Citation checks for research reports written in Markdown.

Two modes:
  ledger (default)  citations are evidence ids such as [E3]; the ledger EVIDENCE.md holds one row per claim.
  sources           citations are document ids such as [D02-spec-v2]; opts["sources"] names a folder (every file
                    name without its extension is an id) or a text file with one id per line. No ledger is needed.
opts["per_number"] makes it a failure when a number does not carry its own citation.
"""
import datetime
import os
import re
from urllib.parse import urlparse

from eesx.core import Report

ID_RE = re.compile(r"\bE\d+\b", re.I)
CITE_RE = re.compile(r"\[\s*(E\d+(?:\s*,\s*E\d+)*)\s*\]", re.I)
DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
NUM_RE = re.compile(
    r"(?:\b\d{2,}\b|\b\d+(?:\.\d+)?\s*%|[$"
    + chr(0x20ac) + chr(0x00a3)
    + r"]\s*\d|\b[0-9]+\.[0-9]+\.[0-9]+\b|"
    r"\b\d{4}-\d{1,2}-\d{1,2}\b)")
BRACKET_RE = re.compile(r"\[([^\[\]\n]{1,120})\](?!\()")
MARK = "\x00"
IDENT_RE = re.compile(r"\b[A-Za-z_]+[-_.]?\d[\w.\-]*")
TOKEN_RE = re.compile(
    r"(?<![\w.,/])(?<!\w-)-?"
    r"(?:\d{4}-\d{2}-\d{2}|\d{1,2}:\d{2}(?::\d{2})?|\d+(?:[.,]\d+)*)"
    r"(?![\d/]|-\d|D\b|[.,]\d)")
JOIN_RE = re.compile(r"^\s*[A-Za-z%\"']{0,6}\s*(?:x|X|\*|by|kali|" + chr(0x00d7) + r")\s*$")
END_RE = re.compile(r"[.!?](?:\s|$)")
MONEY_RE = re.compile(r"\b(Rp|IDR|USD|EUR|SGD|MYR)(?=\d)")
AGGREGATORS = {"medium.com", "reddit.com", "x.com", "twitter.com", "linkedin.com", "youtube.com", "quora.com", "dev.to"}


def _table(lines):
    headers = None
    rows = []
    for i, line in enumerate(lines):
        if "|" not in line:
            continue
        cells = [x.strip() for x in line.strip().strip("|").split("|")]
        if headers is None:
            low = [x.lower() for x in cells]
            if any(x == "id" or x.startswith("id ") for x in low) and any("source" in x or "url" in x for x in low):
                headers = cells
                continue
        if headers is not None and i > 0 and all(re.match(r"^:?-{3,}:?$", x.strip()) for x in cells):
            continue
        if headers is not None and len(cells) >= len(headers):
            rows.append((i + 1, cells[:len(headers)]))
    return headers, rows


def _col(headers, terms):
    for i, h in enumerate(headers or []):
        if any(t in h.lower() for t in terms):
            return i
    return None


def _read(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeError):
        return None


def _citations(text):
    out = []
    for m in CITE_RE.finditer(text):
        out.extend(ID_RE.findall(m.group(1).upper()))
    return out


def _body_blocks(text, numbered=False):
    lines = text.splitlines()
    blocks = []
    current = []
    in_code = False
    in_sources = False
    for n, line in enumerate(lines, 1):
        if line.strip().startswith("```"):
            if current:
                blocks.append((current[0][0], "\n".join(x[1] for x in current), "paragraph"))
                current = []
            in_code = not in_code
            continue
        if in_code:
            continue
        hm = re.match(r"^\s{0,3}#{1,6}\s+(.*)$", line)
        if hm:
            if current:
                blocks.append((current[0][0], "\n".join(x[1] for x in current), "paragraph"))
                current = []
            title = hm.group(1).strip().rstrip("#").strip().lower()
            in_sources = title in ("sources", "sumber", "references")
            continue
        if in_sources:
            continue
        if not line.strip():
            if current:
                blocks.append((current[0][0], "\n".join(x[1] for x in current), "paragraph"))
                current = []
            continue
        if re.match(r"^\s*\|", line):
            if current:
                blocks.append((current[0][0], "\n".join(x[1] for x in current), "paragraph"))
                current = []
            blocks.append((n, line, "table"))
        elif re.match(r"^\s*[-*+]\s+", line):
            if current:
                blocks.append((current[0][0], "\n".join(x[1] for x in current), "paragraph"))
                current = []
            blocks.append((n, line, "list"))
        elif re.match(r"^\s*\d+[.)]\s+", line):
            # Plain list numbering is navigation, not evidence content for the block check.
            if current:
                blocks.append((current[0][0], "\n".join(x[1] for x in current), "paragraph"))
                current = []
            if numbered:
                blocks.append((n, re.sub(r"^\s*\d+[.)]\s+", "", line), "list"))
        else:
            current.append((n, line))
    if current:
        blocks.append((current[0][0], "\n".join(x[1] for x in current), "paragraph"))
    return blocks


def source_ids(path):
    """Ids of a source collection: file names without extension below a folder, or the lines of a text file."""
    ids = set()
    if os.path.isdir(path):
        for _base, _dirs, files in os.walk(path):
            for name in files:
                if not name.startswith("."):
                    ids.add(os.path.splitext(name)[0])
    else:
        text = _read(path)
        if text is None:
            return None
        for line in text.splitlines():
            line = line.strip().lstrip("-*").strip().strip("`")
            if line and not line.startswith("#"):
                ids.add(line.split()[0])
    return ids


def _bracket_ids(text):
    """Ids inside square brackets that are not Markdown links or check boxes."""
    out = []
    for m in BRACKET_RE.finditer(text):
        inner = m.group(1).strip()
        if inner in ("", "x", "X"):
            continue
        for part in re.split(r"[,;]", inner):
            part = part.strip()
            if part:
                out.append(part)
    return out


def _is_cite(inner, mode_sources):
    inner = inner.strip()
    if mode_sources:
        return inner not in ("", "x", "X")
    return bool(re.fullmatch(r"E\d+(?:\s*,\s*E\d+)*", inner, re.I))


def lone_numbers(block, mode_sources):
    """Numbers in one text block that are not directly followed by their own citation.

    A number is covered when a citation comes after it before the next number and before the sentence ends.
    Sizes joined by x or by (1300 x 2500 mm) count as one quantity. Identifiers such as S-1530, R1325 or Q8,
    ranges such as 10-20, list numbering, links and code are not numbers for this rule.
    """
    text = re.sub(r"`[^`\n]*`", " ", block)
    text = re.sub(r"https?://\S+", " ", text)
    text = BRACKET_RE.sub(lambda m: MARK if _is_cite(m.group(1), mode_sources) else " ", text)
    text = MONEY_RE.sub(lambda m: m.group(1) + " ", text)
    text = IDENT_RE.sub("ident", text)
    toks = [(m.start(), m.end(), m.group(0)) for m in TOKEN_RE.finditer(text)]
    covered = [False] * len(toks)
    for i in range(len(toks) - 1, -1, -1):
        end = toks[i][1]
        nxt = toks[i + 1][0] if i + 1 < len(toks) else len(text)
        rest = text[end:nxt]
        if MARK in rest:
            covered[i] = not END_RE.search(rest[:rest.index(MARK)])
        elif i + 1 < len(toks) and JOIN_RE.match(rest):
            covered[i] = covered[i + 1]
    return [toks[i][2] for i in range(len(toks)) if not covered[i]]


def check_cite(path, opts=None):
    opts = dict(opts or {})
    rep = Report("cite", path)
    report = _read(path)
    if report is None:
        rep.fail("parse", "Cannot read research report")
        report = ""
    else:
        rep.ok("parse", "Research report is readable", True)
    src_path = opts.get("sources")
    mode_sources = bool(src_path)
    known = source_ids(src_path) if mode_sources else None
    ledger_path = opts.get("ledger") or os.path.join(os.path.dirname(path), "EVIDENCE.md")
    ledger = None if mode_sources else _read(ledger_path)
    headers, table_rows = _table(ledger.splitlines()) if ledger is not None else (None, [])
    valid_table = headers is not None and bool(table_rows)
    if mode_sources:
        rep.ok("sources_read", "Source collection is readable and not empty", bool(known),
               "No ids found in %s" % src_path)
        rep.info("ledger", "sources mode: citations are document ids, no ledger is read")
        rep.fact("source_ids", len(known or ()))
    else:
        rep.ok("ledger", "Evidence ledger contains a Markdown table with rows", valid_table,
               "Missing ledger or table rows: %s" % ledger_path)
    id_i = _col(headers, ("id",))
    url_i = _col(headers, ("source", "url"))
    date_i = _col(headers, ("read", "date"))
    quote_i = _col(headers, ("quote", "value"))
    kind_i = _col(headers, ("kind",))
    led_ids = []
    bad_rows = []
    hosts = []
    secondary = 0
    require_quote = bool(opts.get("require_quote", True))
    for line_no, cells in table_rows:
        ident = cells[id_i].strip().upper() if id_i is not None and id_i < len(cells) else ""
        url = cells[url_i].strip() if url_i is not None and url_i < len(cells) else ""
        date = cells[date_i].strip() if date_i is not None and date_i < len(cells) else ""
        quote = cells[quote_i].strip() if quote_i is not None and quote_i < len(cells) else ""
        kind = cells[kind_i].strip().lower() if kind_i is not None and kind_i < len(cells) else ""
        problems = []
        if not re.fullmatch(r"E\d+", ident, re.I):
            problems.append("ID")
        else:
            led_ids.append(ident)
        if not re.match(r"^https?://", url, re.I):
            problems.append("URL")
        else:
            host = urlparse(url).netloc.lower().split(":", 1)[0]
            hosts.append(host)
            if kind == "secondary" or host in AGGREGATORS:
                secondary += 1
        if not DATE_RE.fullmatch(date):
            problems.append("date")
        if require_quote and not quote:
            problems.append("quote")
        if problems:
            bad_rows.append("line %d (%s)" % (line_no, ", ".join(problems)))
    blocks = _body_blocks(report)
    if mode_sources:
        cited = _bracket_ids(report)
        cited_set = set(cited)
        missing = sorted(cited_set - (known or set()))
        rep.ok("cited_exist", "Every cited id exists in the source collection", bool(cited) and not missing,
               ("Unknown ids: " + ", ".join(missing[:12])) if missing else "The report has no citation in square brackets")

        def has_cite(block):
            return any(_is_cite(m.group(1), True) for m in BRACKET_RE.finditer(block))
    else:
        rep.fact("ledger_rows", len(table_rows))
        rep.fact("hosts", sorted(set(hosts)))
        rep.ok("ledger_rows", "Ledger rows have IDs, URLs, dates, and required quotes", not bad_rows, "; ".join(bad_rows))
        dupes = sorted(set(x for x in led_ids if led_ids.count(x) > 1))
        rep.ok("ledger_dupes", "Ledger IDs are unique", not dupes, "Duplicated IDs: " + ", ".join(dupes))
        cited = _citations(report)
        cited_set = set(cited)
        missing = sorted(cited_set - set(led_ids), key=lambda x: int(x[1:]))
        rep.ok("cited_exist", "Every cited evidence ID exists in the ledger", not missing,
               "Missing ledger IDs: " + ", ".join(missing))
        unused = sorted(set(led_ids) - cited_set, key=lambda x: int(x[1:]) if x[1:].isdigit() else 0)
        rep.soft("unused", "Every ledger row is cited", not unused, "Unused ledger IDs: " + ", ".join(unused))

        def has_cite(block):
            return bool(CITE_RE.search(block))
    uncited = []
    for line, block, typ in blocks:
        if NUM_RE.search(block) and not has_cite(block):
            uncited.append("line %d: %s" % (line, re.sub(r"\s+", " ", block).strip()[:120]))
    rep.ok("uncited_numbers", "Number-bearing report blocks have same-block citations", not uncited, "; ".join(uncited[:8]))
    lone = []
    for line, block, typ in _body_blocks(report, numbered=True):
        for tok in lone_numbers(block, mode_sources):
            lone.append("line %d: %s" % (line, tok))
    rep.fact("numbers_without_own_citation", len(lone))
    if opts.get("per_number"):
        rep.ok("per_number", "Every number is directly followed by its own citation", not lone,
               "; ".join(lone[:12]) + (" (and %d more)" % (len(lone) - 12) if len(lone) > 12 else ""))
    elif lone:
        rep.info("per_number", "%d numbers share a citation or have none close by; --per-number makes this a failure"
                 % len(lone), "; ".join(lone[:6]))
    else:
        rep.info("per_number", "every number is directly followed by a citation")
    source_head = re.search(r"(?im)^\s*#{1,6}\s+(?:Sources|Sumber|References)\s*#*\s*$", report)
    missing_urls = []
    if source_head:
        start = source_head.end()
        next_head = re.search(r"(?m)^\s*#{1,6}\s+", report[start:])
        source_body = report[start:start + next_head.start()] if next_head else report[start:]
        for row in table_rows:
            pass
        for url in sorted(set(re.findall(r"https?://[^\s|)]+", ledger or ""))):
            if url not in source_body:
                missing_urls.append(url)
    if mode_sources:
        rep.info("sources", "sources mode: a Sources section is optional")
    elif not source_head:
        rep.fail("sources", "Report has a Sources, Sumber, or References section", "No Sources section")
    elif missing_urls:
        rep.warn("sources", "Ledger URLs appear in the report Sources section", "URLs missing from Sources: " + ", ".join(missing_urls))
    else:
        rep.ok("sources", "Ledger URLs appear in the report Sources section", True)
    first = None
    for line, block, typ in blocks:
        if typ == "paragraph":
            first = block
            break
    first_short = first is None or len(re.findall(r"\b\w+\b", first)) <= 60
    rep.soft("verdict_first", "Opening paragraph is concise", first_short,
             "Opening paragraph exceeds 60 words")
    gap_terms = ("not found", "could not verify", "unverified", "not verified", "belum terverifikasi", "tidak ditemukan")
    rep.soft("gaps", "Report states what could not be verified", any(x in report.lower() for x in gap_terms), "No verification-gap statement found")
    today = opts.get("today")
    if today:
        try:
            now = __import__("datetime").date.fromisoformat(str(today))
            stale = []
            for line_no, cells in table_rows:
                if date_i is not None and date_i < len(cells) and DATE_RE.fullmatch(cells[date_i].strip()):
                    when = __import__("datetime").date.fromisoformat(cells[date_i].strip())
                    if (now - when).days > 30:
                        stale.append("line %d" % line_no)
            rep.soft("stale", "Ledger entries are no more than 30 days old", not stale, "Stale rows: " + ", ".join(stale))
        except ValueError:
            rep.info("stale", "NOT_RUN: invalid today date")
    else:
        rep.info("stale", "NOT_RUN: today was not supplied")
    bad_terms = ("example.com", "source: internet", "various sources", "[citation needed]")
    badph = [x for x in bad_terms
             if x.lower() in report.lower() or x.lower() in (ledger or "").lower()]
    rep.ok("placeholders", "No citation placeholders are present", not badph, "; ".join(badph))
    rep.info("secondary", "Secondary or aggregator sources: %d" % secondary)
    rep.fact("cited_ids", sorted(cited_set, key=lambda x: (0, int(x[1:])) if x[1:].isdigit() else (1, 0)) if not mode_sources
             else sorted(cited_set))
    rep.fact("citations", len(cited))
    rep.fact("blocks_checked", len(blocks))
    rep.fact("uncited_blocks", len(uncited))
    return rep
