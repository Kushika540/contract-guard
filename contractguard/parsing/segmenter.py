import re

BLANK_LINE = re.compile(r"\n[ \t]*\n")


def segment(text):
    """Split a contract into clauses. Returns a list of dicts."""
    clauses = []
    pos = 0
    for m in BLANK_LINE.finditer(text):
        _add(text, pos, m.start(), clauses)
        pos = m.end()
    _add(text, pos, len(text), clauses)
    return split_long(merge_short(clauses), text)


def _add(text, start, end, clauses):
    raw = text[start:end]
    if raw.strip():
        clauses.append({
            "id": len(clauses),
            "text": " ".join(raw.split()),   # collapse runs of spaces/newlines
            "start": start,                  # position in the ORIGINAL text
            "end": end,
        })
MIN_CLAUSE_CHARS = 60

def merge_short(clauses, min_chars=MIN_CLAUSE_CHARS):
    out = []
    carry = None
    for c in clauses:
        if carry:
            c = {"text": carry["text"] + " " + c["text"],
                 "start": carry["start"], "end": c["end"]}
            carry = None
        if len(c["text"]) < min_chars:
            carry = c          # still too short: hold it for the next one
        else:
            out.append(c)
    if carry:                  # a short piece left at the very end
        if out:
            out[-1] = {"text": out[-1]["text"] + " " + carry["text"],
                       "start": out[-1]["start"], "end": carry["end"]}
        else:
            out.append(carry)
    for i, c in enumerate(out):
        c["id"] = i
    return out
MAX_CLAUSE_CHARS = 1400
# a sentence ends at . ; or :  followed by whitespace, then something that starts a new sentence
SENTENCE_END = re.compile(r'(?<=[.;:])\s+(?=[A-Z(\["\u201c\d])')

def _piece(raw, a, b, base):
    return {"text": " ".join(raw[a:b].split()), "start": base + a, "end": base + b}

def split_long(clauses, text, max_chars=MAX_CLAUSE_CHARS):
    out = []
    for c in clauses:
        if len(c["text"]) <= max_chars:
            out.append(c)
            continue
        base = c["start"]
        raw = text[c["start"]:c["end"]]
        bounds = [m.end() for m in SENTENCE_END.finditer(raw)] + [len(raw)]
        piece_start = 0
        last = 0
        for b in bounds:
            if b - piece_start > max_chars and last > piece_start:
                out.append(_piece(raw, piece_start, last, base))
                piece_start = last
            last = b
        out.append(_piece(raw, piece_start, len(raw), base))
    for i, c in enumerate(out):
        c["id"] = i
    return out