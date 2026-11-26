# customer-intel

Client: a French online grocer (about 2,000 customers, 43,000 orders in 2024).
Goal: find which customers are about to leave, and explain why.

## Stage 1 (this repo so far): clean the data
Raw CSV files are messy (duplicates, mixed date formats, bad amounts).
`python -m shopintel.ingest` cleans them and writes `data/clean/`.

## Run it
    python -m venv venv
    venv\Scripts\activate        # Windows (macOS/Linux: source venv/bin/activate)
    pip install pytest
    python make_data.py          # creates fake data in data/raw/
    python -m shopintel.ingest   # cleans it
    pytest                       # runs the tests

All data is synthetic. No real customer information is stored here.

## Stage 2: SQLite warehouse
    python -m shopintel.warehouse build
    python -m shopintel.warehouse summary
    python -m shopintel.warehouse search Haddad
