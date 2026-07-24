"""SAM.gov Get Opportunities — pull + shape. No Streamlit here so it's testable."""
import datetime as dt
import requests
import pandas as pd

API = "https://api.sam.gov/opportunities/v2/search"
KEEP = ["Title", "Agency", "Type", "NAICS", "PSC", "PostedDate", "ResponseDeadline", "Link"]
RENAME = {
    "title": "Title", "fullParentPathName": "Agency", "type": "Type",
    "naicsCode": "NAICS", "classificationCode": "PSC", "postedDate": "PostedDate",
    "responseDeadLine": "ResponseDeadline", "uiLink": "Link",
}


def _get(key, posted_from, posted_to, limit, offset, attempts=3):
    params = {"api_key": key, "postedFrom": posted_from, "postedTo": posted_to,
              "limit": str(limit), "offset": str(offset)}
    last = None
    for _ in range(attempts):  # SAM.gov latency is erratic (occasional 50s+ responses)
        try:
            r = requests.get(API, params=params, timeout=120)
            if r.status_code != 200:
                raise RuntimeError(f"SAM.gov {r.status_code}: {r.text[:300]}")
            return r.json()
        except requests.exceptions.RequestException as e:
            last = e
    raise RuntimeError(f"SAM.gov request failed after {attempts} attempts: {last}")


def fetch_opportunities(key, days_back, page_size=1000):
    today = dt.date.today()
    pf = (today - dt.timedelta(days=days_back)).strftime("%m/%d/%Y")
    pt = today.strftime("%m/%d/%Y")
    first = _get(key, pf, pt, page_size, 0)
    total = int(first.get("totalRecords", 0) or 0)
    records = first.get("opportunitiesData") or []
    pages = -(-total // page_size)  # ceil
    for p in range(1, pages):
        records.extend(_get(key, pf, pt, page_size, p * page_size).get("opportunitiesData") or [])
    return shape(records)


def shape(records):
    cols = KEEP + ["Department", "DaysToDeadline"]
    if not records:
        return pd.DataFrame(columns=cols)
    df = pd.DataFrame(records).rename(columns=RENAME)
    for c in KEEP:
        if c not in df.columns:
            df[c] = None
    df = df[KEEP].copy()
    df["Department"] = df["Agency"].fillna("").str.split(".").str[0]
    df["PostedDate"] = pd.to_datetime(df["PostedDate"], errors="coerce").dt.date
    df["ResponseDeadline"] = pd.to_datetime(df["ResponseDeadline"], errors="coerce", utc=True)
    today_ts = pd.Timestamp.now(tz="UTC").normalize()
    df["DaysToDeadline"] = (df["ResponseDeadline"].dt.normalize() - today_ts).dt.days
    return df
