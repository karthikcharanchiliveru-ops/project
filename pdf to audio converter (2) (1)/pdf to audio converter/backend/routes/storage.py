import os
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db
from models import Conversion

storage_bp = Blueprint("storage", __name__)


@storage_bp.route("/", methods=["GET"])
@jwt_required()
def get_storage_info():
    user_id = int(get_jwt_identity())
    conversions = Conversion.query.filter_by(user_id=user_id, status="completed").all()

    files = []
    for c in conversions:
        files.append({
            "id": c.id,
            "filename": c.original_filename,
            "audio_size": c.audio_size,
            "pdf_size": c.pdf_size,
            "target_language": c.target_language,
            "created_at": c.created_at.isoformat(),
            "audio_url": f"/api/converter/audio/{c.id}",
        })

    total_audio = sum(c.audio_size or 0 for c in conversions)
    total_pdf = sum(c.pdf_size or 0 for c in conversions)

    return jsonify({
        "files": files,
        "stats": {
            "audio_files": len(conversions),
            "total_audio_size": total_audio,
            "total_pdf_size": total_pdf,
            "total_size": total_audio + total_pdf,
        },
    })


@storage_bp.route("/delete-bulk", methods=["DELETE"])
@jwt_required()
def delete_bulk():
    user_id = int(get_jwt_identity())
    ids = request.get_json().get("ids", [])

    if not ids:
        return jsonify({"error": "No file IDs provided"}), 400

    deleted = 0
    for conv_id in ids:
        conv = Conversion.query.filter_by(id=conv_id, user_id=user_id).first()
        if conv:
            for path in [conv.pdf_path, conv.audio_path]:
                if path and os.path.exists(path):
                    os.remove(path)
            db.session.delete(conv)
            deleted += 1

    db.session.commit()
    return jsonify({"message": f"{deleted} file(s) deleted successfully", "deleted_count": deleted})
