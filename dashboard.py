import html

import pandas as pd
import streamlit as st

from contractguard import plain
from contractguard.chat import ContractChat
from contractguard.classification.labeling import load_cuad
from contractguard.parsing.loader import load_bytes, DocumentError
from contractguard.pipeline import Analyzer
from contractguard.plain import plain_for, GLOSSARY
from contractguard.report import render_markdown, render_docx, render_pdf
from contractguard.store import Store

st.set_page_config(page_title="ContractGuard", page_icon="🛡️", layout="wide")

LEVELS = ["Low", "Moderate", "High", "Critical"]
ICON = {"fail": "🔴", "warn": "🟠", "pass": "🟢"}
VERDICT = {"pass": "OK", "fail": "ISSUE", "warn": "REVIEW"}
MARK_L, MARK_R = "⟦", "⟧"
# badge background, badge text, bar colour for each risk level
LEVEL_STYLE = {"Low": ("#EAF3DE", "#27500A", "#639922"), "Moderate": ("#FAEEDA", "#633806", "#BA7517"),
               "High": ("#FAECE7", "#712B13", "#D85A30"), "Critical": ("#FCEBEB", "#791F1F", "#A32D2D")}
FACT_EXPLAIN = {
    "term_length": "This is how long the contract lasts from its start date.",
    "governing_law": "This is the country or state whose laws apply if the two sides ever disagree.",
    "auto_renewal": "The contract continues for another period on its own, unless someone stops it in time.",
    "renewal_notice": "This is how many days before the end you must tell the other side if you do not want the contract to renew.",
}
SUMMARIZE = "Summarize this contract in simple words"


def inject_css():
    st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=Source+Serif+4:wght@500;600&display=swap');
html, body, .stApp, button, input, textarea { font-family: 'IBM Plex Sans', sans-serif; }
h1, h2, h3 { font-family: 'Source Serif 4', serif; font-weight: 600; letter-spacing: -0.01em; }
.block-container { padding-top: 4.2rem; max-width: 1250px; }
[data-testid="stMetric"] { background: #FFFFFF; border: 1px solid #E3D9C6; border-radius: 6px; padding: 14px 16px; }
[data-testid="stMetricLabel"] p { font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.06em; color: #7A6E5D; }
[data-testid="stMetricValue"] { font-family: 'Source Serif 4', serif; font-size: 1.8rem; }
div[data-testid="stAlert"] { background: #FFFFFF; border: 1px solid #E3D9C6; border-left: 3px solid #6B5638; border-radius: 4px; }
div[data-testid="stAlert"] * { color: #2B2620 !important; }
[data-testid="stExpander"] { background: #FFFFFF; border: 1px solid #E3D9C6; border-radius: 6px; }
[data-testid="stExpander"] summary p { font-weight: 500; }
button[data-baseweb="tab"] p { font-size: 0.95rem; font-weight: 500; }
.stDownloadButton button, .stButton button { background: #FFFFFF; border-radius: 4px; border: 1px solid #6B5638; color: #2B2620; }
.stDownloadButton button:hover, .stButton button:hover { background: #EBE3D5; border-color: #6B5638; color: #2B2620; }
[data-testid="stSidebar"] { background: #EBE3D5; border-right: 1px solid #E3D9C6; }
.brand { font-family: 'Source Serif 4', serif; font-size: 1.5rem; font-weight: 600; color: #2B2620; }
.riskcard { background: #FFFFFF; border: 1px solid #E3D9C6; border-radius: 6px; padding: 14px 16px; }
.riskcard .lab { font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.06em; color: #7A6E5D; }
.riskcard .num { font-family: 'Source Serif 4', serif; font-size: 1.8rem; }
.riskcard .badge { border-radius: 6px; padding: 2px 10px; font-size: 0.85rem; margin-left: 8px; }
.riskcard .bar { height: 6px; background: #EBE3D5; border-radius: 3px; margin-top: 8px; }
.riskcard .fill { height: 6px; border-radius: 3px; }
</style>
""", unsafe_allow_html=True)


inject_css()


@st.cache_resource(show_spinner="Loading model and rules...")
def services():
    return Analyzer(), Store()


@st.cache_data(show_spinner=False)
def get_samples():
    return {c["title"]: c["text"] for c in load_cuad()}


analyzer, store = services()


def evidence_box(text):
    """Show evidence in a quote box; the engine marks the matching words, shown highlighted."""
    safe = html.escape(text).replace(MARK_L, "<mark>").replace(MARK_R, "</mark>")
    st.markdown(
        '<div style="border-left:3px solid #6B5638;padding:8px 12px;'
        'background:#FBF7EF;border-radius:4px;font-size:0.92rem">'
        f"{safe}</div>", unsafe_allow_html=True)


def headline(f):
    if f["status"] == "pass":
        return f["title"]
    msg = f["message"]
    return msg if len(msg) <= 110 else msg[:107].rstrip() + "..."


def show_plain_block(f):
    p = plain_for(f)
    if f["status"] == "pass":
        st.success(f"**In plain words:** {p['ok']}")
    else:
        text = f"**In plain words:** {p['problem']}"
        if p["why"]:
            text += f"\n\n**Why it matters:** {p['why']}"
        if p["todo"]:
            text += f"\n\n**What you can do:** {p['todo']}"
        st.info(text)
    st.caption(f"This check asks: {p['ask']}")


def show_facts(r):
    if not r["facts"]:
        st.write("No key facts were found.")
    for f in r["facts"]:
        value = str(f.get("text") or f["value"])
        with st.expander(f'{f["kind"]} · {value}'):
            nice = plain.FACTS.get(f["kind"], f["kind"])
            st.info(f"**In plain words:** {nice}: **{value}**. {FACT_EXPLAIN.get(f['kind'], '')}")
            st.caption("Where it says so:")
            evidence_box(f["evidence"])
    with st.expander("Contract words explained"):
        for k, v in GLOSSARY.items():
            st.markdown(f"**{k}**: {v}")


def risk_card(risk):
    bg, fg, bar = LEVEL_STYLE.get(risk["level"], LEVEL_STYLE["Moderate"])
    st.markdown(
        f'<div class="riskcard"><div class="lab">Risk score</div>'
        f'<span class="num">{risk["score"]:.0f}</span> <span style="color:#7A6E5D">/ 100</span>'
        f'<span class="badge" style="background:{bg};color:{fg}">{risk["level"]}</span>'
        f'<div class="bar"><div class="fill" style="width:{risk["score"]:.0f}%;background:{bar}"></div></div></div>',
        unsafe_allow_html=True)


# ------------------------------------------------------------------ results
def show_analysis(r, key):
    risk = r["risk"]
    c1, c2, c3 = st.columns([1.4, 1, 1])
    with c1:
        risk_card(risk)
    c2.metric("Checks passed", f'{risk["checks_passed"]} of {risk["checks_total"]}')
    c3.metric("Contract type", ", ".join(r["types"]))

    stem = r["filename"].rsplit(".", 1)[0]
    d1, d2, d3, _ = st.columns([1, 1, 1, 2])
    d1.download_button("Report (PDF)", render_pdf(r), file_name=f"{stem}_report.pdf",
                       mime="application/pdf", key=f"pdf_{key}")
    d2.download_button("Report (Word)", render_docx(r), file_name=f"{stem}_report.docx",
                       mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                       key=f"docx_{key}")
    d3.download_button("Report (Markdown)", render_markdown(r), file_name=f"{stem}_report.md",
                       mime="text/markdown", key=f"md_{key}")

    st.info(plain.summary(r, r.get("about", "")))

    with st.expander("Why this score?"):
        if risk["top_drivers"]:
            st.table(pd.DataFrame(risk["top_drivers"]))
        else:
            st.write("No failed or unverified checks.")

    tab_find, tab_dates, tab_facts = st.tabs(["Findings", "Key dates", "Extracted facts"])
    with tab_find:
        show = st.radio("Show", ["Issues only", "All checks"], horizontal=True, key=f"show_{key}")
        order = {"fail": 0, "warn": 1, "pass": 2}
        for f in sorted(r["findings"], key=lambda f: order[f["status"]]):
            if show == "Issues only" and f["status"] == "pass":
                continue
            label = (f'{ICON[f["status"]]} {VERDICT[f["status"]]} · {f["severity"].upper()} · '
                     f'{f["rule_id"]} · {headline(f)}')
            with st.expander(label):
                show_plain_block(f)
                if f["status"] == "pass":
                    if f["evidence"]:
                        st.markdown("**Found in the contract:**")
                        evidence_box(f["evidence"])
                else:
                    if len(f["message"]) > 110:
                        st.write(f["message"])
                    if f["evidence"]:
                        st.markdown("**Evidence from the contract:**")
                        evidence_box(f["evidence"])
                    elif f["status"] == "warn":
                        st.caption("Needs human review: the model is not reliable enough on this "
                                   "clause type to confirm it is absent.")
                    if f.get("remediation"):
                        st.markdown(f'**Suggested fix:** {f["remediation"]}')
    with tab_dates:
        obs = r.get("obligations", [])
        if obs:
            st.table([{"Due": o["due_date"], "What": o["description"]} for o in obs])
        else:
            st.info("No dated obligations were found (needs an effective date and a stated term).")
    with tab_facts:
        show_facts(r)
    st.caption("Automated screening aid. Not legal advice. REVIEW items need human judgement.")


# ------------------------------------------------------------------ assistant panel
def suggested_questions(r):
    """Questions that make sense for THIS contract, built from what the analysis found."""
    qs = [SUMMARIZE, "Can I cancel this contract?"]
    kinds = {f["kind"] for f in r["facts"]}
    if "auto_renewal" in kinds:
        qs.append("Does it renew by itself?")
    if "term_length" in kinds:
        qs.append("How long does it last?")
    if any(f["status"] != "pass" for f in r["findings"]):
        qs.append("What are the problems with this contract?")
    qs += ["Who is responsible if something goes wrong?", "Which law applies?"]
    return qs[:6]


def show_sources(hits):
    if not hits:
        return
    with st.expander("Check the contract: the parts this answer is based on"):
        for h in hits:
            st.caption("Found by the analysis" if h["n"] == 0 else f"Clause {h['n']}")
            evidence_box(h["text"][:900])


def assistant_panel(r):
    st.subheader("Ask about this contract")
    chat = st.session_state.get("chat_engine")
    if chat is None:
        st.caption("Analyze a contract first.")
        return
    st.caption("Answers come from a small AI model on your own computer. Nothing is sent anywhere. "
               "It can make mistakes, so check the parts of the contract shown under each answer.")
    for q in suggested_questions(r):
        if st.button(q, key=f"idea_{q}", use_container_width=True):
            st.session_state["pending"] = q

    box = st.container(height=430, border=True)
    with box:
        for m in st.session_state["messages"]:
            with st.chat_message(m["role"]):
                st.markdown(m["content"])
                show_sources(m.get("hits"))

    q = st.chat_input("Ask a question, for example: can I cancel this contract?") \
        or st.session_state.pop("pending", None)
    if not q:
        return
    history = [{"role": m["role"], "content": m["content"]} for m in st.session_state["messages"]]
    
    with box:
        with st.chat_message("user"):
            st.markdown(q)
        with st.chat_message("assistant"):
            if q == SUMMARIZE:
                hits, pieces = [], chat.summary()
            else:
                hits, pieces = chat.ask(q, history)
            answer = st.write_stream(pieces)
            show_sources(hits)
        st.session_state["messages"] += [{"role": "user", "content": q},
                                     {"role": "assistant", "content": answer, "hits": hits}]
@st.cache_data(show_spinner="Reading the file (photos and scans can take a minute)...")
def read_file(data, filename):
    return load_bytes(data, filename)

# ------------------------------------------------------------------ pages
def page_analyze():
    source = st.radio("Contract source", ["Upload a file", "Paste text", "Demo sample"], horizontal=True)
    text, name = "", "contract"
    if source == "Upload a file":
        up = st.file_uploader("Upload a contract (PDF, DOCX, TXT, or a photo/scan)",
                              type=["pdf", "docx", "txt", "png", "jpg", "jpeg"])
        if up:
            try:
                text, name = read_file(up.getvalue(), up.name), up.name
                if up.name.lower().endswith((".png", ".jpg", ".jpeg")):
                    text = st.text_area("Text read from your photo. Fix any mistakes before analysing.",
                                        text, height=250, key="ocr_" + up.name)
            except DocumentError as e:
                st.error(str(e))
    elif source == "Paste text":
        text = st.text_area("Paste the contract text", height=200)
    else:
        st.caption("Demo only: these CUAD contracts were used to build the model, so results look better than on a new contract.")
        samples = get_samples()
        name = st.selectbox("Sample contract", list(samples))
        text = samples[name]

    if text.strip() and st.button("Analyze and save", type="primary"):
        with st.spinner("Reading the contract..."):
            r = analyzer.analyze_text(text, name)
            store.save(r, text)
            engine = ContractChat(text, r)
            r["about"] = engine.about()
        st.session_state.update(last=r, last_text=text, chat_engine=engine, messages=[])

    r = st.session_state.get("last")
    if r:
        left, right = st.columns([2.1, 1], gap="large")
        with left:
            show_analysis(r, "analyze")
        with right:
            assistant_panel(r)


def page_portfolio():
    rows = store.list_contracts()
    if not rows:
        st.info("No contracts yet. Analyze one, or use 'Load 15 sample contracts' in the sidebar.")
        return
    stats = store.portfolio_stats()
    due = [d for d in store.upcoming_deadlines(30) if d["days_left"] >= 0]
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Contracts", stats["contracts"])
    m2.metric("Average risk", f'{stats["avg_risk"]:.0f} / 100')
    m3.metric("High / Critical", sum(r["risk_level"] in ("High", "Critical") for r in rows))
    m4.metric("Deadlines in 30 days", len(due))

    st.dataframe(pd.DataFrame(rows)[["id", "filename", "contract_type", "risk_score", "risk_level", "fails", "warns"]],
                 hide_index=True)
    left, right = st.columns(2)
    with left:
        st.subheader("Contracts by risk level")
        st.bar_chart(pd.Series([r["risk_level"] for r in rows]).value_counts().reindex(LEVELS, fill_value=0))
    with right:
        st.subheader("Most common issues")
        if stats["top_issues"]:
            st.dataframe(pd.DataFrame(stats["top_issues"]), hide_index=True)

    st.divider()
    choice = st.selectbox("Open a contract", [f'#{r["id"]}  {r["filename"]}' for r in rows])
    cid = int(choice.split()[0][1:])
    show_analysis(store.get(cid), f"p{cid}")
    hist = store.history(cid)
    if len(hist) > 1:
        st.subheader("Risk history")
        st.line_chart(pd.DataFrame(hist).set_index("analyzed_at")["risk_score"])
    if st.button("Remove this contract from the portfolio"):
        store.delete(cid)
        st.rerun()


def page_deadlines():
    days = st.slider("Look ahead (days)", 30, 3650, 365)
    rows = store.upcoming_deadlines(within_days=days)
    bands = [r["band"] for r in rows]
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Overdue", bands.count("overdue"))
    m2.metric("Within 7 days", bands.count("urgent"))
    m3.metric("Within 30 days", bands.count("soon"))
    m4.metric("Later", bands.count("upcoming"))
    if not rows:
        st.info("No open deadlines in this window.")
        return
    st.caption("Tick items and press the button to mark them done.")
    df = pd.DataFrame([{"Done": False, "Due": r["due_date"], "Days left": r["days_left"],
                        "Band": r["band"].upper(), "Contract": r["filename"],
                        "Obligation": r["description"], "_id": r["id"]} for r in rows])
    edited = st.data_editor(df, hide_index=True, column_config={"_id": None},
                            disabled=[c for c in df.columns if c != "Done"])
    done_ids = edited.loc[edited["Done"], "_id"].tolist()
    if done_ids and st.button(f"Mark {len(done_ids)} as done"):
        for i in done_ids:
            store.set_obligation_status(int(i), "done")
        st.rerun()


# ------------------------------------------------------------------ layout
with st.sidebar:
    st.markdown('<div class="brand">ContractGuard</div>', unsafe_allow_html=True)
    st.caption("Contract analysis and compliance monitoring")
    with st.expander("Demo data"):
        st.caption("CUAD sample contracts, for demonstration only.")
        if st.button("Load 15 sample contracts"):
            with st.spinner("Analyzing samples..."):
                for c in load_cuad()[:15]:
                    store.save(analyzer.analyze_text(c["text"], c["title"]), c["text"])
            st.rerun()
    if st.button("Rescan all with current rules"):
        with st.spinner("Rescanning..."):
            st.session_state["rescan"] = store.rescan_all(analyzer)
        st.rerun()
st.markdown('<div class="brand">ContractGuard</div>', unsafe_allow_html=True)
page = st.radio("Page", ["Analyze", "Portfolio", "Deadlines"], horizontal=True, label_visibility="collapsed")
{"Analyze": page_analyze, "Portfolio": page_portfolio, "Deadlines": page_deadlines}[page]()