from contractguard.parsing.segmenter import segment
from contractguard.classification.labeling import load_cuad
from contractguard.extraction.facts import extract_term_facts

contracts = load_cuad()
total = found = correct = extra = with_term = with_auto = 0
misses = []
extras = []
for c in contracts:
    facts = extract_term_facts(segment(c["text"]))
    notices = [f for f in facts if f["kind"] == "renewal_notice"]
    with_term += any(f["kind"] == "term_length" for f in facts)
    with_auto += any(f["kind"] == "auto_renewal" for f in facts)
    spans = [c["text"][s:e] for lab, s, e in c["spans"] if lab == "Notice Period To Terminate Renewal"]
    if spans:
        total += 1
        found += bool(notices)
        blob = " ".join(" ".join(spans).lower().split())
        if any(" ".join(f["text"].lower().split()) in blob for f in notices):
            correct += 1
        else:
            misses.append((spans[0][:220], [f["text"] for f in notices]))
    elif notices:
        extra += 1
        extras.append(notices[0]["evidence"][:200])

print(f"contracts with a labeled renewal-notice clause: {total}")
print(f"we found a notice window: {found}   duration matches the annotation: {correct}")
print(f"notice found where CUAD has no label: {extra}")
print(f"contracts with term_length: {with_term}   with auto_renewal: {with_auto}")
print("--- first 5 misses (annotation, what we extracted)")
for m in misses[:5]:
    print(" ", m)
print("--- first 5 'extras' (notice found, no CUAD label)")
for e in extras[:5]:
    print(" ", e)