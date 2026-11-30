from collections import Counter
from contractguard.classification.labeling import load_cuad
from contractguard.extraction.facts import detect_contract_types

contracts = load_cuad()
counts = Counter()
general = []
for c in contracts:
    t = detect_contract_types(c["text"])
    key = t if isinstance(t, str) else ", ".join(sorted(t))
    counts[key] += 1
    if "general" in key:
        general.append(c["title"])

print("types across", len(contracts), "contracts:")
for k, v in counts.most_common():
    print(f"  {v:4d}  {k}")

print()
print("a sample of contracts typed 'general':")
for t in general[:40]:
    print("  ", t)