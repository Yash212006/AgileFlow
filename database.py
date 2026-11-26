
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(30), default="Developer")

    def set_password(self, password):
        self.password = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password, password)


class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    owner_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    owner = db.relationship("User", backref="projects")


class Story(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    priority = db.Column(db.String(30), default="Medium")
    points = db.Column(db.Integer, default=1)
    status = db.Column(db.String(30), default="Backlog")
    project_id = db.Column(db.Integer, db.ForeignKey("project.id"), nullable=False)

    project = db.relationship("Project", backref="stories")


class Sprint(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    goal = db.Column(db.Text)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(30), default="Planned")
    project_id = db.Column(db.Integer, db.ForeignKey("project.id"), nullable=False)

    project = db.relationship("Project", backref="sprints")


class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(30), default="To Do")
    assigned_to = db.Column(db.Integer, db.ForeignKey("user.id"))
    story_id = db.Column(db.Integer, db.ForeignKey("story.id"), nullable=False)
    sprint_id = db.Column(db.Integer, db.ForeignKey("sprint.id"))

    assignee = db.relationship("User", backref="assigned_tasks")
    story = db.relationship("Story", backref="tasks")
    sprint = db.relationship("Sprint", backref="tasks")


class Retrospective(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sprint_id = db.Column(db.Integer, db.ForeignKey("sprint.id"), nullable=False)
    went_well = db.Column(db.Text)
    went_wrong = db.Column(db.Text)
    improvements = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    sprint = db.relationship("Sprint", backref="retrospectives")
