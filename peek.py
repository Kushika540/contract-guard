from contractguard.pipeline import Analyzer
from contractguard.parsing.loader import load_bytes

data = open("contract.pdf", "rb").read()
text = load_bytes(data, "contract.pdf")
r = Analyzer().analyze_text(text, "contract.pdf")

print("KEYS:", list(r.keys()))
for k, v in r.items():
    size = len(v) if hasattr(v, "__len__") else ""
    print(k, "|", type(v).__name__, "|", size)

c = r["clauses"]
print("\nFIRST CLAUSE:", c[0] if isinstance(c, list) and c else c)
print("\nFIRST FINDING:", r["findings"][0] if r["findings"] else None)