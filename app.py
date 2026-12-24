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


def parse_float(raw: str, label: str) -> float:
    text = raw.strip()

    if not text:
        raise ValueError(f"Please enter {label}.")

    try:
        value = float(text)
    except ValueError:
        raise ValueError(f"Enter a valid number for {label}.")

    if not math.isfinite(value):
        raise ValueError(f"Enter a valid number for {label}.")

    return value


def parse_int(raw: str, label: str) -> int:
    text = raw.strip()

    if not text:
        raise ValueError(f"Please enter {label}.")

    try:
        return int(text)
    except ValueError:
        raise ValueError(f"Enter a valid whole number for {label}.")


def wants_json(request: Request) -> bool:
    return "application/json" in request.headers.get("accept", "")


def render_html(
    active="normal",
    bmi_result=None,
    emi_result=None,
    bmi_values=None,
    emi_values=None,
    error=None
):
    page = INDEX_PATH.read_text(encoding="utf-8")

    state = {
        "active": active,
        "bmi_values": bmi_values or {},
        "emi_values": emi_values or {}
    }

    if error and active == "bmi":
        page = page.replace(
            "<!--BMI_ERROR-->",
            f'<div class="error" role="alert">{html.escape(error)}</div>',
            1
        )

    if error and active == "emi":
        page = page.replace(
            "<!--EMI_ERROR-->",
            f'<div class="error" role="alert">{html.escape(error)}</div>',
            1
        )

    if bmi_result:
        bmi_html = (
            '<div class="result" aria-live="polite">'
            f'<h3>BMI: {bmi_result["bmi"]}</h3>'
            f'<p>Category: {html.escape(bmi_result["category"])}</p>'
            '</div>'
        )

        page = page.replace("<!--BMI_RESULT-->", bmi_html, 1)

    if emi_result:
        emi_html = (
            '<div class="result" aria-live="polite">'
            f'<h3>Monthly EMI: ₹{emi_result["emi"]:,.2f}</h3>'
            f'<p>Loan Amount: ₹{emi_result["principal"]:,.2f}</p>'
            f'<p>Total Interest: ₹{emi_result["total_interest"]:,.2f}</p>'
            f'<p>Total Payment: ₹{emi_result["total_payment"]:,.2f}</p>'
            '</div>'
        )

        page = page.replace("<!--EMI_RESULT-->", emi_html, 1)

    safe_json = json.dumps(state).replace("</", "<\\/")

    state_script = (
        '<script id="server-state" type="application/json">'
        + safe_json +
        '</script>'
    )

    page = page.replace("<!--SERVER_STATE-->", state_script, 1)

    page = page.replace(
        '<div class="container" id="calculator-card">',
        f'<div class="container" id="calculator-card" data-active="{active}">',
        1
    )

    for field, values in (
        ("height_cm", bmi_values),
        ("weight_kg", bmi_values),
        ("principal", emi_values),
        ("annual_rate", emi_values),
        ("months", emi_values)
    ):
        if values and field in values:
            value = html.escape(values[field], quote=True)
            page = page.replace(
                f'name="{field}"',
                f'name="{field}" value="{value}"',
                1
            )

    return HTMLResponse(content=page)


@app.get("/", response_class=HTMLResponse)
async def home():
    return render_html()


@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return Response(content=FAVICON_SVG, media_type="image/svg+xml")


@app.post("/calculate-bmi")
async def calculate_bmi(
    request: Request,
    height_cm: str = Form(""),
    weight_kg: str = Form("")
):
    values = {
        "height_cm": height_cm.strip(),
        "weight_kg": weight_kg.strip()
    }

    try:
        height = parse_float(height_cm, "height")
        weight = parse_float(weight_kg, "weight")

        if height <= 0 or weight <= 0:
            raise ValueError("Height and weight must be greater than zero.")

        height_m = height / 100
        bmi = weight / (height_m ** 2)

        if not math.isfinite(bmi):
            raise ValueError("Invalid BMI values.")

        if bmi < 18.5:
            category = "Underweight"
        elif bmi < 25:
            category = "Healthy weight"
        elif bmi < 30:
            category = "Overweight"
        else:
            category = "Obesity"

        result = {
            "bmi": round(bmi, 1),
            "category": category
        }

        if wants_json(request):
            return JSONResponse({
                "active": "bmi",
                "result": result,
                "error": None
            })

        return render_html(
            active="bmi",
            bmi_result=result,
            bmi_values=values
        )

    except (ValueError, OverflowError, ZeroDivisionError) as exc:

        if wants_json(request):
            return JSONResponse({
                "active": "bmi",
                "result": None,
                "error": str(exc)
            }, status_code=400)

        return render_html(
            active="bmi",
            bmi_values=values,
            error=str(exc)
        )


@app.post("/calculate-emi")
async def calculate_emi(
    request: Request,
    principal: str = Form(""),
    annual_rate: str = Form(""),
    months: str = Form("")
):
    values = {
        "principal": principal.strip(),
        "annual_rate": annual_rate.strip(),
        "months": months.strip()
    }

    try:
        amount = parse_float(principal, "loan amount")
        rate = parse_float(annual_rate, "interest rate")
        tenure = parse_int(months, "loan tenure")

        if amount <= 0 or rate < 0 or tenure <= 0:
            raise ValueError("Enter valid loan amount, interest rate and tenure.")

        monthly_rate = rate / 1200

        if monthly_rate == 0:
            emi = amount / tenure
        else:
            factor = (1 + monthly_rate) ** tenure
            emi = amount * monthly_rate * factor / (factor - 1)

        total_payment = emi * tenure
        total_interest = total_payment - amount

        if not all(map(math.isfinite, (emi, total_payment, total_interest))):
            raise ValueError("Entered values are too large.")

        result = {
            "emi": round(emi, 2),
            "principal": round(amount, 2),
            "total_payment": round(total_payment, 2),
            "total_interest": round(total_interest, 2)
        }

        if wants_json(request):
            return JSONResponse({
                "active": "emi",
                "result": result,
                "error": None
            })

        return render_html(
            active="emi",
            emi_result=result,
            emi_values=values
        )

    except (ValueError, OverflowError, ZeroDivisionError) as exc:

        if wants_json(request):
            return JSONResponse({
                "active": "emi",
                "result": None,
                "error": str(exc)
            }, status_code=400)

        return render_html(
            active="emi",
            emi_values=values,
            error=str(exc)
        )


@app.get("/health")
async def health():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8081)
