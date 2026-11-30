import re
from contractguard.classification.labeling import load_cuad

CUES = [r'(?<!\()limitation\s+of\s+liability(?!\s*\))',
        r'in\s+no\s+event\s+shall[^.]{0,120}liab\w*[^.]{0,160}(exceed|damages|aggregate|limited\s+to)',
        r'liab\w*[^.]{0,80}(shall|will)\s+not\s+exceed',
        r'aggregate\s+liability',
        r'non-?recourse',
        r'limited[\s-]recourse',
        r'liab\w*[^.]{0,120}\blimited\s+to\b']

texts = [c["text"] for c in load_cuad()]
print("contracts loaded:", len(texts))

for i, cue in enumerate(CUES, 1):
    matches = [m for t in texts if (m := re.search(cue, t, re.I))]
    print(f"cue {i}: fires in {len(matches)} of {len(texts)} contracts")
    if matches:
        print("    example:", matches[0].group(0)[:150].replace("\n", " "))
