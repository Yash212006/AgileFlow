from flask import Flask, request, jsonify, render_template, redirect, url_for
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from database import db, User
from datetime import datetime
from functools import wraps
import os

app = Flask(__name__, instance_relative_config=True)

os.makedirs(app.instance_path, exist_ok=True)

db_file = os.path.join(app.instance_path, "agileflow.db")
app.config["SECRET_KEY"] = "agileflow-development-secret-key"
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("AGILEFLOW_DB_URI", f"sqlite:///{db_file}")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def error(message, code=400):
    return jsonify({"success": False, "message": message}), code


def role_required(*allowed_roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return error("Authentication required.", 401)
            if current_user.role not in allowed_roles:
                roles_str = " or ".join(allowed_roles)
                return error(f"Access denied: Only {roles_str} can perform this action.", 403)
            return f(*args, **kwargs)
        return decorated_function
    return decorator


@app.route("/")
def home():
    if current_user.is_authenticated:
        return render_template("dashboard.html")
    return render_template("dashboard.html", login_required=True)


# AUTHENTICATION

@app.route("/api/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}

    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")
    role = data.get("role", "Developer")

    if not name or not email or not password:
        return error("All fields are required.")

    if len(password) < 6:
        return error("Password must contain at least 6 characters.")

    if role not in ["Product Owner", "Scrum Master", "Developer"]:
        return error("Invalid role.")

    if User.query.filter_by(email=email).first():
        return error("Email already registered.")

    user = User(name=name, email=email, role=role)
    user.set_password(password)

    db.session.add(user)
    db.session.commit()

    login_user(user)

    return jsonify({
        "success": True,
        "message": "Registration successful.",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "role": user.role
        }
    }), 201


@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    user = User.query.filter_by(email=email).first()

    if not user or not user.check_password(password):
        return error("Invalid email or password.", 401)

    login_user(user)

    return jsonify({
        "success": True,
        "message": "Login successful.",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "role": user.role
        }
    })


@app.route("/api/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    return jsonify({"success": True, "message": "Logged out."})


@app.route("/api/me")
@login_required
def me():
    return jsonify({
        "id": current_user.id,
        "name": current_user.name,
        "email": current_user.email,
        "role": current_user.role
    })


with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(debug=True)
