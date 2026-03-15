import os
import uuid
from datetime import datetime
from flask import Blueprint, request, jsonify, current_app, send_from_directory
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename
from models import db
from models import Conversion, SystemLog
from services.pdf_service import extract_text_from_pdf
from services.translation_service import translate_text
from services.tts_service import text_to_speech

converter_bp = Blueprint("converter", __name__)


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in current_app.config["ALLOWED_EXTENSIONS"]
    )


def log_action(user_id, action, details, log_type="info"):
    log = SystemLog(
        user_id=user_id, action=action, details=details, log_type=log_type,
        ip_address=request.remote_addr,
    )
    db.session.add(log)
    db.session.commit()


@converter_bp.route("/upload", methods=["POST"])
@jwt_required()
def upload_and_convert():
    """Upload a PDF, extract text, translate, and convert to audio."""
    user_id = int(get_jwt_identity())

    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    target_language = request.form.get("target_language", "en")

    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "Only PDF files are allowed"}), 400

    if target_language not in current_app.config["SUPPORTED_LANGUAGES"]:
        return jsonify({"error": "Unsupported target language"}), 400

    # Save PDF
    original_filename = secure_filename(file.filename)
    unique_name = f"{uuid.uuid4()}_{original_filename}"
    pdf_path = os.path.join(current_app.config["UPLOAD_FOLDER"], unique_name)
    file.save(pdf_path)
    pdf_size = os.path.getsize(pdf_path)

    # Create conversion record
    conversion = Conversion(
        user_id=user_id,
        original_filename=original_filename,
        pdf_path=pdf_path,
        pdf_size=pdf_size,
        target_language=target_language,
        status="extracting",
    )
    db.session.add(conversion)
    db.session.commit()

    try:
        # Step 1: Extract text
        extracted_text, page_count = extract_text_from_pdf(pdf_path)
        if not extracted_text.strip():
            raise ValueError("Could not extract any text from the PDF. It may be scanned/image-based.")

        conversion.extracted_text = extracted_text
        conversion.page_count = page_count
        conversion.status = "translating"
        db.session.commit()

        # Step 2: Translate
        if target_language != "en":
            translated_text = translate_text(extracted_text, target_language)
        else:
            translated_text = extracted_text

        conversion.translated_text = translated_text
        conversion.status = "converting"
        db.session.commit()

        # Step 3: Text-to-Speech
        audio_filename = f"{uuid.uuid4()}.mp3"
        audio_path = os.path.join(current_app.config["AUDIO_FOLDER"], audio_filename)
        duration = text_to_speech(translated_text, audio_path, target_language)

        conversion.audio_path = audio_path
        conversion.audio_size = os.path.getsize(audio_path)
        conversion.audio_duration = duration
        conversion.status = "completed"
        conversion.completed_at = datetime.utcnow()
        db.session.commit()

        log_action(user_id, "CONVERSION_COMPLETE",
                   f"Converted '{original_filename}' to {target_language} audio", "success")

        return jsonify({
            "message": "Conversion successful",
            "conversion": conversion.to_dict(),
            "audio_url": f"/api/converter/audio/{conversion.id}",
        })

    except Exception as e:
        conversion.status = "failed"
        conversion.error_message = str(e)
        db.session.commit()
        log_action(user_id, "CONVERSION_FAILED", str(e), "error")
        return jsonify({"error": str(e)}), 500


@converter_bp.route("/audio/<int:conversion_id>", methods=["GET"])
@jwt_required(optional=True)
def download_audio(conversion_id):
    conversion = Conversion.query.get_or_404(conversion_id)

    if not conversion.audio_path or not os.path.exists(conversion.audio_path):
        return jsonify({"error": "Audio file not found"}), 404

    directory = os.path.dirname(conversion.audio_path)
    filename = os.path.basename(conversion.audio_path)
    return send_from_directory(directory, filename, as_attachment=False)
    # Only owner or admin can access
    from models import User
    user = User.query.get(user_id)
    if conversion.user_id != user_id and user.role != "Admin":
        return jsonify({"error": "Access denied"}), 403

    if not conversion.audio_path or not os.path.exists(conversion.audio_path):
        return jsonify({"error": "Audio file not found"}), 404

    directory = os.path.dirname(conversion.audio_path)
    filename = os.path.basename(conversion.audio_path)
    return send_from_directory(directory, filename, as_attachment=False)


@converter_bp.route("/status/<int:conversion_id>", methods=["GET"])
@jwt_required()
def get_status(conversion_id):
    user_id = int(get_jwt_identity())
    conversion = Conversion.query.get_or_404(conversion_id)
    if conversion.user_id != user_id:
        return jsonify({"error": "Access denied"}), 403
    return jsonify({"status": conversion.status, "conversion": conversion.to_dict()})


@converter_bp.route("/languages", methods=["GET"])
def get_languages():
    return jsonify({"languages": current_app.config["SUPPORTED_LANGUAGES"]})
