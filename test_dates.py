import json
from contractguard.extraction.facts import find_dates, effective_date

data = json.load(open("data/cuad/CUADv1.json", encoding="utf-8"))["data"]
n = found = ok = 0
wrong = []
for item in data:
    para = item["paragraphs"][0]
    ann = []
    for qa in para["qas"]:
        if qa["id"].split("__")[1] in ("Effective Date", "Agreement Date"):
            for a in qa["answers"]:
                ds = find_dates(a["text"])
                if ds:
                    ann.append(ds[0]["date"])
    if not ann:
        continue
    n += 1
    got = effective_date(para["context"])
    if got:
        found += 1
        if got in ann:
            ok += 1
        else:
            wrong.append((str(got), [str(a) for a in ann[:2]], item["title"][:35]))

print(f"contracts with a parseable annotated date: {n}")
print(f"we extracted a date: {found}   matches an annotated date: {ok} ({100*ok/max(found,1):.0f}% of found)")
print("--- first 8 wrong (ours, annotated, title)")
for w in wrong[:8]:
    print(" ", w)