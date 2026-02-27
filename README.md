# Strategic Sourcing Simulator

Modeled scenario for interview demonstration. Synthetic data.

## Overview
A polished Streamlit app that demonstrates strategic sourcing decisions for a modeled eVTOL component RFQ.

What this project demonstrates:
- RFQ quote comparison with tooling amortization and total unit cost ranking
- Weighted supplier scoring across cost, lead time, quality, risk, and capacity
- Supplier scorecards with visual subscore radar and key risk flags
- Explainable recommendation outputs for executive-style decision support
- Concise executive snapshot and structured recommendation storytelling

## Project Structure

- `app.py`
- `pages/1_RFQ_Analyzer.py`
- `pages/2_Supplier_Scorecards.py`
- `pages/4_Methodology_Notes.py`
- `utils.py`
- `data/suppliers.csv`
- `data/rfq_quotes.csv`
- `data/material_index.csv` (optional)
- `assets/background.mp4` (optional; animated gradient fallback included)
- `requirements.txt`

## Run Locally

1. Create and activate a virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Start the app:

```bash
streamlit run app.py
```

## Notes

- The simulator intentionally avoids official branding and uses no proprietary assets.
- For best visuals, place a light background image at `assets/bg_sky.jpg` (or `.png`/`.jpeg`).
- If `assets/plane_bg.mp4` (or legacy `assets/background.mp4`) is not present, the UI automatically uses an animated gradient background.
- If `data/material_index.csv` is missing, the app still runs and displays a placeholder message.
