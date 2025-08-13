# Bynry Backend Assessment – StockFlow

This repository contains solutions to all three parts of the Backend Engineering Intern Case Study.

## Structure
```
bynry-backend-assessment/
├─ part1_code_review/
│  ├─ create_product_fixed.py
│  └─ README.md
├─ part2_database_design/
│  ├─ schema.sql
│  └─ README.md
└─ part3_low_stock_api/
   ├─ app.py
   ├─ models.py
   ├─ requirements.txt
   └─ README.md
```

## How to run Part 3 (API)
1. Create a virtual env and install deps:
   ```bash
   python -m venv .venv && source .venv/bin/activate  # Windows: .venv\Scripts\activate
   pip install -r part3_low_stock_api/requirements.txt
   ```
2. Set environment (optional for SQLite demo):
   ```bash
   export DATABASE_URL=sqlite:///stockflow.db
   export FLASK_APP=part3_low_stock_api/app.py
   export FLASK_ENV=development
   ```
3. Initialize DB (demo):
   ```bash
   python part3_low_stock_api/models.py --init
   ```
4. Run:
   ```bash
   flask run
   ```

---

### Notes
- Uses **Python + Flask + SQLAlchemy** to match the sample code.
- All assumptions and edge cases are documented within each part's README.