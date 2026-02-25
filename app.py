from flask import Flask
from routes.pages import pages_bp
from routes.api import api_bp

def create_app():
    app = Flask(__name__)

    # Config simple (luego lo pasas a .env si quieres)
    app.config["PDF_ENGINE"] = "playwright"  # "playwright" o "weasyprint"
    app.config["API_KEY"] = ""               # si lo llenas, exigirá X-API-Key

    # Blueprints
    app.register_blueprint(pages_bp)
    app.register_blueprint(api_bp, url_prefix="/api")

    return app

app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)