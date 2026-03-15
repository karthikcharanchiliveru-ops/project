import os
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db
from models import User, Conversion, SystemLog
from functools import wraps

admin_bp = Blueprint("admin", __name__)


def admin_required(fn):
    @wraps(fn)
    @jwt_required()
    def wrapper(*args, **kwargs):
        user_id = int(get_jwt_identity())
        user = User.query.get(user_id)
        if not user or user.role != "Admin":
            return jsonify({"error": "Admin access required"}), 403
        return fn(*args, **kwargs)
    return wrapper


@admin_bp.route("/dashboard", methods=["GET"])
@admin_required
def dashboard():
    total_users = User.query.count()
    active_users = User.query.filter_by(status="active").count()
    total_conversions = Conversion.query.count()
    completed_conversions = Conversion.query.filter_by(status="completed").count()
    failed_conversions = Conversion.query.filter_by(status="failed").count()

    # Storage totals
    all_conversions = Conversion.query.all()
    total_audio_size = sum(c.audio_size or 0 for c in all_conversions)
    total_pdf_size = sum(c.pdf_size or 0 for c in all_conversions)

    # Recent activity
    recent_logs = SystemLog.query.order_by(SystemLog.created_at.desc()).limit(20).all()

    return jsonify({
        "stats": {
            "total_users": total_users,
            "active_users": active_users,
            "suspended_users": total_users - active_users,
            "total_conversions": total_conversions,
            "completed_conversions": completed_conversions,
            "failed_conversions": failed_conversions,
            "total_audio_size_bytes": total_audio_size,
            "total_pdf_size_bytes": total_pdf_size,
        },
        "recent_logs": [log.to_dict() for log in recent_logs],
    })


@admin_bp.route("/users", methods=["GET"])
@admin_required
def list_users():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    search = request.args.get("search", "")

    query = User.query
    if search:
        query = query.filter(
            (User.name.ilike(f"%{search}%")) | (User.email.ilike(f"%{search}%"))
        )

    paginated = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    users = []
    for u in paginated.items:
        d = u.to_dict()
        d["storage"] = sum(
            (c.audio_size or 0) + (c.pdf_size or 0) for c in u.conversions
        )
        users.append(d)

    return jsonify({
        "users": users,
        "total": paginated.total,
        "pages": paginated.pages,
        "current_page": page,
    })


@admin_bp.route("/users/<int:user_id>/suspend", methods=["PUT"])
@admin_required
def suspend_user(user_id):
    user = User.query.get_or_404(user_id)
    user.status = "suspended" if user.status == "active" else "active"
    db.session.commit()

    action = "SUSPEND_USER" if user.status == "suspended" else "ACTIVATE_USER"
    log = SystemLog(action=action, details=f"User {user.email} status changed to {user.status}",
                    log_type="warning", ip_address=request.remote_addr)
    db.session.add(log)
    db.session.commit()

    return jsonify({"message": f"User status updated to {user.status}", "user": user.to_dict()})


@admin_bp.route("/users/<int:user_id>", methods=["DELETE"])
@admin_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)

    # Remove all associated files
    for conv in user.conversions:
        for path in [conv.pdf_path, conv.audio_path]:
            if path and os.path.exists(path):
                os.remove(path)

    db.session.delete(user)
    db.session.commit()
    return jsonify({"message": "User deleted successfully"})


@admin_bp.route("/conversions", methods=["GET"])
@admin_required
def list_all_conversions():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    status = request.args.get("status")

    query = Conversion.query
    if status:
        query = query.filter_by(status=status)

    paginated = query.order_by(Conversion.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        "conversions": [c.to_dict() for c in paginated.items],
        "total": paginated.total,
        "pages": paginated.pages,
    })


@admin_bp.route("/logs", methods=["GET"])
@admin_required
def get_logs():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 50, type=int)
    log_type = request.args.get("type")

    query = SystemLog.query
    if log_type:
        query = query.filter_by(log_type=log_type)

    paginated = query.order_by(SystemLog.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        "logs": [log.to_dict() for log in paginated.items],
        "total": paginated.total,
        "pages": paginated.pages,
    })
