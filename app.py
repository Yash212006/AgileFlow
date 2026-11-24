
from flask import Flask, request, jsonify, render_template, redirect, url_for
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from database import db, User, Project, Story, Sprint, Task, Retrospective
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


def get_project(project_id):
    return db.session.get(Project, project_id)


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


# USER MANAGEMENT

@app.route("/api/users", methods=["GET"])
@login_required
def users():
    result = User.query.all()
    return jsonify([{
        "id": u.id,
        "name": u.name,
        "email": u.email,
        "role": u.role
    } for u in result])


# PROJECT MANAGEMENT

@app.route("/api/projects", methods=["GET", "POST"])
@login_required
def projects():
    if request.method == "POST":
        if current_user.role != "Product Owner":
            return error("Access denied: Only Product Owners can create new projects.", 403)

        data = request.get_json(silent=True) or {}
        name = data.get("name", "").strip()

        if not name:
            return error("Project name is required.")

        project = Project(
            name=name,
            description=data.get("description", ""),
            owner_id=current_user.id
        )

        db.session.add(project)
        db.session.commit()

        return jsonify({
            "success": True,
            "id": project.id,
            "name": project.name
        }), 201

    result = Project.query.order_by(Project.created_at.desc()).all()

    return jsonify([{
        "id": p.id,
        "name": p.name,
        "description": p.description,
        "created_at": p.created_at.isoformat(),
        "owner": p.owner.name if p.owner else "Unknown",
        "owner_role": p.owner.role if p.owner else ""
    } for p in result])


# USER STORIES / PRODUCT BACKLOG

@app.route("/api/projects/<int:project_id>/stories", methods=["GET", "POST"])
@login_required
def stories(project_id):
    project = get_project(project_id)

    if not project:
        return error("Project not found.", 404)

    if request.method == "POST":
        if current_user.role != "Product Owner":
            return error("Access denied: Only Product Owners can add user stories.", 403)

        data = request.get_json(silent=True) or {}
        title = data.get("title", "").strip()
        points = data.get("points", 1)

        if not title:
            return error("Story title is required.")

        try:
            points = int(points)
            if points < 1 or points > 100:
                return error("Story points must be between 1 and 100.")
        except (ValueError, TypeError):
            return error("Story points must be a number.")

        priority = data.get("priority", "Medium")

        if priority not in ["Low", "Medium", "High", "Critical"]:
            return error("Invalid priority.")

        story = Story(
            title=title,
            description=data.get("description", ""),
            priority=priority,
            points=points,
            project_id=project.id
        )

        db.session.add(story)
        db.session.commit()

        return jsonify({
            "success": True,
            "id": story.id,
            "message": "User story created."
        }), 201

    result = Story.query.filter_by(project_id=project.id).all()

    return jsonify([{
        "id": s.id,
        "title": s.title,
        "description": s.description,
        "priority": s.priority,
        "points": s.points,
        "status": s.status
    } for s in result])


with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(debug=True)
