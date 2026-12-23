import html
import json
import math
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response

BASE_DIR = Path(__file__).resolve().parent
INDEX_PATH = BASE_DIR / "index.html"

app = FastAPI(title="EMI & BMI Calculator", version="1.0.0")

FAVICON_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 36 36">'
    '<rect width="36" height="36" rx="10" fill="#2563eb"/>'
    '<rect x="9" y="9" width="18" height="5" rx="2" fill="#ffffff"/>'
    '<circle cx="12" cy="19" r="2" fill="#ffffff"/>'
    '<circle cx="18" cy="19" r="2" fill="#ffffff"/>'
    '<circle cx="24" cy="19" r="2" fill="#ffffff"/>'
    '<circle cx="12" cy="25" r="2" fill="#ffffff"/>'
    '<rect x="16" y="23" width="10" height="4" rx="2" fill="#93c5fd"/>'
    "</svg>"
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
        raise ValueError(f"Enter a finite number for {label}.")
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
    active: str = "emi",
    emi_result: dict | None = None,
    bmi_result: dict | None = None,
    emi_values: dict | None = None,
    bmi_values: dict | None = None,
    error: str | None = None,
) -> HTMLResponse:
    page = INDEX_PATH.read_text(encoding="utf-8")

    if active == "bmi":
        page = page.replace('data-active="emi"', 'data-active="bmi"', 1)

    if error and active == "emi":
        page = page.replace(
            "<!--EMI_ERROR-->",
            f'<div class="error" role="alert">{html.escape(error)}</div>',
            1,
        )
    if error and active == "bmi":
        page = page.replace(
            "<!--BMI_ERROR-->",
            f'<div class="error" role="alert">{html.escape(error)}</div>',
            1,
        )

    if emi_result:
        emi_html = (
            '<div class="result" aria-live="polite">'
            '<div class="hero-metric">'
            '<span class="metric-label">Monthly EMI</span>'
            f'<span class="metric-value">₹{emi_result["emi"]:,.2f}</span>'
            "</div>"
            '<div class="stats-grid">'
            f'<div class="stat-box"><span>Principal</span><strong>₹{emi_result["principal"]:,.2f}</strong></div>'
            f'<div class="stat-box"><span>Interest</span><strong>₹{emi_result["total_interest"]:,.2f}</strong></div>'
            f'<div class="stat-box"><span>Total</span><strong>₹{emi_result["total_payment"]:,.2f}</strong></div>'
            "</div>"
            '<div class="split-bar" aria-hidden="true">'
            f'<div class="split-principal" data-width="{emi_result["principal_pct"]}"></div>'
            f'<div class="split-interest" data-width="{emi_result["interest_pct"]}"></div>'
            "</div>"
            '<div class="legend">'
            f'<span class="legend-item"><i class="dot dot-primary"></i>Principal {emi_result["principal_pct"]}%</span>'
            f'<span class="legend-item"><i class="dot dot-accent"></i>Interest {emi_result["interest_pct"]}%</span>'
            "</div>"
            "</div>"
        )
        page = page.replace("<!--EMI_RESULT-->", emi_html, 1)

    if bmi_result:
        bmi_html = (
            '<div class="result" aria-live="polite">'
            '<div class="hero-metric">'
            '<div><div class="metric-label">BMI</div>'
            f'<div class="metric-value">{bmi_result["bmi"]}</div></div>'
            f'<span class="badge badge-{html.escape(bmi_result["tone"])}">{html.escape(bmi_result["category"])}</span>'
            "</div>"
            '<div class="bmi-scale-wrap">'
            '<div class="bmi-track" aria-hidden="true">'
            '<span class="bmi-seg"></span><span class="bmi-seg"></span>'
            '<span class="bmi-seg"></span><span class="bmi-seg"></span>'
            f'<span class="bmi-marker" data-left="{bmi_result["marker_pct"]}"></span>'
            "</div>"
            '<div class="bmi-labels">'
            "<span>&lt;18.5</span><span>18.5–24.9</span><span>25–29.9</span><span>30+</span>"
            "</div>"
            "</div>"
            "</div>"
        )
        page = page.replace("<!--BMI_RESULT-->", bmi_html, 1)

    state = {
        "active": active,
        "emi_values": emi_values or {},
        "bmi_values": bmi_values or {},
    }
    safe_json = json.dumps(state).replace("</", "<\\/")
    page = page.replace(
        "<!--SERVER_STATE-->",
        f'<script id="server-state" type="application/json">{safe_json}</script>',
        1,
    )
    return HTMLResponse(content=page)


@app.get("/", response_class=HTMLResponse)
async def home():
    return _render_html()


@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return Response(content=FAVICON_SVG, media_type="image/svg+xml")


@app.post("/calculate-emi")
async def calculate_emi(
    request: Request,
    principal: str = Form(""),
    annual_rate: str = Form(""),
    months: str = Form(""),
):
    error = None
    result = None
    emi_values = {
        "principal": principal.strip(),
        "annual_rate": annual_rate.strip(),
        "months": months.strip(),
    }
    try:
        principal_val = _parse_float(principal, "loan amount")
        rate_val = _parse_float(annual_rate, "annual interest rate")
        months_val = _parse_int(months, "loan tenure")

        if principal_val <= 0 or rate_val < 0 or months_val <= 0:
            raise ValueError("Enter a loan amount and tenure above zero, with non-negative interest.")

        monthly_rate = rate_val / 12.0 / 100.0
        if monthly_rate == 0.0:
            emi = principal_val / months_val
        else:
            factor = (1.0 + monthly_rate) ** months_val
            if factor == 1.0:
                emi = principal_val / months_val
            else:
                emi = principal_val * monthly_rate * factor / (factor - 1.0)

        total_payment = emi * months_val
        if not math.isfinite(emi) or not math.isfinite(total_payment):
            raise ValueError("Entered values are too large to calculate.")

        total_interest = max(0.0, total_payment - principal_val)
        principal_pct = round((principal_val / total_payment) * 100.0, 1) if total_payment > 0 else 100.0
        interest_pct = round(max(0.0, 100.0 - principal_pct), 1)
        result = {
            "emi": round(emi, 2),
            "principal": round(principal_val, 2),
            "total_payment": round(total_payment, 2),
            "total_interest": round(total_interest, 2),
            "principal_pct": principal_pct,
            "interest_pct": interest_pct,
        }
    except (ValueError, OverflowError, ZeroDivisionError) as exc:
        error = str(exc) or "Please enter valid values."

    if _wants_json(request):
        return JSONResponse({"active": "emi", "result": result, "error": error})
    return _render_html(active="emi", emi_result=result, emi_values=emi_values, error=error)


@app.post("/calculate-bmi")
async def calculate_bmi(
    request: Request,
    height_cm: str = Form(""),
    weight_kg: str = Form(""),
):
    error = None
    result = None
    bmi_values = {
        "height_cm": height_cm.strip(),
        "weight_kg": weight_kg.strip(),
    }
    try:
        height_val = _parse_float(height_cm, "height")
        weight_val = _parse_float(weight_kg, "weight")

        if height_val <= 0 or weight_val <= 0:
            raise ValueError("Height and weight must be greater than zero.")

        height_m = height_val / 100.0
        bmi = weight_val / (height_m ** 2)
        if not math.isfinite(bmi):
            raise ValueError("Entered values are too large to calculate.")

        if bmi < 18.5:
            category, tone = "Underweight", "info"
        elif bmi < 25:
            category, tone = "Healthy weight", "good"
        elif bmi < 30:
            category, tone = "Overweight", "warn"
        else:
            category, tone = "Obesity", "alert"
        result = {
            "bmi": round(bmi, 1),
            "category": category,
            "tone": tone,
            "marker_pct": _bmi_marker_percent(bmi),
        }
    except (ValueError, OverflowError, ZeroDivisionError) as exc:
        error = str(exc) or "Please enter valid values."

    if _wants_json(request):
        return JSONResponse({"active": "bmi", "result": result, "error": error})
    return _render_html(active="bmi", bmi_result=result, bmi_values=bmi_values, error=error)


@app.get("/health")
async def health():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
