import os
import pandas as pd
import streamlit as st
import sam

st.set_page_config(page_title="Federal Funds Analytics", page_icon="📊", layout="wide")


def get_key():
    key = os.environ.get("SAM_API_KEY")
    if not key:
        try:
            key = st.secrets["SAM_API_KEY"]
        except Exception:
            key = None
    return key


@st.cache_data(ttl=3600, show_spinner="Pulling SAM.gov opportunities…")
def load(days_back):
    return sam.fetch_opportunities(get_key(), days_back)


st.title("📊 Federal Funds Analytics — SAM.gov Opportunities")

if not get_key():
    st.error("`SAM_API_KEY` is not configured. Set it as an environment variable "
             "locally, or as a Space secret on Hugging Face (Settings → Variables and secrets).")
    st.stop()

with st.sidebar:
    st.header("Pull window")
    days = st.slider("Days back", 1, 30, 7)
    st.caption("Wider windows pull more rows and load slower (30 days ≈ 25k).")
    if st.button("↻ Refresh now"):
        st.cache_data.clear()
        st.rerun()

try:
    df = load(days)
except Exception as e:
    st.error(f"Failed to pull SAM.gov data: {e}")
    st.stop()

if df.empty:
    st.warning("No opportunities returned for this window.")
    st.stop()

with st.sidebar:
    st.header("Filters")
    q = st.text_input("Search title / agency")
    dept_sel = st.multiselect("Department", sorted(d for d in df["Department"].dropna().unique() if d))
    type_sel = st.multiselect("Type", sorted(t for t in df["Type"].dropna().unique() if t))

f = df
if q:
    ql = q.lower()
    f = f[f["Title"].fillna("").str.lower().str.contains(ql)
          | f["Agency"].fillna("").str.lower().str.contains(ql)]
if dept_sel:
    f = f[f["Department"].isin(dept_sel)]
if type_sel:
    f = f[f["Type"].isin(type_sel)]

c1, c2, c3 = st.columns(3)
c1.metric("Opportunities", len(f))
c2.metric("Departments", f["Department"].nunique())
c3.metric("Closing ≤ 7 days", int((f["DaysToDeadline"] <= 7).sum()))

st.subheader("Opportunities by department (top 15)")
st.bar_chart(f["Department"].value_counts().head(15))

st.subheader("Opportunities")
st.dataframe(
    f[["Title", "Department", "Type", "NAICS", "PSC", "PostedDate",
       "ResponseDeadline", "DaysToDeadline", "Link"]],
    width="stretch", hide_index=True,
    column_config={"Link": st.column_config.LinkColumn("Link", display_text="open")},
)
st.caption(f"Source: SAM.gov Get Opportunities API · window = {days} day(s) · rows = {len(f)}")
