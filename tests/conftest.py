import os
os.environ["AGILEFLOW_DB_URI"] = "sqlite:///:memory:"

import pytest
from app import app as flask_app
from database import db


@pytest.fixture
def app():
    flask_app.config.update({
        "TESTING": True,
        "WTF_CSRF_ENABLED": False
    })
    with flask_app.app_context():
        db.create_all()
        yield flask_app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def register_user(client, email="user@example.com", password="password123", name="Test User", role="Developer"):
    return client.post("/api/register", json={
        "name": name,
        "email": email,
        "password": password,
        "role": role
    })


def login_user(client, email="user@example.com", password="password123"):
    return client.post("/api/login", json={
        "email": email,
        "password": password
    })
