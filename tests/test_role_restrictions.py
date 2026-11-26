import pytest
from tests.conftest import register_user, login_user


def setup_workspace(client):
    """Sets up a PO, SM, Dev and an initial Project and Story created by PO."""
    # 1. Product Owner registers, logs in, creates project & story
    register_user(client, email="po@agile.com", name="Alice PO", role="Product Owner")
    login_user(client, email="po@agile.com")
    proj_resp = client.post("/api/projects", json={"name": "Workspace Project", "description": "Core app"})
    assert proj_resp.status_code == 201
    project_id = proj_resp.get_json()["id"]

    story_resp = client.post(f"/api/projects/{project_id}/stories", json={
        "title": "User Authentication",
        "description": "As a user I want to log in",
        "priority": "High",
        "points": 5
    })
    assert story_resp.status_code == 201
    story_id = story_resp.get_json()["id"]
    client.post("/api/logout")

    # 2. Scrum Master registers
    register_user(client, email="sm@agile.com", name="Bob SM", role="Scrum Master")

    # 3. Developer registers
    register_user(client, email="dev@agile.com", name="Charlie Dev", role="Developer")

    return project_id, story_id


def test_product_owner_role_restrictions(client):
    project_id, story_id = setup_workspace(client)

    # Log in as Product Owner
    login_user(client, email="po@agile.com")

    # PO can create project
    res = client.post("/api/projects", json={"name": "Another Project"})
    assert res.status_code == 201

    # PO can add story
    res = client.post(f"/api/projects/{project_id}/stories", json={"title": "Dashboard Story", "points": 3})
    assert res.status_code == 201

    # PO has access to EVERYTHING:
    # 1. PO can create sprint
    res = client.post(f"/api/projects/{project_id}/sprints", json={
        "name": "Sprint 1", "start_date": "2026-12-01", "end_date": "2026-12-14"
    })
    assert res.status_code == 201
    sprint_id = res.get_json()["id"]

    # 2. PO can update sprint status
    res = client.patch(f"/api/sprints/{sprint_id}", json={"status": "Active"})
    assert res.status_code == 200

    # 3. PO can create task
    res = client.post("/api/tasks", json={"title": "Dev task", "story_id": story_id, "sprint_id": sprint_id})
    assert res.status_code == 201
    task_id = res.get_json()["id"]

    # 4. PO can update task status
    res = client.patch(f"/api/tasks/{task_id}", json={"status": "In Progress"})
    assert res.status_code == 200

    # 5. PO can save retrospective
    res = client.post(f"/api/sprints/{sprint_id}/retrospective", json={
        "went_well": "Product launched smoothly",
        "went_wrong": "Minor bug on edge cases",
        "improvements": "Better automated testing"
    })
    assert res.status_code == 201


def test_scrum_master_role_restrictions(client):
    project_id, story_id = setup_workspace(client)

    # Log in as Scrum Master
    login_user(client, email="sm@agile.com")

    # SM CANNOT create project (403)
    res = client.post("/api/projects", json={"name": "Forbidden Project"})
    assert res.status_code == 403
    assert "Product Owner" in res.get_json()["message"]

    # SM CANNOT create user story (403)
    res = client.post(f"/api/projects/{project_id}/stories", json={"title": "Forbidden Story", "points": 3})
    assert res.status_code == 403
    assert "Product Owner" in res.get_json()["message"]

    # SM CAN create sprint (201)
    res = client.post(f"/api/projects/{project_id}/sprints", json={
        "name": "Sprint 1", "start_date": "2026-12-01", "end_date": "2026-12-14"
    })
    assert res.status_code == 201
    sprint_id = res.get_json()["id"]

    # SM CAN update sprint status (200)
    res = client.patch(f"/api/sprints/{sprint_id}", json={"status": "Active"})
    assert res.status_code == 200

    # SM CAN save retrospective (201)
    res = client.post(f"/api/sprints/{sprint_id}/retrospective", json={
        "went_well": "Good collaboration",
        "went_wrong": "Underestimated points",
        "improvements": "Refine backlog earlier"
    })
    assert res.status_code == 201

    # SM CANNOT create task (403)
    res = client.post("/api/tasks", json={"title": "Dev task", "story_id": story_id})
    assert res.status_code == 403
    assert "Developer" in res.get_json()["message"]


def test_developer_role_restrictions(client):
    project_id, story_id = setup_workspace(client)

    # First, create and activate a sprint as SM so tasks can be tested
    login_user(client, email="sm@agile.com")
    sprint_res = client.post(f"/api/projects/{project_id}/sprints", json={
        "name": "Sprint 1", "start_date": "2026-12-01", "end_date": "2026-12-14"
    })
    sprint_id = sprint_res.get_json()["id"]
    client.patch(f"/api/sprints/{sprint_id}", json={"status": "Active"})
    client.post("/api/logout")

    # Log in as Developer
    login_user(client, email="dev@agile.com")

    # Developer CANNOT create project (403)
    res = client.post("/api/projects", json={"name": "Dev Project"})
    assert res.status_code == 403
    assert "Product Owner" in res.get_json()["message"]

    # Developer CANNOT create story (403)
    res = client.post(f"/api/projects/{project_id}/stories", json={"title": "Dev Story", "points": 2})
    assert res.status_code == 403
    assert "Product Owner" in res.get_json()["message"]

    # Developer CANNOT create sprint (403)
    res = client.post(f"/api/projects/{project_id}/sprints", json={
        "name": "Sprint 2", "start_date": "2026-12-15", "end_date": "2026-12-28"
    })
    assert res.status_code == 403
    assert "Scrum Master" in res.get_json()["message"]

    # Developer CANNOT update sprint status (403)
    res = client.patch(f"/api/sprints/{sprint_id}", json={"status": "Completed"})
    assert res.status_code == 403

    # Developer CANNOT submit retrospective (403)
    res = client.post(f"/api/sprints/{sprint_id}/retrospective", json={"went_well": "Did coding"})
    assert res.status_code == 403

    # Developer CAN create task in active sprint (201)
    res = client.post("/api/tasks", json={
        "title": "Build login form",
        "story_id": story_id,
        "sprint_id": sprint_id
    })
    assert res.status_code == 201
    task_id = res.get_json()["id"]

    # Developer CAN update task status (200)
    res = client.patch(f"/api/tasks/{task_id}", json={"status": "In Progress"})
    assert res.status_code == 200
    assert res.get_json()["success"] is True


def test_shared_read_access(client):
    project_id, story_id = setup_workspace(client)

    # Create sprint and retro as SM
    login_user(client, email="sm@agile.com")
    sprint_id = client.post(f"/api/projects/{project_id}/sprints", json={
        "name": "Sprint 1", "start_date": "2026-12-01", "end_date": "2026-12-14"
    }).get_json()["id"]
    client.patch(f"/api/sprints/{sprint_id}", json={"status": "Active"})
    client.post(f"/api/sprints/{sprint_id}/retrospective", json={"went_well": "Great kickoff"})
    client.post("/api/logout")

    # Create task as Dev
    login_user(client, email="dev@agile.com")
    client.post("/api/tasks", json={"title": "Implement API", "story_id": story_id, "sprint_id": sprint_id})
    client.post("/api/logout")

    # Any role (e.g. Developer) can read all data
    login_user(client, email="dev@agile.com")
    assert client.get("/api/projects").status_code == 200
    assert client.get(f"/api/projects/{project_id}/stories").status_code == 200
    assert client.get(f"/api/projects/{project_id}/sprints").status_code == 200
    assert client.get("/api/tasks").status_code == 200
    assert client.get(f"/api/sprints/{sprint_id}/retrospective").status_code == 200
    assert client.get(f"/api/projects/{project_id}/dashboard").status_code == 200
    assert client.get("/api/users").status_code == 200


def test_task_can_only_be_added_in_active_sprint(client):
    project_id, story_id = setup_workspace(client)

    login_user(client, email="dev@agile.com")
    # 1. No sprint exists -> 400
    res = client.post("/api/tasks", json={"title": "Task without sprint", "story_id": story_id})
    assert res.status_code == 400
    assert "active sprint" in res.get_json()["message"].lower()

    client.post("/api/logout")

    # Create a planned sprint as SM
    login_user(client, email="sm@agile.com")
    sprint_res = client.post(f"/api/projects/{project_id}/sprints", json={
        "name": "Planned Sprint", "start_date": "2026-12-01", "end_date": "2026-12-14"
    })
    sprint_id = sprint_res.get_json()["id"]
    client.post("/api/logout")

    login_user(client, email="dev@agile.com")
    # 2. Sprint is Planned (not Active) -> 400
    res = client.post("/api/tasks", json={
        "title": "Task in planned sprint",
        "story_id": story_id,
        "sprint_id": sprint_id
    })
    assert res.status_code == 400
    assert "active sprint" in res.get_json()["message"].lower()

    client.post("/api/logout")

    # 3. Activate the sprint as SM
    login_user(client, email="sm@agile.com")
    client.patch(f"/api/sprints/{sprint_id}", json={"status": "Active"})
    client.post("/api/logout")

    # 4. Adding task in Active sprint -> 201
    login_user(client, email="dev@agile.com")
    res = client.post("/api/tasks", json={
        "title": "Task in active sprint",
        "story_id": story_id,
        "sprint_id": sprint_id
    })
    assert res.status_code == 201
    assert res.get_json()["success"] is True
