from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db
from models import Conversion, User

history_bp = Blueprint("history", __name__)


@history_bp.route("/", methods=["GET"])
@jwt_required()
def get_history():
    user_id = int(get_jwt_identity())
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 10, type=int)
    status_filter = request.args.get("status")
    lang_filter = request.args.get("language")

    query = Conversion.query.filter_by(user_id=user_id)

    if status_filter:
        query = query.filter_by(status=status_filter)
    if lang_filter:
        query = query.filter_by(target_language=lang_filter)

    query = query.order_by(Conversion.created_at.desc())
    paginated = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        "conversions": [c.to_dict() for c in paginated.items],
        "total": paginated.total,
        "pages": paginated.pages,
        "current_page": page,
    })


@history_bp.route("/<int:conversion_id>", methods=["GET"])
@jwt_required()
def get_conversion(conversion_id):
    user_id = int(get_jwt_identity())
    conversion = Conversion.query.get_or_404(conversion_id)
    if conversion.user_id != user_id:
        return jsonify({"error": "Access denied"}), 403
    return jsonify({"conversion": conversion.to_dict()})


@history_bp.route("/<int:conversion_id>", methods=["DELETE"])
@jwt_required()
def delete_conversion(conversion_id):
    import os
    user_id = int(get_jwt_identity())
    conversion = Conversion.query.get_or_404(conversion_id)

    if conversion.user_id != user_id:
        return jsonify({"error": "Access denied"}), 403

    # Remove files from disk
    for path in [conversion.pdf_path, conversion.audio_path]:
        if path and os.path.exists(path):
            os.remove(path)

    db.session.delete(conversion)
    db.session.commit()
    return jsonify({"message": "Conversion deleted successfully"})


@history_bp.route("/stats", methods=["GET"])
@jwt_required()
def get_stats():
    user_id = int(get_jwt_identity())
    conversions = Conversion.query.filter_by(user_id=user_id).all()

    total = len(conversions)
    completed = sum(1 for c in conversions if c.status == "completed")
    failed = sum(1 for c in conversions if c.status == "failed")
    total_audio_size = sum(c.audio_size or 0 for c in conversions)
    total_pdf_size = sum(c.pdf_size or 0 for c in conversions)

    lang_breakdown = {}
    for c in conversions:
        lang_breakdown[c.target_language] = lang_breakdown.get(c.target_language, 0) + 1

    return jsonify({
        "total_conversions": total,
        "completed": completed,
        "failed": failed,
        "pending": total - completed - failed,
        "total_audio_size_bytes": total_audio_size,
        "total_pdf_size_bytes": total_pdf_size,
        "language_breakdown": lang_breakdown,
    })
