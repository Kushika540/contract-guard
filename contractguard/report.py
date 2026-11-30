from datetime import date
from io import BytesIO
from xml.sax.saxutils import escape

STATUS_ORDER = {"FAIL": 0, "REVIEW": 1, "WARN": 1, "PASS": 2}
SEV_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}
DISCLAIMER = "Automated screening aid. Not legal advice. REVIEW items need human judgement."


def _text(x):
    """Evidence can be a string, a list or a dict, so we normalise it."""
    if x is None:
        return ""
    if isinstance(x, str):
        return x
    if isinstance(x, dict):
        return str(x.get("text") or x.get("clause") or x)
    if isinstance(x, (list, tuple)):
        return _text(x[0]) if x else ""
    return str(x)


def _quote(x, limit=400):
    t = " ".join(_text(x).replace("\u27e6", "").replace("\u27e7", "").split())
    if len(t) > limit:
        t = t[:limit].rstrip() + "..."
    return t


def _fact_rows(facts):
    rows = []
    if isinstance(facts, dict):
        for k, v in facts.items():
            rows.append((str(k), str(v.get("value") if isinstance(v, dict) else v)))
    elif isinstance(facts, (list, tuple)):
        for f in facts:
            if isinstance(f, dict):
                name = f.get("kind") or f.get("fact") or f.get("name") or f.get("key") or ""
                rows.append((str(name), str(f.get("text") or f.get("value"))))
    return rows


def build_model(r):
    """One plain structure that every output format is drawn from."""
    risk = r["risk"]
    types = r.get("types") or []
    if isinstance(types, str):
        types = [types]
    findings = [dict(f, status=str(f["status"]).upper()) for f in r["findings"]]
    issues = [f for f in findings if f["status"] != "PASS"]
    issues.sort(key=lambda f: (STATUS_ORDER.get(f["status"], 1),
                               SEV_ORDER.get(str(f["severity"]).lower(), 9)))
    obs = []
    for o in r.get("obligations") or []:
        if isinstance(o, dict) and "due_date" in o:
            obs.append(f"{o['due_date']}: {o.get('description', '')}")
        elif isinstance(o, dict):
            obs.append(", ".join(f"{k}: {v}" for k, v in o.items() if k != "evidence"))
        else:
            obs.append(str(o))
    return {
        "filename": r["filename"],
        "date": date.today().isoformat(),
        "summary": [
            ("Risk score", f"{round(risk['score'])} / 100 ({risk['level']})"),
            ("Checks passed", f"{risk['checks_passed']} of {risk['checks_total']}"),
            ("Contract type", ", ".join(types) or "unknown"),
        ],
        "issues": [
            {
                "status": f["status"],
                "severity": str(f["severity"]).upper(),
                "rule_id": f["rule_id"],
                "title": f["title"],
                "message": ("Issue: " if f["status"] == "FAIL" else "Needs review: ") + f["message"],
                "evidence": _quote(f.get("evidence")),
                "fix": f.get("remediation") or "",
            }
            for f in issues
        ],
        "facts": _fact_rows(r.get("facts")),
        "obligations": obs,
        "passed": [f"{f['rule_id']}  {f['title']}" for f in findings if f["status"] == "PASS"],
    }


def _issue_heading(i):
    return f"{i['rule_id']} | {i['severity']} | {i['title']}"

# ---------- Markdown ----------
def render_markdown(r):
    m = build_model(r)
    L = [f"# Contract analysis report: {m['filename']}", "",
         f"Generated on {m['date']} by ContractGuard", "", "## Summary", ""]
    L += [f"- **{k}:** {v}" for k, v in m["summary"]]
    L += ["", f"## Issues found ({len(m['issues'])})", ""]
    if not m["issues"]:
        L += ["No issues were found by the current rule set.", ""]
    for i in m["issues"]:
        L += [f"### {_issue_heading(i)}", "", i["message"], ""]
        if i["evidence"]:
            L += [f"> {i['evidence']}", ""]
        if i["fix"]:
            L += [f"**Suggested fix:** {i['fix']}", ""]
    L += ["## Extracted facts", ""]
    L += [f"- **{k}:** {v}" for k, v in m["facts"]] or ["No key facts were extracted."]
    L += ["", "## Key dates and obligations", ""]
    L += [f"- {o}" for o in m["obligations"]] or [
        "No dated obligations were found (needs an effective date and a stated term)."]
    L += ["", "## Passed checks", ""]
    L += [f"- {p}" for p in m["passed"]] or ["None."]
    L += ["", "---", f"*{DISCLAIMER}*"]
    return "\n".join(L)


# ---------- Word ----------
def render_docx(r):
    from docx import Document
    m = build_model(r)
    doc = Document()
    doc.add_heading(f"Contract analysis report: {m['filename']}", level=0)
    doc.add_paragraph(f"Generated on {m['date']} by ContractGuard")
    doc.add_heading("Summary", level=1)
    for k, v in m["summary"]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(f"{k}: ").bold = True
        p.add_run(v)
    doc.add_heading(f"Issues found ({len(m['issues'])})", level=1)
    if not m["issues"]:
        doc.add_paragraph("No issues were found by the current rule set.")
    for i in m["issues"]:
        doc.add_heading(_issue_heading(i), level=2)
        doc.add_paragraph(i["message"])
        if i["evidence"]:
            doc.add_paragraph(i["evidence"], style="Quote")
        if i["fix"]:
            p = doc.add_paragraph()
            p.add_run("Suggested fix: ").bold = True
            p.add_run(i["fix"])
    doc.add_heading("Extracted facts", level=1)
    if m["facts"]:
        for k, v in m["facts"]:
            p = doc.add_paragraph(style="List Bullet")
            p.add_run(f"{k}: ").bold = True
            p.add_run(v)
    else:
        doc.add_paragraph("No key facts were extracted.")
    doc.add_heading("Key dates and obligations", level=1)
    if m["obligations"]:
        for o in m["obligations"]:
            doc.add_paragraph(o, style="List Bullet")
    else:
        doc.add_paragraph("No dated obligations were found (needs an effective date and a stated term).")
    doc.add_heading("Passed checks", level=1)
    if m["passed"]:
        for p_ in m["passed"]:
            doc.add_paragraph(p_, style="List Bullet")
    else:
        doc.add_paragraph("None.")
    note = doc.add_paragraph()
    note.add_run(DISCLAIMER).italic = True
    buf = BytesIO()
    doc.save(buf)
    return buf.getvalue()


# ---------- PDF ----------
def _pdf_safe(s):
    """The built-in PDF fonts cover Western characters; swap anything else for '?'."""
    return escape(str(s).encode("cp1252", "replace").decode("cp1252"))


def render_pdf(r):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    m = build_model(r)
    ss = getSampleStyleSheet()
    body = ss["BodyText"]
    quote = ParagraphStyle("quote", parent=body, leftIndent=14, fontName="Helvetica-Oblique",
                           textColor="#444444")
    bullet = ParagraphStyle("bul", parent=body, leftIndent=14, bulletIndent=2)

    def P(text, style=body):
        return Paragraph(_pdf_safe(text), style)

    def B(label, value):
        return Paragraph(f"<b>{_pdf_safe(label)}:</b> {_pdf_safe(value)}", bullet, bulletText="\u2022")

    s = [P(f"Contract analysis report: {m['filename']}", ss["Title"]),
         P(f"Generated on {m['date']} by ContractGuard"), Spacer(1, 10),
         P("Summary", ss["Heading2"])]
    s += [B(k, v) for k, v in m["summary"]]
    s.append(P(f"Issues found ({len(m['issues'])})", ss["Heading2"]))
    if not m["issues"]:
        s.append(P("No issues were found by the current rule set."))
    for i in m["issues"]:
        s.append(P(_issue_heading(i), ss["Heading4"]))
        s.append(P(i["message"]))
        if i["evidence"]:
            s.append(P(i["evidence"], quote))
        if i["fix"]:
            s.append(Paragraph(f"<b>Suggested fix:</b> {_pdf_safe(i['fix'])}", body))
        s.append(Spacer(1, 6))
    s.append(P("Extracted facts", ss["Heading2"]))
    s += [B(k, v) for k, v in m["facts"]] or [P("No key facts were extracted.")]
    s.append(P("Key dates and obligations", ss["Heading2"]))
    s += [Paragraph(_pdf_safe(o), bullet, bulletText="\u2022") for o in m["obligations"]] or [
        P("No dated obligations were found (needs an effective date and a stated term).")]
    s.append(P("Passed checks", ss["Heading2"]))
    s += [Paragraph(_pdf_safe(p_), bullet, bulletText="\u2022") for p_ in m["passed"]] or [P("None.")]
    s += [Spacer(1, 12), Paragraph(f"<i>{_pdf_safe(DISCLAIMER)}</i>", body)]

    buf = BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=50, rightMargin=50,
                      topMargin=50, bottomMargin=50).build(s)
    return buf.getvalue()