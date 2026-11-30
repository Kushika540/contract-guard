import streamlit as st
from contractguard.pipeline import Analyzer
from contractguard.classification.labeling import load_cuad

st.set_page_config(page_title="ContractGuard", layout="wide")
st.title("ContractGuard")
st.caption("Runs fully locally. Screening aid only, not legal advice.")


@st.cache_resource(show_spinner="Loading model and rules...")
def get_analyzer():
    return Analyzer()


@st.cache_data(show_spinner=False)
def get_samples():
    return {c["title"]: c["text"] for c in load_cuad()[:40]}


analyzer = get_analyzer()

source = st.radio("Contract source", ["Pick a CUAD sample", "Paste text", "Upload .txt"], horizontal=True)
text, name = "", "contract"
if source == "Pick a CUAD sample":
    samples = get_samples()
    name = st.selectbox("Sample contract", list(samples))
    text = samples[name]
elif source == "Paste text":
    text = st.text_area("Paste the contract text", height=250)
else:
    up = st.file_uploader("Upload a .txt contract", type=["txt"])
    if up:
        text = up.read().decode("utf-8", errors="ignore")
        name = up.name

if text.strip() and st.button("Analyze", type="primary"):
    r = analyzer.analyze_text(text, name)
    risk = r["risk"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Risk score", f'{risk["score"]:.0f} / 100')
    c2.metric("Level", risk["level"])
    c3.metric("Checks passed", f'{risk["checks_passed"]} of {risk["checks_total"]}')
    c4.metric("Contract type", ", ".join(r["types"]))

    st.subheader("Findings")
    order = {"fail": 0, "warn": 1, "pass": 2}
    for f in sorted(r["findings"], key=lambda f: order[f["status"]]):
        label = f'{f["status"].upper()}  ·  {f["severity"].upper()}  ·  {f["rule_id"]}  ·  {f["title"]}'
        with st.expander(label):
            st.write(f["message"])
            if f["evidence"]:
                st.markdown("**Evidence from the contract:**")
                st.info(f["evidence"])
            if f.get("remediation"):
                st.markdown(f'**Suggested fix:** {f["remediation"]}')

    obligations = r.get("obligations", [])
    if obligations:
        st.subheader("Key dates")
        st.table([{"Due": o["due_date"], "What": o["description"]} for o in obligations])

    st.subheader("Extracted facts")
    st.dataframe([{"Fact": f["kind"], "Value": str(f.get("text") or f["value"]),
                   "Evidence": f["evidence"][:120]} for f in r["facts"]], use_container_width=True)