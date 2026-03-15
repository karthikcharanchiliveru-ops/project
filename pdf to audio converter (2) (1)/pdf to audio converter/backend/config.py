import os
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    # Flask
    SECRET_KEY = os.environ.get("SECRET_KEY", "your-secret-key-change-in-production")

    # Database
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'pdf_audio.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # JWT
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "jwt-secret-change-in-production")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)

    # File Upload
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads", "pdfs")
    AUDIO_FOLDER = os.path.join(BASE_DIR, "uploads", "audio")
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50 MB
    ALLOWED_EXTENSIONS = {"pdf"}

    # Google Translate API (optional – set your key here)
    GOOGLE_TRANSLATE_API_KEY = os.environ.get("GOOGLE_TRANSLATE_API_KEY", "")

    # Supported languages
    SUPPORTED_LANGUAGES = {
        "en": "English",
        "es": "Spanish",
        "fr": "French",
        "de": "German",
        "zh": "Chinese",
        "ar": "Arabic",
        "hi": "Hindi",
        "ja": "Japanese",
        "pt": "Portuguese",
        "ru": "Russian",
        "te": "Telugu",
        "ta": "Tamil",
        "ur": "Urdu",
    }

    # TTS settings
    TTS_SPEED = 150   # words per minute
    TTS_VOLUME = 1.0

    @staticmethod
    def init_app(app):
        os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
        os.makedirs(app.config["AUDIO_FOLDER"], exist_ok=True)
