# ISV Compatibility Intelligence — Streamlit MVP

A local, evidence-first Streamlit application built from the supplied three-sheet workbook. It preserves Excel source rows and raw values, allows selection only from `Sheet2`, stores audit results in SQLite, and optionally runs grounded Gemini research.

## What is included

- Dashboard over all 241 `Sheet2` inventory records
- Vendor → Product → Version dependent selection
- Blank VRM handling as `VERSION_DETAIL_INSUFFICIENT`
- Live Gemini Google Search grounding when a key is configured
- Conservative deterministic validation of official-domain, product, version, OS, quote, and PTF evidence
- Historical and vendor records used only as unverified research hints
- SQLite audit history and CSV/JSON export
- Offline importer and guardrail tests

## Setup

### Windows PowerShell

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env and set GEMINI_API_KEY for live research
streamlit run app.py
```

### macOS/Linux

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```

Open the URL printed by Streamlit. Without a Gemini key, the app remains usable for inventory exploration and returns `NOT_VERIFIED` rather than fabricating live evidence.

## Tests

```bash
pytest -q
```

## Important boundaries

This MVP does not automate login/MFA, bypass access controls, or claim that public PTFs are installed. Verified outcomes require a source on the mapped official vendor domain, a direct excerpt, and exact product/version/z/OS 3.2 alignment. The original workbook is never overwritten.
