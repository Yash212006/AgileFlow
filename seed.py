from datetime import datetime, date, timedelta
from app import app
from database import db, User, Project, Story, Sprint, Task, Retrospective


def seed_database():
    with app.app_context():
        print("Seeding database...")

        # 1. Users
        users_to_create = [
            {
                "name": "Sampada Sharma",
                "email": "sampadasharma555@gmail.com",
                "role": "Scrum Master",
                "password": "password123"
            },
            {
                "name": "Alice Chen",
                "email": "po@agileflow.com",
                "role": "Product Owner",
                "password": "password123"
            },
            {
                "name": "Bob Miller",
                "email": "sm@agileflow.com",
                "role": "Scrum Master",
                "password": "password123"
            },
            {
                "name": "Charlie Davis",
                "email": "dev@agileflow.com",
                "role": "Developer",
                "password": "password123"
            }
        ]

        users = {}
        for u_data in users_to_create:
            existing = User.query.filter_by(email=u_data["email"]).first()
            if not existing:
                u = User(name=u_data["name"], email=u_data["email"], role=u_data["role"])
                u.set_password(u_data["password"])
                db.session.add(u)
                db.session.commit()
                users[u.email] = u
                print(f"Created user: {u.name} ({u.role})")
            else:
                existing.set_password(u_data["password"])
                db.session.commit()
                users[u_data["email"]] = existing

        # Also get any existing users in the db (e.g. Yash Saraswat)
        all_devs = User.query.filter_by(role="Developer").all()
        po_user = users["po@agileflow.com"]
        sm_user = users["sm@agileflow.com"]
        primary_dev = all_devs[0] if all_devs else users["dev@agileflow.com"]
        secondary_dev = all_devs[1] if len(all_devs) > 1 else users["dev@agileflow.com"]

        # 2. Project 1: AgileFlow Platform
        proj1 = Project.query.filter_by(name="AgileFlow Platform").first()
        if not proj1:
            proj1 = Project(
                name="AgileFlow Platform",
                description="Next-generation agile management and real-time sprint tracking system.",
                owner_id=po_user.id,
                created_at=datetime.utcnow() - timedelta(days=21)
            )
            db.session.add(proj1)
            db.session.commit()
            print("Created Project: AgileFlow Platform")

            # Sprints for Project 1
            today = date.today()
            sprint1 = Sprint(
                name="Sprint 1 - Foundation & Auth",
                goal="Establish core authentication, workspace projects, and RBAC authorization.",
                start_date=today - timedelta(days=21),
                end_date=today - timedelta(days=7),
                status="Completed",
                project_id=proj1.id
            )
            sprint2 = Sprint(
                name="Sprint 2 - Kanban & Analytics",
                goal="Deliver dynamic Kanban board, sprint progress tracking, and burndown analytics.",
                start_date=today - timedelta(days=6),
                end_date=today + timedelta(days=8),
                status="Active",
                project_id=proj1.id
            )
            sprint3 = Sprint(
                name="Sprint 3 - Integrations & Export",
                goal="Implement automated PDF/CSV summary reports, webhooks, and team velocity metrics.",
                start_date=today + timedelta(days=9),
                end_date=today + timedelta(days=23),
                status="Planned",
                project_id=proj1.id
            )
            db.session.add_all([sprint1, sprint2, sprint3])
            db.session.commit()

            # Retrospective for Sprint 1
            retro = Retrospective(
                sprint_id=sprint1.id,
                went_well="Delivered core user authentication, secure sessions, and database models ahead of schedule.",
                went_wrong="Initial story point estimation was slightly optimistic for database migration tasks.",
                improvements="Conduct detailed backlog grooming before sprint planning and enforce daily 10-minute standups."
            )
            db.session.add(retro)
            db.session.commit()

            # User Stories for Project 1
            story1 = Story(
                title="User Authentication & RBAC Permissions",
                description="As a team member, I want secure authentication with role-based restrictions so that each member operates within their responsibilities.",
                priority="Critical",
                points=5,
                status="Done",
                project_id=proj1.id
            )
            story2 = Story(
                title="Interactive Kanban Workflow",
                description="As a developer, I want a multi-stage Kanban board to move tasks between To Do, In Progress, Review, and Done seamlessly.",
                priority="High",
                points=8,
                status="In Progress",
                project_id=proj1.id
            )
            story3 = Story(
                title="Sprint Lifecycle Management",
                description="As a scrum master, I want to create, start, and complete sprints to keep iterations structured and timeboxed.",
                priority="High",
                points=5,
                status="In Progress",
                project_id=proj1.id
            )
            story4 = Story(
                title="Agile Analytics & Story Points Distribution",
                description="As a product owner, I want visual charts of task distribution and sprint velocity to gauge team delivery health.",
                priority="Medium",
                points=5,
                status="Backlog",
                project_id=proj1.id
            )
            story5 = Story(
                title="Automated Sprint Retrospective Archive",
                description="As a scrum master, I want to record sprint retrospectives and review historical lessons learned for continuous improvement.",
                priority="Medium",
                points=3,
                status="Backlog",
                project_id=proj1.id
            )
            db.session.add_all([story1, story2, story3, story4, story5])
            db.session.commit()

            # Tasks for Project 1
            tasks_p1 = [
                # Story 1 (Sprint 1)
                Task(title="Design SQLAlchemy database schema", description="Set up User, Project, Story, Sprint, and Task models", status="Done", assigned_to=primary_dev.id, story_id=story1.id, sprint_id=sprint1.id),
                Task(title="Implement password hashing and session management", description="Use Werkzeug security and Flask-Login integration", status="Done", assigned_to=secondary_dev.id, story_id=story1.id, sprint_id=sprint1.id),
                Task(title="Build Role-Based Access Control decorator", description="Restructure endpoints with 403 Forbidden validation for PO, SM, and Dev", status="Done", assigned_to=primary_dev.id, story_id=story1.id, sprint_id=sprint1.id),

                # Story 2 (Sprint 2 - Active)
                Task(title="Create responsive Kanban columns layout", description="Build styled columns for To Do, In Progress, Review, and Done", status="Done", assigned_to=primary_dev.id, story_id=story2.id, sprint_id=sprint2.id),
                Task(title="Build task status transition PATCH endpoint", description="Handle status changes with real-time UI notifications", status="In Progress", assigned_to=secondary_dev.id, story_id=story2.id, sprint_id=sprint2.id),
                Task(title="Implement task assignee selector and team member lookup", description="Connect /api/users to dynamic dropdown on Kanban card creation", status="Review", assigned_to=primary_dev.id, story_id=story2.id, sprint_id=sprint2.id),
                Task(title="Add drag-and-drop animation feedback", description="Refine CSS transitions when moving cards between workflow columns", status="To Do", assigned_to=secondary_dev.id, story_id=story2.id, sprint_id=sprint2.id),

                # Story 3 (Sprint 2 - Active)
                Task(title="Enforce single-active-sprint validation rule", description="Prevent starting a second active sprint in the same project", status="Done", assigned_to=primary_dev.id, story_id=story3.id, sprint_id=sprint2.id),
                Task(title="Build sprint completion handler", description="Close active iteration and calculate completed story points", status="In Progress", assigned_to=primary_dev.id, story_id=story3.id, sprint_id=sprint2.id),

                # Story 4 (Sprint 3 / Backlog)
                Task(title="Implement Chart.js velocity calculation", description="Aggregate story points for all completed sprint tasks", status="To Do", assigned_to=secondary_dev.id, story_id=story4.id, sprint_id=sprint3.id),
                Task(title="Configure task distribution donut chart", description="Display current task proportion across 4 workflow states", status="To Do", assigned_to=primary_dev.id, story_id=story4.id, sprint_id=sprint3.id)
            ]
            db.session.add_all(tasks_p1)
            db.session.commit()
            print("Created Sprint 1, 2, 3 and tasks for AgileFlow Platform")

        # 3. Project 2: CampusConnect Mobile App
        proj2 = Project.query.filter_by(name="CampusConnect Mobile App").first()
        if not proj2:
            proj2 = Project(
                name="CampusConnect Mobile App",
                description="Campus community mobile hub for study groups, campus club events, and peer mentoring.",
                owner_id=po_user.id,
                created_at=datetime.utcnow() - timedelta(days=10)
            )
            db.session.add(proj2)
            db.session.commit()
            print("Created Project: CampusConnect Mobile App")

            today = date.today()
            cc_sprint = Sprint(
                name="Sprint 1 - Student Onboarding",
                goal="Launch student authentication, .edu email verification, and event discovery feed.",
                start_date=today - timedelta(days=4),
                end_date=today + timedelta(days=10),
                status="Active",
                project_id=proj2.id
            )
            db.session.add(cc_sprint)
            db.session.commit()

            cc_story1 = Story(
                title="Student Profile & University Verification",
                description="As a student, I want to verify my university email to join campus-only study channels.",
                priority="High",
                points=5,
                status="In Progress",
                project_id=proj2.id
            )
            cc_story2 = Story(
                title="Campus Events Discovery & RSVP Feed",
                description="As a student, I want to browse club events and RSVP so I can organize my calendar.",
                priority="High",
                points=8,
                status="In Progress",
                project_id=proj2.id
            )
            db.session.add_all([cc_story1, cc_story2])
            db.session.commit()

            cc_tasks = [
                Task(title="Implement .edu email domain validation", description="Regex verification and one-time passcode confirmation", status="Done", assigned_to=primary_dev.id, story_id=cc_story1.id, sprint_id=cc_sprint.id),
                Task(title="Build profile details and major/year selector", description="Form inputs for student graduation year and department", status="In Progress", assigned_to=secondary_dev.id, story_id=cc_story1.id, sprint_id=cc_sprint.id),
                Task(title="Campus event card UI with RSVP button", description="Display date, venue, organizer badge, and attendee count", status="Review", assigned_to=primary_dev.id, story_id=cc_story2.id, sprint_id=cc_sprint.id),
                Task(title="RSVP counter and Google Calendar link export", description="Allow saving event to device calendar with 1-click", status="To Do", assigned_to=secondary_dev.id, story_id=cc_story2.id, sprint_id=cc_sprint.id)
            ]
            db.session.add_all(cc_tasks)
            db.session.commit()
            print("Created Sprints and tasks for CampusConnect Mobile App")

        print("Database seeding completed successfully!")


if __name__ == "__main__":
    seed_database()
