import base64
from flask import Blueprint, jsonify, request, current_app, render_template

api_bp = Blueprint("api", __name__)

def require_api_key():
    api_key = current_app.config.get("API_KEY", "")
    if not api_key:
        return None
    incoming = request.headers.get("X-API-Key", "")
    if incoming != api_key:
        return jsonify(ok=False, error="unauthorized"), 401
    return None

def html_to_pdf_bytes(html: str) -> bytes:
    engine = current_app.config.get("PDF_ENGINE", "playwright")

    if engine == "weasyprint":
        from weasyprint import HTML
        return HTML(string=html).write_pdf()

    # Playwright (recomendado)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content(html, wait_until="networkidle")
        pdf = page.pdf(format="A4", print_background=True)
        browser.close()
        return pdf

@api_bp.get("/health")
def health():
    return jsonify(ok=True, service="novaflow-quote-pdf", version="1.0.0")

@api_bp.post("/quote/render")
def render_quote_pdf():
    auth = require_api_key()
    if auth:
        return auth

    payload = request.get_json(silent=True) or {}
    output = payload.get("output", "base64")  # base64 | bytes
    data = payload.get("data", {})

    # Validación mínima
    required = ["quote_number", "date", "client", "items"]
    missing = [k for k in required if k not in data]
    if missing:
        return jsonify(ok=False, error="missing_fields", fields=missing), 400

    # Render HTML con Jinja
    try:
        html = render_template("quotes/quote_v1.html", **data)
    except Exception as e:
        return jsonify(ok=False, error="template_render_failed", details=str(e)), 400

    # HTML -> PDF
    try:
        pdf_bytes = html_to_pdf_bytes(html)
    except Exception as e:
        return jsonify(ok=False, error="pdf_generation_failed", details=str(e)), 500

    filename = f"{data.get('quote_number', 'quote')}.pdf"

    # Para n8n, base64 suele ser lo más cómodo
    if output == "base64":
        return jsonify(
            ok=True,
            filename=filename,
            mime="application/pdf",
            pdf_base64=base64.b64encode(pdf_bytes).decode("utf-8"),
        )

    # Si quieres descargar directo desde navegador/postman
    return (pdf_bytes, 200, {
        "Content-Type": "application/pdf",
        "Content-Disposition": f'attachment; filename="{filename}"'
    })