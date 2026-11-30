import re
from contractguard.classification.labeling import load_cuad

CUES = {1: r'(?<!\()limitation\s+of\s+liability(?!\s*\))',
        2: r'in\s+no\s+event\s+shall[^.]{0,120}liab\w*[^.]{0,160}(exceed|damages|aggregate|limited\s+to)'}
texts = [c["text"] for c in load_cuad()]

for n, cue in CUES.items():
    print(f"\n##### cue {n}")
    shown = 0
    for t in texts:
        m = re.search(cue, t, re.I)
        if m and shown < 6:
            print("-", t[m.start(): m.start() + 300].replace("\n", " "), "\n")
            shown += 1
