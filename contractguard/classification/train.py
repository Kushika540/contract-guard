import json
import random
from pathlib import Path

import joblib
import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import f1_score
from sklearn.svm import LinearSVC

from contractguard.parsing.segmenter import segment
from contractguard.classification.labeling import load_cuad, label_clauses

MODEL_DIR = Path("data/model")


def main():
    contracts = load_cuad()
    rows = []
    for ci, c in enumerate(contracts):
        clauses = segment(c["text"])
        labels, _ = label_clauses(clauses, c["spans"])
        for cl, ls in zip(clauses, labels):
            rows.append((ci, cl["text"], ls))
    LABELS = sorted({l for _, _, ls in rows for l in ls})

    idx = list(range(len(contracts)))
    random.Random(42).shuffle(idx)
    n = len(idx)
    parts = {"train": set(idx[: int(0.70 * n)]),
             "val": set(idx[int(0.70 * n): int(0.85 * n)]),
             "test": set(idx[int(0.85 * n):])}

    def subset(cset):
        r = [x for x in rows if x[0] in cset]
        return ([x[1] for x in r],
                np.array([[1 if l in x[2] else 0 for l in LABELS] for x in r]))

    Xtr_t, Ytr = subset(parts["train"])
    Xva_t, Yva = subset(parts["val"])
    Xte_t, Yte = subset(parts["test"])

    wvec = TfidfVectorizer(ngram_range=(1, 3), min_df=2, sublinear_tf=True, max_features=300000)
    cvec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=3,
                           sublinear_tf=True, max_features=300000)
    Xtr = hstack([wvec.fit_transform(Xtr_t), cvec.fit_transform(Xtr_t)]).tocsr()
    Xva = hstack([wvec.transform(Xva_t), cvec.transform(Xva_t)]).tocsr()
    Xte = hstack([wvec.transform(Xte_t), cvec.transform(Xte_t)]).tocsr()

    # train one SVM per label, then fold all weights into one matrix
    W = np.zeros((len(LABELS), Xtr.shape[1]), dtype=np.float32)
    b = np.zeros(len(LABELS), dtype=np.float32)
    for j, lab in enumerate(LABELS):
        clf = LinearSVC(C=0.5, class_weight="balanced", max_iter=5000)
        clf.fit(Xtr, Ytr[:, j])
        W[j] = clf.coef_[0]
        b[j] = clf.intercept_[0]

    Mva = Xva.dot(W.T) + b
    Mte = Xte.dot(W.T) + b

    # per-label thresholds from VALIDATION; unreachable (9.0) if nothing beats F1=0
    thr = np.full(len(LABELS), 9.0, dtype=np.float32)
    for j in range(len(LABELS)):
        best = 0.0
        for t in np.linspace(-1.5, 1.0, 51):
            f = f1_score(Yva[:, j], (Mva[:, j] >= t).astype(int), zero_division=0)
            if f > best:
                best, thr[j] = f, t

    Pva = (Mva >= thr).astype(int)
    Pte = (Mte >= thr).astype(int)
    metrics = {
        "micro_f1_test": float(f1_score(Yte, Pte, average="micro", zero_division=0)),
        "macro_f1_test": float(f1_score(Yte, Pte, average="macro", zero_division=0)),
        "labels": {},
    }
    for j, lab in enumerate(LABELS):
        metrics["labels"][lab] = {
            "train_support": int(Ytr[:, j].sum()),
            "val_support": int(Yva[:, j].sum()),
            "test_support": int(Yte[:, j].sum()),
            "val_f1": float(f1_score(Yva[:, j], Pva[:, j], zero_division=0)),
            "test_f1": float(f1_score(Yte[:, j], Pte[:, j], zero_division=0)),
            "threshold": float(thr[j]),
        }

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump({"wvec": wvec, "cvec": cvec, "labels": LABELS, "W": W, "b": b, "thr": thr},
                MODEL_DIR / "clause_model.joblib", compress=3)
    (MODEL_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print("saved. micro", round(metrics["micro_f1_test"], 3), "macro", round(metrics["macro_f1_test"], 3))


if __name__ == "__main__":
    main()