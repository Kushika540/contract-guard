import re
from contractguard.classification.labeling import load_cuad

t = load_cuad()[0]["text"]
for m in re.finditer(r"[^.]*\bliab[^.]*\.", t, re.I):
    print(" ".join(m.group(0).split())[:300])
    print()