# EMI & BMI Calculator (FastAPI + HTML)

A small full-stack demo with two calculators:
- Loan EMI: monthly EMI, total payment and total interest.
- BMI: BMI value and a basic adult category.

The app does not store submitted values or personal data.

## Run locally

Use Python 3.11 or later. From this folder (`EMI and bmi`):

```powershell
python app.py
```

Or run with Uvicorn auto-reload (`-B` avoids creating a `__pycache__` folder):

```powershell
python -B -m uvicorn app:app --host 127.0.0.1 --port 8000 --reload
```

If you want to install dependencies in a virtual environment first:

```powershell
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Open `http://127.0.0.1:8000`. API health check: `http://127.0.0.1:8000/health`.

## Notes

- This is an educational portfolio project, not a financial or medical service.
- EMI assumes a fixed annual interest rate and monthly reducing-balance calculation.
- BMI categories are simplified adult screening ranges; BMI is not a diagnosis.
