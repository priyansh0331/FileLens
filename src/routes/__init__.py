from .chat import chat_bp
from .documents import documents_bp
from .health import health_bp


def register_routes(app):
    app.register_blueprint(health_bp, url_prefix="/api")
    app.register_blueprint(documents_bp, url_prefix="/api")
    app.register_blueprint(chat_bp, url_prefix="/api")
