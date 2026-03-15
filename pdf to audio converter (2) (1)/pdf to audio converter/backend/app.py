import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask,render_template
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from config import Config
from models import db

jwt = JWTManager()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    jwt.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    from routes.auth import auth_bp
    from routes.converter import converter_bp
    from routes.history import history_bp
    from routes.storage import storage_bp
    from routes.admin import admin_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(converter_bp, url_prefix="/api/converter")
    app.register_blueprint(history_bp, url_prefix="/api/history")
    app.register_blueprint(storage_bp, url_prefix="/api/storage")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")

    with app.app_context():
        db.create_all()
    @app.route('/')
    def index():
        return render_template('index.html')
    return app

if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, host="127.0.0.1", port=8000)