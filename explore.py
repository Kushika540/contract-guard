import json
from collections import Counter

with open("data/cuad/CUADv1.json", encoding="utf-8") as f:
    cuad = json.load(f)

contracts = cuad["data"]
print("contracts:", len(contracts))

c = contracts[0]
para = c["paragraphs"][0]
print("title:", c["title"])
print("text length:", len(para["context"]))
print("number of questions:", len(para["qas"]))

qa = para["qas"][0]
print(qa["id"])
print(qa["answers"])

# how many contracts have an answer for each clause type?
counts = Counter()
for c in contracts:
    for qa in c["paragraphs"][0]["qas"]:
        if qa["answers"]:
            counts[qa["id"].split("__")[-1]] += 1

for name, n in counts.most_common():
    print(f"{name:40s}{n}")
ans = contracts[0]["paragraphs"][0]["qas"][0]["answers"][0]
text = contracts[0]["paragraphs"][0]["context"]
start = ans["answer_start"]
print(repr(text[start : start + len(ans["text"])]))