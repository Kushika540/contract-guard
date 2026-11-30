"""Ask questions about one contract, in simple words, using a free local model (Ollama).

How it works:
  1. The contract is split into clauses (same splitter as the analysis).
  2. For each question, TF-IDF finds the few clauses that best match it.
  3. Only those clauses + our own findings/facts go to the local model, with strict rules:
     answer only from them, in very simple words, say so when the contract does not cover it.
  4. If Ollama is not running, we fall back to showing the best-matching clauses.
Nothing leaves the computer.
"""
import json
import re

import requests
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

from .parsing.segmenter import segment
from .plain import plain_for, summary as plain_summary

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen2.5:7b"  # change to qwen2.5:7b only if you have pulled it

# Everyday words people use -> the words contracts use. Added to the question before searching.
LAY = {
    r"\b(pay|paid|payment|price|cost|fee|fees|money|charge)\b": "payment fees invoice price compensation",
    r"\b(end|ends|cancel|quit|leave|stop|exit|terminate)\b": "terminate termination notice expiry",
    r"\b(sue|lawsuit|court|dispute|disagree|fight)\b": "dispute jurisdiction arbitration court governing law",
    r"\b(secret|private|privacy|confidential)\b": "confidential information disclosure",
    r"\b(law|country|state)\b": "governing law jurisdiction",
    r"\b(renew|renews|renewal|automatic)\b": "renewal renew term notice",
    r"\b(liable|liability|responsible|damages|loss|compensat\w*)\b": "liability indemnify damages limitation",
    r"\b(own|owner|ownership|rights|copyright|ideas)\b": "intellectual property ownership license",
    r"\b(late|deadline|due|when|date)\b": "date term due days",
    r"\b(insurance|insured)\b": "insurance coverage",
    r"\b(compete|competitor|competition|hire|poach)\b": "non-compete non-solicitation",
    r"\b(transfer|hand over|assign)\b": "assignment assign consent",
}

SYSTEM = (
    "You explain contracts to a person with no legal knowledge.\n"
    "RULES:\n"
    "- Use very simple everyday words and short sentences, like talking to a teenager.\n"
    "- Answer ONLY from the CONTRACT EXCERPTS and ANALYSIS below. Never add anything that is not written there.\n"
    "- The contract calls the sides by name (for example CONSULTANT and COMMISSION). "
    "The reader could be either side, so say what EACH side is allowed to do, using those names.\n"
    "- Give the answer if the excerpts say anything related, even partly. Say what they do say, "
    "and say plainly what they do not say.\n"
    "- Only if the excerpts have nothing related at all, reply exactly: "
    "\"I can't find that in this contract.\"\n"
    "- Do not contradict yourself. Never say you cannot find something after you have answered it.\n"
    "- Keep it to 5 sentences or fewer unless asked for more.\n"
    "- When you use an excerpt, mention its number like [3].\n"
    "- Do not give legal advice. If something is serious, say a lawyer should check it."
)
ABOUT_SYSTEM = (
    "You read the start of a contract and tell a person with no legal knowledge what it is about.\n"
    "Write at most 3 short sentences in very simple words covering: what kind of contract it is, "
    "who the two sides are (use the names written in the text), what one side does or provides for the other, "
    "and the length or the amount ONLY if clearly written.\n"
    "Use only the text given. If something is not stated, leave it out. Never guess."
    "A blank like ____ means a name was left empty: say the name is left blank. "
    "The two sides are the organisations that sign, never a room, hall or place.\n"
)
def _window(text, query, width=900):
    """The most relevant sentences of a long clause, kept in their original order."""
    if len(text) <= width:
        return text
    words = set(re.findall(r"[a-z]{4,}", query.lower()))
    sents = re.split(r"(?<=[.;:])\s+", text)
    scored = sorted(range(len(sents)), key=lambda i: -len(words & set(re.findall(r"[a-z]{4,}", sents[i].lower()))))
    keep, total = set(), 0
    for i in scored:
        if total + len(sents[i]) > width:
            continue
        keep.add(i)
        total += len(sents[i]) + 1
    return " ".join(sents[i] for i in sorted(keep))

def _expand(q):
    extra = [add for pat, add in LAY.items() if re.search(pat, q, re.I)]
    return q + " " + " ".join(extra)


def _why(e):
    """A precise reason when the local model cannot answer."""
    code = getattr(getattr(e, "response", None), "status_code", None)
    if code == 404:
        return f"The model '{MODEL}' is not installed (run: ollama pull {MODEL})."
    if isinstance(e, requests.exceptions.ConnectionError):
        return "The local AI helper (Ollama) is not running."
    return f"The local AI helper returned an error ({e.__class__.__name__})."


class ContractChat:
    def __init__(self, text, result):
        self.result = result
        self.clauses = [c for c in segment(text) if len(c["text"].strip()) > 40]
        self.vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
        self.matrix = self.vec.fit_transform([c["text"] for c in self.clauses]) if self.clauses else None

    # ---- search
    def retrieve(self, question, k=5):
        if self.matrix is None:
            return []
        q = self.vec.transform([_expand(question)])
        scores = linear_kernel(q, self.matrix).ravel()
        order = scores.argsort()[::-1][:k]
        return [dict(n=int(i) + 1, score=float(scores[i]),
                     text=_window(self.clauses[i]["text"].strip(), _expand(question)))
                for i in order if scores[i] > 0.02]

    # ---- context built from our own analysis
    def analysis_notes(self):
        r = self.result
        lines = []
        for f in r.get("facts", []):
            lines.append(f"- Fact ({f['kind']}): {f.get('text') or f['value']}")
        for f in r["findings"]:
            if f["status"] != "pass":
                lines.append(f"- Problem found: {plain_for(f)['problem']}")
        lines.append(f"- Risk score: {r['risk']['score']:.0f}/100 ({r['risk']['level']})")
        return "\n".join(lines)

    def build_messages(self, question, hits, history=()):
        excerpts = "\n\n".join(f"[{h['n']}] {h['text'][:1100]}" for h in hits) or "(none found)"
        context = f"CONTRACT EXCERPTS:\n{excerpts}\n\nANALYSIS:\n{self.analysis_notes()}"
        msgs = [{"role": "system", "content": SYSTEM + "\n\n" + context}]
        for m in list(history)[-4:]:
            msgs.append({"role": m["role"], "content": m["content"]})
        msgs.append({"role": "user", "content": question})
        return msgs


    # ---- exact answers from what the pipeline already extracted (no model, cannot be wrong)
    def _fact(self, kind):
        return next((f for f in self.result.get("facts", []) if f["kind"] == kind), None)

    def _ev(self, f):
        return [dict(n=0, score=1.0, text=f["evidence"])] if f and f.get("evidence") else []

    def fast_answer(self, q):
        ql = q.lower()
        r = self.result
        if re.search(r"(which|what|whose).{0,25}(law|country|jurisdiction)|governing law|which state", ql):
            f = self._fact("governing_law")
            if f:
                return self._ev(f), (f"The contract says the laws of **{f['value']}** apply. "
                                     "That decides which rules are used if the two sides ever disagree.")
            return [], "I could not find a clear statement of which law applies. That is worth fixing before signing."
        if re.search(r"how long.*(contract|last|term|agreement)|duration|length of (the )?(contract|agreement|term)|when does.*(end|expire)", ql):
            f = self._fact("term_length")
            if f:
                return self._ev(f), f"The contract lasts **{f.get('text') or f['value']}**."
            return [], "I could not find a clear length for the contract, so it is unclear when it ends."
        if re.search(r"renew|automatic", ql):
            a, n = self._fact("auto_renewal"), self._fact("renewal_notice")
            if a:
                extra = (f" To stop it, you must give notice **{n.get('text') or str(n['value']) + ' days'}** before the end."
                         if n else " I could not find how much notice you must give to stop it, so check this carefully.")
                return self._ev(n or a), "Yes. The contract renews **by itself** unless someone stops it." + extra
            return [], "I did not find any wording that makes the contract renew by itself."
        if re.search(r"risk score|how risky|is it safe|should i sign|overall", ql):
            k = r["risk"]
            from .plain import LEVEL
            return [], (f"The risk score is **{k['score']:.0f} out of 100** ({k['level']}). "
                        f"{LEVEL.get(str(k['level']).lower(), '')} This is a screening aid, not legal advice.")
        if re.search(r"(what|which).{0,30}(problem|issue|wrong|missing|watch out|red flag|worry)|biggest risk", ql):
            bad = [plain_for(f)["problem"] for f in r["findings"] if f["status"] != "pass"]
            if not bad:
                return [], "None of our checks found a problem."
            return [], "Here is what needs attention:\n\n" + "\n".join(f"- {b}" for b in bad[:6])
        return None

    # ---- model call
    def stream(self, messages):
        with requests.post(OLLAMA_URL, json={"model": MODEL, "stream": True, "messages": messages,
                                             "options": {"temperature": 0, "num_ctx": 4096}},
                           stream=True, timeout=600) as r:
            r.raise_for_status()
            for line in r.iter_lines():
                if line:
                    piece = json.loads(line).get("message", {}).get("content", "")
                    if piece:
                        yield piece

    def ask(self, question, history=()):
        """Returns (hits, generator of text pieces)."""
        quick = self.fast_answer(question)
        if quick:
            return quick[0], iter([quick[1]])
        hits = self.retrieve(question)
        if not hits:
            return hits, iter(["I can't find that in this contract."])
        msgs = self.build_messages(question, hits, history)
        return hits, self._safe_stream(msgs, hits)

    def _safe_stream(self, msgs, hits):
        try:
            yield from self.stream(msgs)
        except requests.exceptions.RequestException as e:
            yield (_why(e) + " Here is the closest part of the contract instead:\n\n"
                   f"> {hits[0]['text'][:700]}")

    def summary_messages(self):
        head = "\n\n".join(f"[{i + 1}] {c['text'].strip()[:500]}" for i, c in enumerate(self.clauses[:6]))
        context = f"CONTRACT EXCERPTS (the opening parts):\n{head}\n\nANALYSIS:\n{self.analysis_notes()}"
        task = ("Summarise this contract in 5 short bullet points a non-expert can follow: what kind of "
                "contract it is, how long it lasts, which law applies, and the main things to watch out for.")
        return [{"role": "system", "content": SYSTEM + "\n\n" + context},
                {"role": "user", "content": task}]

    def summary(self):
        try:
            yield from self.stream(self.summary_messages())
        except requests.exceptions.RequestException as e:
            yield _why(e) + " Here is the built-in summary instead:\n\n" + plain_summary(self.result)

    
    def about(self):
        """2-3 plain sentences on what THIS contract is about. Empty string if the model is unavailable."""
        parts = [c["text"].strip()[:900] for c in self.clauses[:3]]
        parts += [h["text"][:600] for h in self.retrieve("scope of work services purpose of this agreement", k=2)]
        try:
            r = requests.post(OLLAMA_URL, json={
                "model": MODEL, "stream": False, "options": {"temperature": 0, "num_ctx": 4096},
                "messages": [{"role": "system", "content": ABOUT_SYSTEM},
                             {"role": "user", "content": "\n\n".join(parts)}]}, timeout=180)
            r.raise_for_status()
            return r.json()["message"]["content"].strip()
        except Exception:
            return ""