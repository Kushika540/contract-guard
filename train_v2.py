import random
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.metrics import f1_score
from contractguard.parsing.segmenter import segment
from contractguard.classification.labeling import load_cuad, label_clauses

# 1. Build rows: one per clause, remembering which contract it came from
contracts = load_cuad()
rows = []   # (contract_index, text, label_set)
for ci, c in enumerate(contracts):
    clauses = segment(c["text"])
    labels, _ = label_clauses(clauses, c["spans"])
    for cl, ls in zip(clauses, labels):
        rows.append((ci, cl["text"], ls))

LABELS = sorted({l for _, _, ls in rows for l in ls})

# 2. Split BY CONTRACT
idx = list(range(len(contracts)))
random.Random(42).shuffle(idx)
n = len(idx)
train_c = set(idx[: int(0.70 * n)])
val_c = set(idx[int(0.70 * n): int(0.85 * n)])
test_c = set(idx[int(0.85 * n):])

def subset(cset):
    r = [x for x in rows if x[0] in cset]
    texts = [x[1] for x in r]
    Y = np.array([[1 if l in x[2] else 0 for l in LABELS] for x in r])
    return texts, Y

Xtr_t, Ytr = subset(train_c)
Xva_t, Yva = subset(val_c)
Xte_t, Yte = subset(test_c)
print("clauses train/val/test:", len(Xtr_t), len(Xva_t), len(Xte_t))

# 3. Features: fit on TRAIN only
from scipy.sparse import hstack

wvec = TfidfVectorizer(ngram_range=(1, 3), min_df=2, sublinear_tf=True, max_features=300000)
cvec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=3,
                       sublinear_tf=True, max_features=300000)

Xtr = hstack([wvec.fit_transform(Xtr_t), cvec.fit_transform(Xtr_t)]).tocsr()
Xva = hstack([wvec.transform(Xva_t), cvec.transform(Xva_t)]).tocsr()
Xte = hstack([wvec.transform(Xte_t), cvec.transform(Xte_t)]).tocsr()
print("feature matrix:", Xtr.shape)
# 4. One classifier per label + a per-label threshold tuned on validation
Pte = np.zeros_like(Yte)
report = []
for j, lab in enumerate(LABELS):
    clf = LinearSVC(C=0.5, class_weight="balanced", max_iter=5000)
    clf.fit(Xtr, Ytr[:, j])
    best_thr, best_f1 = 9.0, 0.0
    mva = clf.decision_function(Xva)
    for thr in np.linspace(-1.5, 1.0, 51):
        f = f1_score(Yva[:, j], (mva >= thr).astype(int), zero_division=0)
        if f > best_f1:
            best_f1, best_thr = f, thr
    Pte[:, j] = (clf.decision_function(Xte) >= best_thr).astype(int)
    report.append((lab, int(Ytr[:, j].sum()), int(Yte[:, j].sum()),
                   f1_score(Yte[:, j], Pte[:, j], zero_division=0)))

# 5. Report
print(f"TEST micro-F1: {f1_score(Yte, Pte, average='micro', zero_division=0):.3f}")
print(f"TEST macro-F1: {f1_score(Yte, Pte, average='macro', zero_division=0):.3f}")
print(f"{'label':45s} train  test   F1")
for lab, ntr, nte, f in sorted(report, key=lambda r: -r[3]):
    print(f"{lab:45s} {ntr:5d} {nte:5d}  {f:.2f}")