from types import SimpleNamespace

from .parsing.segmenter import segment
from .classification.model import ClauseModel
from .extraction.facts import extract_facts, detect_contract_types, effective_date
from .extraction.obligations import build_obligations
from .rules.engine import load_rules, run_rules, reliable_labels
from .scoring.risk import score_findings


class Analyzer:
    def __init__(self):
        self.model = ClauseModel()
        self.rules = load_rules()
        self.reliable = reliable_labels()

    def analyze_text(self, text, filename="contract"):
        clauses = segment(text)
        preds = self.model.predict([c["text"] for c in clauses])
        facts = extract_facts(clauses)
        types = detect_contract_types(text)
        ctx = SimpleNamespace(clauses=clauses, preds=preds, facts=facts,
                              reliable=self.reliable, types=types)
        findings = run_rules(self.rules, ctx)

        eff = effective_date(text)
        obligations = build_obligations(facts, eff)

        return {"filename": filename, "types": types, "clauses": len(clauses),
                "effective_date": str(eff) if eff else None,
                "facts": facts, "findings": findings, "obligations": obligations,
                "risk": score_findings(findings)}