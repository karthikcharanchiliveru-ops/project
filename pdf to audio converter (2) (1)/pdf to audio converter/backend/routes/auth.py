from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from datetime import datetime
from models import db
from models import User, SystemLog

auth_bp = Blueprint("auth", __name__)


def log_action(user_id, action, details, log_type="info", ip=None):
    log = SystemLog(
        user_id=user_id,
        action=action,
        details=details,
        log_type=log_type,
        ip_address=ip or request.remote_addr,
    )
    db.session.add(log)
    db.session.commit()


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json()

    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")
    role = data.get("role", "User")

    if not name or not email or not password:
        return jsonify({"error": "Name, email and password are required"}), 400

    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already registered"}), 409

    user = User(name=name, email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    log_action(user.id, "USER_REGISTER", f"New user registered: {email}", "success")

    token = create_access_token(identity=str(user.id))
    return jsonify({
        "message": "Registration successful",
        "token": token,
        "user": user.to_dict(),
    }), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    user = User.query.filter_by(email=email).first()

    if not user or not user.check_password(password):
        log_action(None, "LOGIN_FAILED", f"Failed login attempt for {email}", "error")
        return jsonify({"error": "Invalid email or password"}), 401

    if user.status == "suspended":
        return jsonify({"error": "Your account has been suspended"}), 403

    user.last_login = datetime.utcnow()
    db.session.commit()

    log_action(user.id, "USER_LOGIN", f"User logged in: {email}", "info")

    token = create_access_token(identity=str(user.id))
    return jsonify({
        "message": "Login successful",
        "token": token,
        "user": user.to_dict(),
    })


@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def get_me():
    user_id = int(get_jwt_identity())
    user = User.query.get_or_404(user_id)
    return jsonify({"user": user.to_dict()})


@auth_bp.route("/change-password", methods=["PUT"])
@jwt_required()
def change_password():
    user_id = int(get_jwt_identity())
    user = User.query.get_or_404(user_id)
    data = request.get_json()

    if not user.check_password(data.get("current_password", "")):
        return jsonify({"error": "Current password is incorrect"}), 400

    new_password = data.get("new_password", "")
    if len(new_password) < 6:
        return jsonify({"error": "New password must be at least 6 characters"}), 400

    user.set_password(new_password)
    db.session.commit()
    log_action(user_id, "PASSWORD_CHANGE", "User changed password", "success")
    return jsonify({"message": "Password changed successfully"})
