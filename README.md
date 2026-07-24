# Federal Funds Analytics — SAM.gov Opportunities (pilot)

Streamlit app that pulls federal contract opportunities from the SAM.gov Get
Opportunities API and shows a filterable table + chart.

## Run / deploy
- **Config:** provide `SAM_API_KEY`.
  - Local: `SAM_API_KEY=... streamlit run app.py`
  - Streamlit Community Cloud: app **Settings → Secrets** → `SAM_API_KEY = "..."`
- Files: `app.py` (UI), `sam.py` (SAM.gov pull + shaping), `requirements.txt`.
