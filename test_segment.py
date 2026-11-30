import json
import statistics
from contractguard.parsing.segmenter import segment

with open("data/cuad/CUADv1.json", encoding="utf-8") as f:
    contracts = json.load(f)["data"]

# 1. Look at one contract
text = contracts[0]["paragraphs"][0]["context"]
clauses = segment(text)
print("clauses in contract 0:", len(clauses))
for c in clauses[5:9]:
    print(c["id"], len(c["text"]), c["text"][:100])

# 2. Check the offsets are right
c = clauses[6]
print(" ".join(text[c["start"]:c["end"]].split()) == c["text"])

# 3. Run on all 510 contracts
counts, lengths = [], []
for ct in contracts:
    cl = segment(ct["paragraphs"][0]["context"])
    counts.append(len(cl))
    lengths += [len(x["text"]) for x in cl]

print("clauses per contract: min", min(counts), "max", max(counts),
      "mean", round(statistics.mean(counts)))
print("clause length: median", statistics.median(lengths), "max", max(lengths))
print("clauses over 1500 chars:", sum(1 for n in lengths if n > 1500))
print("clauses under 60 chars:", sum(1 for n in lengths if n < 60))
print("contracts with fewer than 10 clauses:", sum(1 for n in counts if n < 10))
data = json.load(open("data/cuad/CUADv1.json", encoding="utf-8"))["data"]
all_texts = [c["paragraphs"][0]["context"] for c in data]

bad = [(i, len(segment(t))) for i, t in enumerate(all_texts) if len(segment(t)) < 10]
print(len(bad), "bad contracts, first 3:", bad[:3])
i = bad[0][0]
lens = sorted((len(all_texts[i]), i, n) for i, n in bad)
print("shortest:", lens[:3])
print("longest:", lens[-5:])