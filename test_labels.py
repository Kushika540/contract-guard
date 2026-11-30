from collections import Counter
from contractguard.parsing.segmenter import segment
from contractguard.classification.labeling import load_cuad, label_clauses

contracts = load_cuad()
total_spans = uncovered = n_clauses = n_labeled = 0
counts = Counter()
for c in contracts:
    clauses = segment(c["text"])
    labels, unc = label_clauses(clauses, c["spans"])
    total_spans += len(c["spans"])
    uncovered += unc
    n_clauses += len(clauses)
    for ls in labels:
        if ls:
            n_labeled += 1
        counts.update(ls)

print("contracts:", len(contracts))
print("spans:", total_spans, "| uncovered:", uncovered,
      f"| coverage {100 * (1 - uncovered / total_spans):.1f}%")
print("clauses:", n_clauses, "| with at least one label:", n_labeled)
print("labels used:", len(counts))
for lab, n in counts.most_common(5):
    print(" most common:", lab, n)
for lab, n in sorted(counts.items(), key=lambda x: x[1])[:5]:
    print(" rarest:", lab, n)