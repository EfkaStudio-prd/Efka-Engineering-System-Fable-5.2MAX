"""Heuristic checks for machine-writing signals in Markdown, text, and HTML."""
import html
import os
import re
import statistics

from eesx.core import Report, num

EN_VOCAB = [
    "delve", "tapestry", "testament", "ever-evolving landscape", "in today's fast-paced", "seamless",
    "robust", "leverage", "elevate", "unlock", "pivotal", "crucial role", "game-changer", "cutting-edge",
    "in the realm of", "it's worth noting", "navigate the complexities", "stands as", "serves as a", "boasts",
    "underscores", "fosters", "showcasing", "paradigm", "holistic", "multifaceted", "nuanced", "groundbreaking",
    "transformative", "empower", "harness", "revolutionize", "seamlessly", "synergy", "at its core",
    "in conclusion", "moving forward", "key takeaways", "deep dive", "game changing", "best-in-class",
    "mission-critical", "value proposition", "thought leadership", "world-class", "future-proof", "scalable",
]
ID_VOCAB = [
    "di era digital", "solusi terbaik", "tak perlu khawatir", "tidak perlu khawatir", "dengan demikian",
    "perlu diingat bahwa", "penting untuk dicatat", "dalam dunia yang", "tak hanya itu", "mari kita", "yuk simak",
    "kesimpulannya", "secara keseluruhan", "ujung tombak", "langkah revolusioner", "solusi inovatif",
    "memberdayakan", "mengoptimalkan", "komprehensif", "berkelanjutan", "paradigma", "holistik", "esensial",
    "transformatif", "terdepan", "seamless", "game changer",
]
CHATBOT = ["i hope this helps", "as an ai", "certainly!", "great question",
           "let me know if", "here is", "here's a", "semoga membantu",
           "tentu saja!", "berikut adalah", "sebagai ai"]
DISCLAIMER = ["as of my last update", "i cannot browse", "sejauh pengetahuan saya"]
TAILS = ["highlighting", "underscoring", "ensuring", "showcasing", "reflecting"]
ID_WORDS = ("yang", "dan", "untuk", "dengan", "dari", "tidak", "ini", "itu", "dalam", "pada", "akan", "sebagai")


def _clean(raw, ext):
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end >= 0:
            text = text[end + 4:]
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    text = re.sub(r"<(?i:code|pre)>.*?</(?i:code|pre)>", " ", text, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    text = re.sub(r"https?://[^\s)]+", "", text)
    return text


def _examples(text, matches):
    out = []
    lines = text.splitlines()
    for m in matches[:5]:
        line = text.count("\n", 0, m.start()) + 1
        frag = m.group(0).strip().replace("\n", " ")[:100]
        out.append("line %d: %s" % (line, frag))
    return out


def _find_terms(text, terms):
    found = []
    for term in terms:
        found.extend(re.finditer(re.escape(term), text, re.I))
    return sorted(found, key=lambda x: x.start())


def _sentences(text):
    return [(m.group(0), m.start()) for m in re.finditer(r"[^.!?]+(?:[.!?]+|$)", text, re.M) if m.group(0).strip()]


def _first_word(sentence):
    m = re.search(r"[A-Za-z][A-Za-z'-]*", sentence)
    return m.group(0).lower() if m else ""


def check_prose(path, opts=None):
    opts = dict(opts or {})
    rep = Report("prose", path)
    ext = os.path.splitext(str(path))[1].lower()
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = f.read()
    except (OSError, UnicodeError) as e:
        rep.fail("parse", "Cannot read prose file: %s" % e)
        raw = None
    if raw is None:
        raw = ""
    else:
        rep.ok("parse", "Prose file is readable", True)
    text = _clean(raw, ext)
    words = re.findall(r"\b[\w][\w'/-]*\b", text, re.UNICODE)
    sentences = _sentences(text)
    lang = opts.get("lang")
    if lang not in ("en", "id"):
        low = " ".join(words).lower()
        id_score = sum(len(re.findall(r"\b" + re.escape(w) + r"\b", low)) for w in ID_WORDS)
        en_words = ("the", "and", "for", "with", "this", "that", "are", "is")
        en_score = sum(len(re.findall(r"\b" + w + r"\b", low)) for w in en_words)
        scores = {"id": id_score, "en": en_score}
        lang = "id" if scores["id"] > scores["en"] else "en"
    rep.fact("words", len(words))
    rep.fact("sentences", len(sentences))
    rep.fact("lang", lang)
    hits_total = 0

    def pattern(cid, label, matches, strict=True, status_override=None):
        nonlocal hits_total
        count = len(matches)
        if strict:
            hits_total += count
        if status_override:
            rep.add(status_override, cid, label, "; ".join(_examples(text, matches)))
        elif opts.get("strict", False):
            rep.add("FAIL" if count else "PASS", cid, label, "; ".join(_examples(text, matches)))
        else:
            rep.add("WARN" if count else "PASS", cid, label, "; ".join(_examples(text, matches)))

    dash_re = re.compile("[" + chr(0x2013) + chr(0x2014) + "]")
    pattern("dashes", "No em or en dash characters", list(dash_re.finditer(text)))
    apos = "[\'" + chr(0x2019) + "]"
    not_re = re.compile(
        r"\b(?:not\s+(?:just|only)\b.*?\bbut\b|it" + apos
        + r"s\s+not\b.*?,\s*it" + apos
        + r"s\b|tidak\s+hanya\b.*?\btetapi\s+juga\b|"
        + r"bukan\s+hanya\b.*?\bmelainkan\b|bukan\s+sekadar\b)", re.I | re.S)
    pattern("not_but", "Avoid formulaic not-but constructions", list(not_re.finditer(text)))
    vocab = EN_VOCAB if lang == "en" else ID_VOCAB
    pattern("ai_vocab", "No stock AI vocabulary detected", _find_terms(text, vocab))
    pattern("chatbot", "No chatbot-style language detected", _find_terms(text, CHATBOT))
    pattern("disclaimers", "No generic capability disclaimers detected", _find_terms(text, DISCLAIMER))

    triad_re = re.compile(r"\b[A-Za-z][A-Za-z'-]*\s*,\s*\b[A-Za-z][A-Za-z'-]*\s*,\s*(?:and\s+|or\s+)?\b[A-Za-z][A-Za-z'-]*\s*[.!?]", re.I)
    triads = list(triad_re.finditer(text))
    triad_limit = max(2, (len(words) * 2.0 / 300.0))
    pattern("triads", "Sentence-ending adjective or noun triads stay within density", triads if len(triads) > triad_limit else [])
    tail_re = re.compile(r",\s*(?:" + "|".join(TAILS) + r")\b", re.I)
    pattern("ing_tails", "No formulaic participle sentence tails", list(tail_re.finditer(text)))

    opener_matches = []
    run = 1
    for i in range(1, len(sentences)):
        if _first_word(sentences[i][0]) and _first_word(sentences[i][0]) == _first_word(sentences[i - 1][0]):
            run += 1
        else:
            if run >= 3:
                opener_matches.append(re.match(r"\w+", sentences[i - run][0].strip()))
            run = 1
    if run >= 3 and sentences:
        opener_matches.append(re.match(r"\w+", sentences[-run][0].strip()))
    opener_matches = [x for x in opener_matches if x]
    pattern("openers", "No three consecutive sentences share an opener", opener_matches)
    lens = [len(re.findall(r"\b[\w][\w'/-]*\b", s)) for s, _ in sentences]
    sd = statistics.pstdev(lens) if len(lens) > 1 else 0.0
    rhythm = len(lens) >= 8 and sd < 3.0
    pattern("rhythm", "Sentence lengths have natural variation", [re.search(r"^", text)] if rhythm else [])
    bold = list(re.finditer(r"\*\*[^*]+\*\*|__[^_]+__", text))
    bold_limit = max(6, len(words) * 6.0 / 300.0)
    pattern("bold_scatter", "Bold spans are not scattered excessively", bold if len(bold) > bold_limit else [])
    emoji = list(re.finditer(r"(?m)^\s*(?:[-*+]\s*)?[\U0001F300-\U0001FAFF]", text))
    pattern("emoji_bullets", "List items and headings do not start with emoji", emoji)
    heads = list(re.finditer(r"(?m)^\s*#{1,6}\s+[^\n]+", text))
    colon_heads = [m for m in heads if re.match(r"\s*#{1,6}\s+[^\n:]+:", m.group(0))]
    pattern("headings_colon", "Headings do not overuse colon forms", colon_heads if len(heads) >= 4 and len(colon_heads) > len(heads) / 2 else [])
    curly = list(re.finditer("[" + chr(0x2018) + chr(0x2019) + chr(0x201c) + chr(0x201d) + "]", text))
    rep.info("curly_quotes", "Curly quote characters found" if curly else "No curly quote characters found", "; ".join(_examples(text, curly)))
    density = (hits_total * 1000.0 / len(words)) if words else 0.0
    rep.fact("tells_total", hits_total)
    rep.fact("density", density)
    rep.fact("avg_sentence_len", (sum(lens) / float(len(lens))) if lens else 0)
    rep.fact("sd_sentence_len", sd)
    limit = float(opts.get("max_density", 8.0))
    if opts.get("strict", False):
        rep.ok("density", "Machine-writing signal density is at most %.1f per 1000 words" % limit, density <= limit, "Density: %.2f" % density)
    else:
        rep.soft("density", "Machine-writing signal density is at most %.1f per 1000 words" % limit, density <= limit, "Density: %.2f" % density)
    return rep
