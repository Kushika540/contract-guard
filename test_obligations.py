from contractguard.parsing.segmenter import segment
from contractguard.classification.labeling import load_cuad
from contractguard.extraction.facts import extract_facts, effective_date
from contractguard.extraction.obligations import build_obligations

term_n = notice_n = 0
examples = []
for c in load_cuad():
    facts = extract_facts(segment(c["text"]))
    eff = effective_date(c["text"])
    obs = build_obligations(facts, eff)
    if obs:
        term_n += 1
    if len(obs) > 1:
        notice_n += 1
        if len(examples) < 4:
            examples.append((c["title"][:40], str(eff), obs))

print("contracts with a term-end date:", term_n)
print("contracts with a non-renewal notice deadline:", notice_n)
for title, eff, obs in examples:
    print("\n", title, "| effective:", eff)
    for o in obs:
        print("   ", o["due_date"], "-", o["description"])
        print("      source:", o["source_text"][:160])