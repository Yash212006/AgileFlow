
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


# SPRINT MANAGEMENT

@app.route("/api/projects/<int:project_id>/sprints", methods=["GET", "POST"])
@login_required
def sprints(project_id):
    project = get_project(project_id)

    if not project:
        return error("Project not found.", 404)

    if request.method == "POST":
        if current_user.role not in ["Scrum Master", "Product Owner"]:
            return error("Access denied: Only Scrum Masters and Product Owners can create sprints.", 403)

        data = request.get_json(silent=True) or {}

        try:
            start = datetime.strptime(data["start_date"], "%Y-%m-%d").date()
            end = datetime.strptime(data["end_date"], "%Y-%m-%d").date()
        except (KeyError, ValueError, TypeError):
            return error("Provide valid start_date and end_date (YYYY-MM-DD).")

        name = data.get("name", "").strip()

        if not name:
            return error("Sprint name is required.")

        if end < start:
            return error("End date cannot be before start date.")

        sprint = Sprint(
            name=name,
            goal=data.get("goal", ""),
            start_date=start,
            end_date=end,
            project_id=project.id
        )

        db.session.add(sprint)
        db.session.commit()

        return jsonify({
            "success": True,
            "id": sprint.id,
            "message": "Sprint created."
        }), 201

    result = Sprint.query.filter_by(project_id=project.id).all()

    return jsonify([{
        "id": s.id,
        "name": s.name,
        "goal": s.goal,
        "start_date": s.start_date.isoformat(),
        "end_date": s.end_date.isoformat(),
        "status": s.status
    } for s in result])


@app.route("/api/sprints/<int:sprint_id>", methods=["PATCH"])
@login_required
def update_sprint(sprint_id):
    if current_user.role not in ["Scrum Master", "Product Owner"]:
        return error("Access denied: Only Scrum Masters and Product Owners can update sprint status.", 403)

    sprint = db.session.get(Sprint, sprint_id)
    if not sprint:
        return error("Sprint not found.", 404)

    data = request.get_json() or {}
    status = data.get("status")

    allowed_statuses = ["Planned", "Active", "Completed"]

    if status not in allowed_statuses:
        return error("Invalid sprint status.")

    if status == "Active":
        active_sprint = Sprint.query.filter_by(
            project_id=sprint.project_id,
            status="Active"
        ).first()

        if active_sprint and active_sprint.id != sprint.id:
            return error("Another sprint is already active.")

    sprint.status = status
    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Sprint status updated successfully",
        "sprint_id": sprint.id,
        "status": sprint.status
    }), 200


# TASK MANAGEMENT

@app.route("/api/tasks", methods=["GET", "POST"])
@login_required
def tasks():
    if request.method == "POST":
        if current_user.role not in ["Developer", "Product Owner"]:
            return error("Access denied: Only Developers and Product Owners can create tasks.", 403)

        data = request.get_json(silent=True) or {}

        title = data.get("title", "").strip()

        if not title:
            return error("Task title is required.")

        try:
            story_id = int(data["story_id"])
        except (KeyError, ValueError, TypeError):
            return error("A valid story_id is required.")

        story = db.session.get(Story, story_id)

        if not story or not get_project(story.project_id):
            return error("Story not found.", 404)

        # Check for active sprint in this project
        active_sprint = Sprint.query.filter_by(
            project_id=story.project_id,
            status="Active"
        ).first()

        if not active_sprint:
            return error("Tasks can only be added to an active sprint. Please start a sprint first.", 400)

        sprint_id = data.get("sprint_id")
        if sprint_id is not None and sprint_id != "":
            try:
                sprint_id_int = int(sprint_id)
            except (ValueError, TypeError):
                return error("Invalid sprint ID.")

            if sprint_id_int != active_sprint.id:
                target_sprint = db.session.get(Sprint, sprint_id_int)
                if target_sprint and target_sprint.project_id == story.project_id:
                    return error(f"Tasks can only be added to an active sprint. Sprint '{target_sprint.name}' is currently {target_sprint.status.lower()}.", 400)
                return error("Tasks can only be added to the active sprint.", 400)

        sprint = active_sprint

        assigned_to = data.get("assigned_to")

        if assigned_to is not None and assigned_to != "":
            try:
                assigned_to = int(assigned_to)
            except (ValueError, TypeError):
                return error("Invalid assigned user ID.")

            if not db.session.get(User, assigned_to):
                return error("Assigned user not found.", 404)
        else:
            assigned_to = None

        task = Task(
            title=title,
            description=data.get("description", ""),
            story_id=story.id,
            sprint_id=sprint.id,
            assigned_to=assigned_to
        )

        db.session.add(task)
        db.session.commit()

        return jsonify({
            "success": True,
            "id": task.id,
            "message": "Task created."
        }), 201

    result = Task.query.all()

    return jsonify([{
        "id": t.id,
        "title": t.title,
        "description": t.description,
        "status": t.status,
        "story_id": t.story_id,
        "sprint_id": t.sprint_id,
        "assigned_to": t.assigned_to,
        "assignee": t.assignee.name if t.assignee else None
    } for t in result])


@app.route("/api/tasks/<int:task_id>", methods=["PATCH"])
@login_required
def update_task(task_id):
    if current_user.role not in ["Developer", "Product Owner"]:
        return error("Access denied: Only Developers and Product Owners can update task status or assignments.", 403)

    task = db.session.get(Task, task_id)

    if not task:
        return error("Task not found.", 404)

    data = request.get_json(silent=True) or {}

    if "status" in data:
        if data["status"] not in ["To Do", "In Progress", "Review", "Done"]:
            return error("Invalid task status.")

        task.status = data["status"]

    if "assigned_to" in data:
        user_id = data["assigned_to"]

        if user_id is None or user_id == "":
            task.assigned_to = None
        else:
            try:
                user_id = int(user_id)
            except (ValueError, TypeError):
                return error("Invalid user ID.")

            if not db.session.get(User, user_id):
                return error("Assigned user not found.", 404)

            task.assigned_to = user_id

    db.session.commit()

    return jsonify({"success": True, "message": "Task updated."})


# SPRINT RETROSPECTIVE

@app.route("/api/sprints/<int:sprint_id>/retrospective", methods=["GET", "POST"])
@login_required
def retrospective(sprint_id):
    sprint = db.session.get(Sprint, sprint_id)

    if not sprint:
        return error("Sprint not found.", 404)

    if request.method == "POST":
        if current_user.role not in ["Scrum Master", "Product Owner"]:
            return error("Access denied: Only Scrum Masters and Product Owners can submit sprint retrospectives.", 403)

        data = request.get_json(silent=True) or {}

        record = Retrospective(
            sprint_id=sprint.id,
            went_well=data.get("went_well", ""),
            went_wrong=data.get("went_wrong", ""),
            improvements=data.get("improvements", "")
        )

        db.session.add(record)
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Retrospective saved."
        }), 201

    return jsonify([{
        "id": r.id,
        "went_well": r.went_well,
        "went_wrong": r.went_wrong,
        "improvements": r.improvements,
        "created_at": r.created_at.isoformat()
    } for r in sprint.retrospectives])


# DASHBOARD ANALYTICS

@app.route("/api/projects/<int:project_id>/dashboard")
@login_required
def dashboard(project_id):
    project = get_project(project_id)

    if not project:
        return error("Project not found.", 404)

    tasks_list = Task.query.join(Story).filter(
        Story.project_id == project.id
    ).all()

    total = len(tasks_list)
    done = sum(1 for t in tasks_list if t.status == "Done")

    stories = Story.query.filter_by(project_id=project.id).all()
    sprints_list = Sprint.query.filter_by(project_id=project.id).all()

    return jsonify({
        "project": project.name,
        "total_stories": len(stories),
        "total_sprints": len(sprints_list),
        "total_tasks": total,
        "completed_tasks": done,
        "remaining_tasks": total - done,
        "completion_percentage": round(done / total * 100, 2) if total else 0,
        "total_story_points": sum(s.points for s in stories)
    })


# DATABASE INITIALIZATION

with app.app_context():
    db.create_all()
    # Auto-seed initial demo workspace if empty and not in test mode
    if not os.environ.get("AGILEFLOW_DB_URI", "").startswith("sqlite:///:memory:"):
        try:
            if Project.query.first() is None:
                from seed import seed_database
                seed_database()
        except Exception as e:
            print(f"Auto-seed check: {e}")


if __name__ == "__main__":
    app.run(debug=True, port=5000)
