import html
import json
import math
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response

BASE_DIR = Path(__file__).resolve().parent
INDEX_PATH = BASE_DIR / "index.html"

app = FastAPI(title="Smart Calculator", version="2.0.0")


FAVICON_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 36 36">'
    '<rect width="36" height="36" rx="10" fill="#2563eb"/>'
    '<rect x="9" y="9" width="18" height="5" rx="2" fill="#ffffff"/>'
    '<circle cx="12" cy="19" r="2" fill="#ffffff"/>'
    '<circle cx="18" cy="19" r="2" fill="#ffffff"/>'
    '<circle cx="24" cy="19" r="2" fill="#ffffff"/>'
    '</svg>'
)


def _parse_float(raw: str, label: str) -> float:
    text = raw.strip()

    if not text:
        raise ValueError(f"Please enter {label}.")

    try:
        value = float(text)
    except ValueError as exc:
        raise ValueError(f"Enter a valid number for {label}.") from exc

    if not math.isfinite(value):
        raise ValueError(f"Enter a valid finite number for {label}.")

    return value


def _parse_int(raw: str, label: str) -> int:
    text = raw.strip()

    if not text:
        raise ValueError(f"Please enter {label}.")

    try:
        return int(text)
    except ValueError as exc:
        raise ValueError(f"Enter a valid whole number for {label}.") from exc


def _bmi_marker_percent(bmi: float) -> float:

    if bmi < 18.5:
        pct = ((bmi - 10.0) / 8.5) * 25.0

    elif bmi < 25.0:
        pct = 25.0 + ((bmi - 18.5) / 6.5) * 25.0

    elif bmi < 30.0:
        pct = 50.0 + ((bmi - 25.0) / 5.0) * 25.0

    else:
        pct = 75.0 + ((bmi - 30.0) / 10.0) * 25.0

    return round(min(97.0, max(3.0, pct)), 1)


def _wants_json(request: Request) -> bool:

    accept = request.headers.get("accept", "")

    return "application/json" in accept


def _render_html(
    *,
    active="normal",
    emi_result=None,
    bmi_result=None,
    emi_values=None,
    bmi_values=None,
    error=None
):

    page = INDEX_PATH.read_text(encoding="utf-8")

    # Set active tab for BMI or EMI results.
    state = {
        "active": active,
        "emi_values": emi_values or {},
        "bmi_values": bmi_values or {},
    }

    # BMI error
    if error and active == "bmi":

        error_html = (
            f'<div class="error" role="alert">'
            f'{html.escape(error)}'
            f'</div>'
        )

        page = page.replace(
            "<!--BMI_ERROR-->",
            error_html,
            1
        )

    # EMI error
    if error and active == "emi":

        error_html = (
            f'<div class="error" role="alert">'
            f'{html.escape(error)}'
            f'</div>'
        )

        page = page.replace(
            "<!--EMI_ERROR-->",
            error_html,
            1
        )

    # BMI result
    if bmi_result:

        bmi_html = (
            '<div class="result" aria-live="polite">'
            '<div class="hero-metric">'
            '<div>'
            '<div class="metric-label">BMI</div>'
            f'<div class="metric-value">{bmi_result["bmi"]}</div>'
            '</div>'
            f'<span class="badge badge-{html.escape(bmi_result["tone"])}">'
            f'{html.escape(bmi_result["category"])}'
            '</span>'
            '</div>'
            '</div>'
        )

        page = page.replace(
            "<!--BMI_RESULT-->",
            bmi_html,
            1
        )

    # EMI result
    if emi_result:

        emi_html = (
            '<div class="result" aria-live="polite">'
            '<div class="hero-metric">'
            '<span class="metric-label">Monthly EMI</span>'
            f'<span class="metric-value">₹{emi_result["emi"]:,.2f}</span>'
            '</div>'
            '<div class="stats-grid">'
            f'<div class="stat-box"><span>Principal</span>'
            f'<strong>₹{emi_result["principal"]:,.2f}</strong></div>'
            f'<div class="stat-box"><span>Interest</span>'
            f'<strong>₹{emi_result["total_interest"]:,.2f}</strong></div>'
            f'<div class="stat-box"><span>Total</span>'
            f'<strong>₹{emi_result["total_payment"]:,.2f}</strong></div>'
            '</div>'
            '</div>'
        )

        page = page.replace(
            "<!--EMI_RESULT-->",
            emi_html,
            1
        )

    # Restore submitted values and active tab.
    safe_json = json.dumps(state).replace("</", "<\\/")

    state_script = (
        '<script id="server-state" type="application/json">'
        + safe_json +
        '</script>'
    )

    page = page.replace(
        "<!--SERVER_STATE-->",
        state_script,
        1
    )

    # Add data-active attribute for JavaScript.
    page = page.replace(
        '<div class="container">',
        f'<div class="container" id="calculator-card" data-active="{active}">',
        1
    )

    # Restore BMI form values.
    if bmi_values:

        page = page.replace(
            'name="height_cm"',
            f'name="height_cm" value="{html.escape(bmi_values.get("height_cm", ""), quote=True)}"',
            1
        )

        page = page.replace(
            'name="weight_kg"',
            f'name="weight_kg" value="{html.escape(bmi_values.get("weight_kg", ""), quote=True)}"',
            1
        )

    # Restore EMI form values.
    if emi_values:

        for field in ("principal", "annual_rate", "months"):

            page = page.replace(
                f'name="{field}"',
                f'name="{field}" value="{html.escape(emi_values.get(field, ""), quote=True)}"',
                1
            )

    return HTMLResponse(content=page)


@app.get("/", response_class=HTMLResponse)
async def home():

    return _render_html(active="normal")


@app.get("/favicon.ico", include_in_schema=False)
async def favicon():

    return Response(
        content=FAVICON_SVG,
        media_type="image/svg+xml"
    )


# EMI CALCULATOR

@app.post("/calculate-emi")
async def calculate_emi(
    request: Request,
    principal: str = Form(""),
    annual_rate: str = Form(""),
    months: str = Form("")
):

    error = None
    result = None

    emi_values = {
        "principal": principal.strip(),
        "annual_rate": annual_rate.strip(),
        "months": months.strip()
    }

    try:

        principal_val = _parse_float(principal, "loan amount")

        rate_val = _parse_float(
            annual_rate,
            "annual interest rate"
        )

        months_val = _parse_int(
            months,
            "loan tenure"
        )

        if principal_val <= 0 or rate_val < 0 or months_val <= 0:

            raise ValueError(
                "Enter a loan amount and tenure above zero, "
                "with non-negative interest."
            )

        monthly_rate = rate_val / 12 / 100

        if monthly_rate == 0:

            emi = principal_val / months_val

        else:

            factor = (1 + monthly_rate) ** months_val

            emi = (
                principal_val
                * monthly_rate
                * factor
                / (factor - 1)
            )

        total_payment = emi * months_val

        if not math.isfinite(emi) or not math.isfinite(total_payment):

            raise ValueError("Entered values are too large.")

        total_interest = max(
            0,
            total_payment - principal_val
        )

        principal_pct = round(
            principal_val / total_payment * 100,
            1
        )

        interest_pct = round(
            100 - principal_pct,
            1
        )

        result = {
            "emi": round(emi, 2),
            "principal": round(principal_val, 2),
            "total_payment": round(total_payment, 2),
            "total_interest": round(total_interest, 2),
            "principal_pct": principal_pct,
            "interest_pct": interest_pct
        }

    except (ValueError, OverflowError, ZeroDivisionError) as exc:

        error = str(exc)

    if _wants_json(request):

        return JSONResponse({
            "active": "emi",
            "result": result,
            "error": error
        })

    return _render_html(
        active="emi",
        emi_result=result,
        emi_values=emi_values,
        error=error
    )


# BMI CALCULATOR

@app.post("/calculate-bmi")
async def calculate_bmi(
    request: Request,
    height_cm: str = Form(""),
    weight_kg: str = Form("")
):

    error = None
    result = None

    bmi_values = {
        "height_cm": height_cm.strip(),
        "weight_kg": weight_kg.strip()
    }

    try:

        height_val = _parse_float(
            height_cm,
            "height"
        )

        weight_val = _parse_float(
            weight_kg,
            "weight"
        )

        if height_val <= 0 or weight_val <= 0:

            raise ValueError(
                "Height and weight must be greater than zero."
            )

        height_m = height_val / 100

        bmi = weight_val / (height_m ** 2)

        if not math.isfinite(bmi):

            raise ValueError("Entered values are too large.")

        if bmi < 18.5:

            category = "Underweight"
            tone = "info"

        elif bmi < 25:

            category = "Healthy weight"
            tone = "good"

        elif bmi < 30:

            category = "Overweight"
            tone = "warn"

        else:

            category = "Obesity"
            tone = "alert"

        result = {
            "bmi": round(bmi, 1),
            "category": category,
            "tone": tone,
            "marker_pct": _bmi_marker_percent(bmi)
        }

    except (ValueError, OverflowError, ZeroDivisionError) as exc:

        error = str(exc)

    if _wants_json(request):

        return JSONResponse({
            "active": "bmi",
            "result": result,
            "error": error
        })

    return _render_html(
        active="bmi",
        bmi_result=result,
        bmi_values=bmi_values,
        error=error
    )


# HEALTH CHECK

@app.get("/health")
async def health():

    return {"status": "healthy"}


if __name__ == "__main__":

    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8081
    )
