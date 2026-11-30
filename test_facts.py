from contractguard.classification.labeling import load_cuad
from contractguard.extraction.facts import governing_laws, find_durations

print([d["days"] for d in find_durations(
    "within thirty (30) days, a ten (10) year term, and 60 days notice")])   # expect [30, 3650, 60]

contracts = load_cuad()

total = found = correct = multi = 0
misses, wrong = [], []
for c in contracts:
    spans = [c["text"][s:e] for lab, s, e in c["spans"] if lab == "Governing Law"]
    if not spans:
        continue
    total += 1
    gs = governing_laws(c["text"])
    if not gs:
        misses.append(spans[0][:200])
        continue
    found += 1
    if len(gs) > 1:
        multi += 1
    if any(g.lower() in " ".join(spans).lower() for g in gs):
        correct += 1
    else:
        wrong.append((gs, spans[0][:150]))

print(f"contracts with a governing-law clause: {total}")
print(f"found: {found} ({100*found/total:.0f}%)   correct when found: {correct} ({100*correct/max(found,1):.0f}%)")
print(f"contracts naming more than one jurisdiction: {multi}")
print("--- first 5 misses");  [print(" ", m) for m in misses[:5]]
print("--- first 5 wrong");   [print(" ", w) for w in wrong[:5]]