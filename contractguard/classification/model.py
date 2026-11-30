import joblib
import numpy as np
from scipy.sparse import hstack


class ClauseModel:
    def __init__(self, path="data/model/clause_model.joblib"):
        d = joblib.load(path)
        self.wvec, self.cvec = d["wvec"], d["cvec"]
        self.labels, self.W, self.b, self.thr = d["labels"], d["W"], d["b"], d["thr"]

    def predict(self, texts):
        """For each text, return {label: confidence} for labels past their threshold."""
        X = hstack([self.wvec.transform(texts), self.cvec.transform(texts)]).tocsr()
        M = X.dot(self.W.T) + self.b
        conf = 1.0 / (1.0 + np.exp(-3.0 * (M - self.thr)))
        out = []
        for i in range(len(texts)):
            out.append({self.labels[j]: round(float(conf[i, j]), 3)
                        for j in range(len(self.labels)) if M[i, j] >= self.thr[j]})
        return out