import json

FACT_LABELS = {"Document Name", "Parties", "Agreement Date", "Effective Date"}


def load_cuad(path="data/cuad/CUADv1.json"):
    """Return a list of {title, text, spans}; spans = [(label, start, end), ...]."""
    data = json.load(open(path, encoding="utf-8"))["data"]
    contracts = []
    for item in data:
        para = item["paragraphs"][0]
        spans = []
        for qa in para["qas"]:
            label = qa["id"].split("__")[1]
            if label in FACT_LABELS:
                continue
            for ans in qa["answers"]:
                s = ans["answer_start"]
                spans.append((label, s, s + len(ans["text"])))
        contracts.append({"title": item["title"], "text": para["context"], "spans": spans})
    return contracts


def label_clauses(clauses, spans, min_frac=0.5):
    """Return (labels_per_clause, uncovered_spans).
    labels_per_clause[i] is the set of labels for clauses[i]."""
    labels = [set() for _ in clauses]
    uncovered = 0
    for label, s, e in spans:
        hit = False
        for i, c in enumerate(clauses):
            overlap = min(e, c["end"]) - max(s, c["start"])
            if overlap > 0 and overlap >= min_frac * min(e - s, c["end"] - c["start"]):
                labels[i].add(label)
                hit = True
        if not hit:
            uncovered += 1
    return labels, uncovered