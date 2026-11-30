import re, random
from contractguard.classification.labeling import load_cuad

CUES = [r'\b(may|shall|will|can)\s+not\s+(\w+\s+){0,3}(assign|transfer)',
        r'\bnot\s+be\s+(assigned|transferred)',
        r'\bcannot\s+be\s+(assigned|transferred)',
        r'non-?(assignable|transferable)',
        r'neither\s+party\s+(may|shall)\s+(assign|transfer)',
        r'without\s+(the\s+)?(prior\s+)?(written\s+)?consent[^.]{0,80}\bassign',
        r'\bassign\w*[^.]{0,80}without\s+(the\s+)?(prior\s+)?(written\s+)?consent',
        r'any\s+(attempted\s+)?assignment[^.]{0,60}(void|invalid)',
        r'change\s+of\s+control',
        r'\bno\s+(party|person)\s+(may|shall|will)\s+(\w+\s+){0,2}(assign|transfer)',
        r'\b(assignable|transferable)\b[^.]{0,60}\bonly\b']

texts = [c["text"] for c in load_cuad()]
for i, cue in enumerate(CUES, 1):
    ms = [(t, m) for t in texts if (m := re.search(cue, t, re.I))]
    print(f"\n##### cue {i}: fires in {len(ms)} of {len(texts)} contracts")
    for t, m in random.Random(1).sample(ms, min(2, len(ms))):
        print("-", t[max(0, m.start() - 60): m.start() + 100].replace("\n", " "))
