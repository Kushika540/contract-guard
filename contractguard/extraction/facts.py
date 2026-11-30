import re
import datetime as dt
# ---- durations: "thirty (30) days", "ten (10) years", "twelve months", "60 days"
_ONES = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
         "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
         "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
WORDS = {w: i + 1 for i, w in enumerate(_ONES)}
WORDS.update(_TENS)
for _t, _tv in _TENS.items():
    for _i, _o in enumerate(_ONES[:9]):
        WORDS[f"{_t}-{_o}"] = _tv + _i + 1
        WORDS[f"{_t} {_o}"] = _tv + _i + 1
WORDS.update({"one hundred": 100, "one hundred twenty": 120, "one hundred eighty": 180})
UNIT_DAYS = {"day": 1, "week": 7, "month": 30, "year": 365}

_words = "|".join(sorted(map(re.escape, WORDS), key=len, reverse=True))
DURATION = re.compile(
    rf"\b(?:(?P<word>{_words})\s*(?:\(\s*(?P<d1>\d+)\s*\))?"
    rf"|(?!(?:first|second|third|\w+th)\b)(?P<w1>[A-Za-z]+)\s*\(\s*(?P<d3>\d+)\s*\)"
    rf"|(?P<d2>\d+))"
    r"\s*(?:business\s+|calendar\s+)?(?P<unit>day|week|month|year)s?\b",
    re.I,
)


def find_durations(text):
    out = []
    for m in DURATION.finditer(text):
        n = int(m.group("d1") or m.group("d3") or m.group("d2") or WORDS[m.group("word").lower()])
        unit = m.group("unit").lower()
        out.append({"n": n, "unit": unit, "days": n * UNIT_DAYS[unit],
                    "start": m.start(), "end": m.end(), "text": m.group(0)})
    return out

# ---- governing law
_JUR = r"(?P<j>[A-Z][\w&'-]*(?:\s+(?:of\s+|and\s+)?[A-Z][\w&'-]*){0,3})"

# "governed / construed / interpreted / enforced ... laws ... of [the State of] X"
GOV_A = re.compile(
    r"(?i:\b(?:governed|construed|interpreted|enforced)\b[^.]{0,200}?\blaws?\b[^.]{0,40}?\bof\s+(?:the\s+)?"
    r"(?:(?:state|commonwealth|province|republic|kingdom)\s+of\s+)?)" + _JUR
)
# "governed by English law"
GOV_B = re.compile(
    r"(?i:\bgoverned\s+(?:by|under)\s+(?:the\s+)?)"
    r"(?P<j>[A-Z][\w&'-]*(?:\s+(?:and\s+)?[A-Z][\w&'-]*){0,2})(?i:\s+law\b)"
)


def governing_laws(text):
    """All distinct jurisdictions named as governing law, in order of appearance."""
    seen = []
    for rx in (GOV_A, GOV_B):
        for m in rx.finditer(text):
            j = m.group("j").strip()
            if j not in seen:
                seen.append(j)
    return seen


def governing_law(text):
    g = governing_laws(text)
    return g[0] if g else None
# ---- term, renewal, notice
AUTO_RENEW = re.compile(
    r"(?i)auto-?\s?renew|automatically\s+(?:be\s+)?(?:renew|extend)|renew(?:s|ed)?\s+automatically"
    r"|successive\s+(?:\w+[\s-]+){0,3}terms?")
NOTICE_CUE = re.compile(r"(?i)\bnotice\b|\bnotif")
NONRENEW_STRICT = re.compile(r"(?i)non-?renew|not\s+to\s+renew|not\s+renew")
NONRENEW_WEAK = re.compile(
    r"(?i)prior\s+to\s+(?:the\s+)?(?:end|expiration|expiry|renewal)"
    r"|before\s+(?:the\s+)?(?:end|expiration|expiry|renewal)"
    r"|unless\b[^.]{0,100}\b(?:terminat|notice|notif)")
TERM_CUE = re.compile(
    r"(?i)initial\s+term|term\s+of\s+this\s+(?:agreement|contract)"
    r"|this\s+(?:agreement|contract)\s+(?:shall|will)\s+(?:commence|remain\s+in\s+(?:full\s+)?(?:force|effect)|continue)"
    r"|(?:agreement|contract)\s+(?:is|shall\s+be)\s+(?:valid|effective)\s+for")
TERM_EXCLUDE = re.compile(
    r"(?i)warrant|confidential|survive|insurance|coverage|premium|policy"
    r"|(?:after|following|upon)\s+(?:the\s+)?(?:termination|expiration|expiry)")
TERMINATE_CUE = re.compile(r"(?i)\bterminat")
RENEW_CTX = re.compile(
    r"(?i)\brenew|\bcontinue\b|initial\s+term|(?:following|after)\s+the\s+(?:initial|first)\s+term"
    r"|thereafter|until\s+terminated|month[\s-]to[\s-]month")


def _sentences(text):
    return [s for s in re.split(r'(?<=[.;])\s+(?=[A-Z(\d"])', text) if s.strip()]


def _term_like(sentence, end):
    """True if the duration is followed by 'term(s)' / 'period(s)'."""
    return bool(re.match(r"\s*(?:renewal\s+)?(?:terms?|periods?)\b", sentence[end:end + 30], re.I))


def extract_term_facts(clauses):
    facts = []
    for c in clauses:
        for s in _sentences(c["text"]):
            ev = s[:300]
            if AUTO_RENEW.search(s):
                facts.append({"kind": "auto_renewal", "value": True,
                              "clause_id": c["id"], "evidence": ev})
            term_pos = None
            m = TERM_CUE.search(s)
            if m and not TERM_EXCLUDE.search(s):
                ds = find_durations(s[m.start():])
                if ds:
                    term_pos = m.start() + ds[0]["start"]
                    facts.append({"kind": "term_length", "value": ds[0]["days"], "text": ds[0]["text"],
                                  "n": ds[0]["n"], "unit": ds[0]["unit"],
                                  "clause_id": c["id"], "evidence": ev})
            nm = NOTICE_CUE.search(s)
            if nm and (NONRENEW_STRICT.search(s)
                       or (RENEW_CTX.search(s) and (NONRENEW_WEAK.search(s) or TERMINATE_CUE.search(s)))):
                cands = [d for d in find_durations(s)
                         if not _term_like(s, d["end"]) and d["start"] != term_pos]
                if cands:
                    d = min(cands, key=lambda d: abs(d["start"] - nm.start()))
                    facts.append({"kind": "renewal_notice", "value": d["days"], "text": d["text"],
                                  "n": d["n"], "unit": d["unit"],
                                  "clause_id": c["id"], "evidence": ev})
    return facts
def extract_facts(clauses):
    facts = extract_term_facts(clauses)
    for c in clauses:
        for j in governing_laws(c["text"]):
            sent = next((s for s in _sentences(c["text"])
                         if j in s and re.search(r"(?i)\blaws?\b", s)), c["text"])
            facts.append({"kind": "governing_law", "value": j,
                          "clause_id": c["id"], "evidence": sent[:300]})
    return facts
AMEND_CUES = re.compile(
    r"(?im)^\W*(?:(?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|\d+(?:st|nd|rd|th))\s+)?"
    r"(?:amendment|addendum|supplemental\s+agreement)\b"
    r"|\(\s*(?:this|the)\s+[\"“”']?(?:amendment|addendum)[\"“”']?\s*\)"
    r"|\b(?:first|second|third|fourth|fifth|sixth|\d+(?:st|nd|rd|th))\s+amendment\b"
    r"|\bamendment\s+(?:no\.?|number|#|n°)\s*\d"
    r"|\b(?:this|the)\s+(?:\w+\s+)?(?:amendment|addendum)\s+(?:is|to|shall|dated)\b"
)

# Types that change WHICH rules run are judged on the title zone (first 300 chars).
TITLE_TYPES = {
    "nda": r"non-?disclosure|confidentiality\s+(?:agreement|undertaking)|\bnda\b",
    "employment": (r"employment\s+(?:agreement|contract)|contract\s+of\s+employment|terms\s+of\s+employment"
                   r"|offer\s+(?:letter|of\s+employment)|appointment\s+letter|letter\s+of\s+(?:appointment|employment)"
                   r"|\bemployer\b[^.]{0,80}\bemployee\b"),
    "lease": r"(?:lease|rental|tenancy)\s+(?:agreement|contract)|\bthis\s+lease\b|\blandlord\b|\btenant\b|\blessor\b|\blessee\b",
}

# Commercial sub-types: judged on the first 600 chars; they mostly change the label.
TYPE_CUES = {
    "saas": r"software\s+as\s+a\s+service|\bsaas\b|subscription",
    "hosting": r"hosting",
    "distribution": r"distribut(?:or|ion)|reseller|remarketing",
    "license": r"licen[sc](?:e|ing)\s+agreement|licen[sc]e",
    "services": r"services?\s+agreement|consulting|statement\s+of\s+work|outsourcing|servicing",
    "supply": r"\bsupply\b|purchase\s+agreement|manufactur",
    "jv": r"joint\s+venture",
    "alliance": r"strategic\s+alliance|cooperation\s+agreement|collaboration\s+agreement",
    "sponsorship": r"sponsorship|endorsement|promotion\s+agreement",
    "franchise": r"franchis",
    "agency": r"agency\s+agreement|sales\s+agent",
    "maintenance": r"maintenance|support\s+agreement",
    "development": r"development\s+agreement|co-?development",
}


def _base_types(text):
    if AMEND_CUES.search(text[:300]):
        return ["amendment"]
    title, head = text[:300], text[:600]
    found = [t for t, rx in TITLE_TYPES.items() if re.search(rx, title, re.I)]
    if found:
        return found
    found = [t for t, rx in TYPE_CUES.items() if re.search(rx, head, re.I)]
    return found or ["general"]
INDIA_CUES = [
    r"indian\s+contract\s+act", r"arbitration\s+and\s+conciliation\s+act", r"laws?\s+of\s+india",
    r"\bGST\b|goods\s+and\s+services\s+tax", r"stamp\s+(?:duty|paper)", r"₹|\bINR\b|\bRs\.?\s*\d",
    r"courts?\s+(?:at|in|of)\s+(?:mumbai|delhi|new\s+delhi|bengaluru|bangalore|chennai|hyderabad|kolkata|pune)",
    r"laws?\s+(?:in\s+force\s+)?(?:of|in)\s+india",
]

def is_indian(text):
    return sum(bool(re.search(p, text, re.I)) for p in INDIA_CUES) >= 2

def detect_contract_types(text):
    types = _base_types(text)
    return types + ["india"] if is_indian(text) else types

_MON = (r"(?P<mon>January|February|March|April|May|June|July|August|September|October|November|December"
        r"|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept|Sep|Oct|Nov|Dec)\.?")
DATE_MDY = re.compile(_MON + r"\s+(?P<d>\d{1,2})(?:st|nd|rd|th)?\s*,?\s+(?P<y>\d{4})", re.I)
DATE_DMY = re.compile(r"(?P<d>\d{1,2})(?:st|nd|rd|th)?\s+(?:day\s+of\s+)?" + _MON + r"\s*,?\s+(?P<y>\d{4})", re.I)
_MONTH_ABBR = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
def find_dates(text):
    out = []
    for rx in (DATE_MDY, DATE_DMY):
        for m in rx.finditer(text):
            month = _MONTH_ABBR.index(m.group("mon")[:3].lower()) + 1
            try:
                d = dt.date(int(m.group("y")), month, int(m.group("d")))
            except ValueError:
                continue
            out.append({"date": d, "start": m.start(), "end": m.end(), "text": m.group(0)})
    return sorted(out, key=lambda x: x["start"])


COMMENCE = re.compile(r"(?i)(?:term|agreement)\b[^.]{0,100}?\bcommenc\w*\s+(?:on|upon|as\s+of)\s+")


def effective_date(text):
    m = COMMENCE.search(text)
    if m:
        ds = find_dates(text[m.end(): m.end() + 40])
        if ds and ds[0]["start"] < 5:
            return ds[0]["date"]
    head = text[:2500]
    dates = find_dates(head)
    if not dates:
        return None
    m = re.search(r"(?i)effective\s+(?:as\s+of|date|on)", head)
    if m:
        for d in dates:
            if d["start"] >= m.start() and d["start"] - m.end() <= 150:
                return d["date"]
    return dates[0]["date"]