
let currentUser = null;
let selectedProject = null;
let projectsData = [];
let storiesData = [];
let sprintsData = [];
let tasksData = [];
let usersData = [];
let taskChart = null;
let burndownChart = null;
let pointsChart = null;

const $ = id => document.getElementById(id);

async function api(url, method = "GET", body = null) {
    const options = {
        method,
        credentials: "same-origin",
        headers: {"Content-Type": "application/json"}
    };
    if (body) options.body = JSON.stringify(body);

    const response = await fetch(url, options);
    const data = await response.json();

    if (!response.ok) throw new Error(data.message || data.error || "Something went wrong");
    return data;
}

function notify(message) {
    const toast = $("toast");
    toast.textContent = message;
    toast.classList.add("show");
    setTimeout(() => toast.classList.remove("show"), 2500);
}

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, c => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;",
        '"': "&quot;", "'": "&#39;"
    })[c]);
}

function showLogin() {
    $("loginScreen").classList.remove("d-none");
    $("appScreen").classList.add("d-none");
    if ($("loginBox")) $("loginBox").classList.remove("d-none");
    if ($("registerBox")) $("registerBox").classList.add("d-none");
    if ($("loginError")) $("loginError").classList.add("d-none");
}

function showApp() {
    $("loginScreen").classList.add("d-none");
    $("appScreen").classList.remove("d-none");
}

$("showRegister")?.addEventListener("click", e => {
    e.preventDefault();
    $("loginBox").classList.add("d-none");
    $("registerBox").classList.remove("d-none");
    $("loginError").classList.add("d-none");
});

$("showLogin")?.addEventListener("click", e => {
    e.preventDefault();
    $("registerBox").classList.add("d-none");
    $("loginBox").classList.remove("d-none");
    $("loginError").classList.add("d-none");
});

$("loginForm").addEventListener("submit", async e => {
    e.preventDefault();
    try {
        await api("/api/login", "POST", {
            email: $("loginEmail").value,
            password: $("loginPassword").value
        });
        $("loginError").classList.add("d-none");
        await initialize();
    } catch (err) {
        $("loginError").textContent = err.message;
        $("loginError").classList.remove("d-none");
    }
});

$("registerForm").addEventListener("submit", async e => {
    e.preventDefault();
    try {
        await api("/api/register", "POST", {
            name: $("regName").value,
            email: $("regEmail").value,
            password: $("regPassword").value,
            role: $("regRole").value
        });
        $("loginError").classList.add("d-none");
        notify("Account created successfully! Welcome to AgileFlow.");
        await initialize();
    } catch (err) {
        $("loginError").textContent = err.message;
        $("loginError").classList.remove("d-none");
    }
});

function applyRoleRestrictions() {
    if (!currentUser) return;
    const role = currentUser.role;

    const isPO = role === "Product Owner";
    const isSM = role === "Scrum Master";
    const isDev = role === "Developer";

    const userRoleElem = $("userRole");
    if (userRoleElem) {
        userRoleElem.textContent = role;
        userRoleElem.className = isPO ? "badge bg-primary-subtle text-primary border" :
                                isSM ? "badge bg-success-subtle text-success border" :
                                "badge bg-warning-subtle text-warning-emphasis border";
    }

    // Product Owner has full administrative access to all capabilities
    const canCreateProject = isPO;
    const canManageBacklog = isPO;
    const canManageSprints = isSM || isPO;
    const canManageTasks = isDev || isPO;
    const canManageRetro = isSM || isPO;

    const btnNewProject = $("btnNewProject");
    if (btnNewProject) btnNewProject.classList.toggle("d-none", !canCreateProject);

    const projectForm = $("projectForm");
    const projectNotice = $("projectRoleNotice");
    if (projectForm) projectForm.classList.toggle("d-none", !canCreateProject);
    if (projectNotice) projectNotice.classList.toggle("d-none", canCreateProject);

    const storyForm = $("storyForm");
    const storyNotice = $("storyRoleNotice");
    if (storyForm) storyForm.classList.toggle("d-none", !canManageBacklog);
    if (storyNotice) storyNotice.classList.toggle("d-none", canManageBacklog);

    const sprintForm = $("sprintForm");
    const sprintNotice = $("sprintRoleNotice");
    if (sprintForm) sprintForm.classList.toggle("d-none", !canManageSprints);
    if (sprintNotice) sprintNotice.classList.toggle("d-none", canManageSprints);

    const taskForm = $("taskForm");
    const taskNotice = $("taskRoleNotice");
    if (taskForm) taskForm.classList.toggle("d-none", !canManageTasks);
    if (taskNotice) taskNotice.classList.toggle("d-none", canManageTasks);

    const retroForm = $("retroForm");
    const retroNotice = $("retroRoleNotice");
    if (retroForm) retroForm.classList.toggle("d-none", !canManageRetro);
    if (retroNotice) retroNotice.classList.toggle("d-none", canManageRetro);
}

async function loadUsers() {
    try {
        usersData = await api("/api/users");
        const taskAssignee = $("taskAssignee");
        if (taskAssignee) {
            taskAssignee.innerHTML = '<option value="">Assignee (Optional)</option>' +
                usersData.map(u => `<option value="${u.id}">${escapeHTML(u.name)} (${escapeHTML(u.role)})</option>`).join("");
        }
    } catch (e) {
        console.error("Failed to load users:", e);
    }
}

async function initialize() {
    try {
        currentUser = await api("/api/me");
        showApp();

        $("userName").textContent = currentUser.name;
        $("welcomeName").textContent = currentUser.name;
        $("avatar").textContent = currentUser.name.charAt(0).toUpperCase();
        $("topAvatar").textContent = currentUser.name.charAt(0).toUpperCase();

        applyRoleRestrictions();
        await loadUsers();
        await loadProjects();
    } catch {
        showLogin();
    }
}

async function logout() {
    try {
        await api("/api/logout", "POST");
        selectedProject = null;
        showLogin();
    } catch (err) {
        notify(err.message);
    }
}

function showPage(page) {
    document.querySelectorAll(".page-section").forEach(s => s.classList.add("d-none"));
    document.querySelectorAll(".nav-link").forEach(n => n.classList.remove("active"));

    $("page-" + page).classList.remove("d-none");
    document.querySelector(`[data-page="${page}"]`).classList.add("active");

    const titles = {
        dashboard: "Overview", projects: "Projects",
        backlog: "Product Backlog", sprints: "Sprint Planning",
        kanban: "Kanban Board", analytics: "Agile Analytics",
        retro: "Sprint Retrospective"
    };

    $("pageTitle").textContent = titles[page];
    $("breadcrumb").textContent = titles[page].toUpperCase();

    if (selectedProject) {
        if (page === "backlog") loadStories();
        if (page === "sprints") loadSprints();
        if (page === "kanban") loadKanban();
        if (page === "analytics") loadAnalytics();
        if (page === "retro") loadRetro();
    }
}

document.querySelectorAll(".nav-link").forEach(link => {
    link.addEventListener("click", () => showPage(link.dataset.page));
});

async function loadProjects() {
    projectsData = await api("/api/projects");

    $("totalProjects").textContent = projectsData.length;

    $("projectList").innerHTML = projectsData.map(p => `
        <div class="col-md-4">
            <div class="project-card">
                <div class="stat-icon purple"><i class="bi bi-folder2-open"></i></div>
                <h5>${escapeHTML(p.name)}</h5>
                <p>${escapeHTML(p.description || "No description provided")}</p>
                <div class="d-flex justify-content-between align-items-center mt-3 pt-2 border-top">
                    <small class="text-secondary"><i class="bi bi-person me-1"></i>${escapeHTML(p.owner || "Team")} (${escapeHTML(p.owner_role || "")})</small>
                    <button class="btn btn-sm btn-primary" onclick="selectProject(${p.id})">
                        Open Project <i class="bi bi-arrow-right"></i>
                    </button>
                </div>
            </div>
        </div>
    `).join("") || '<p class="text-secondary">No projects created yet.</p>';

    $("noProject").classList.toggle("d-none", projectsData.length > 0);

    if (!selectedProject && projectsData.length) {
        await selectProject(projectsData[0].id);
    } else if (selectedProject) {
        const exists = projectsData.some(p => p.id === selectedProject);
        if (!exists) selectedProject = null;
    }

    if (!selectedProject) updateEmptyDashboard();
}

function updateEmptyDashboard() {
    ["totalSprints", "totalTasks", "completedTasks", "doneCount", "remainingCount"].forEach(id => $(id).textContent = "0");
    $("completion").textContent = "0%";
    if (taskChart) {
        taskChart.destroy();
        taskChart = null;
    }
    if (burndownChart) {
        burndownChart.destroy();
        burndownChart = null;
    }
    if (pointsChart) {
        pointsChart.destroy();
        pointsChart = null;
    }
}

async function selectProject(id) {
    selectedProject = id;
    await Promise.all([loadStories(), loadSprints(), loadKanban()]);
    await loadDashboard();
    notify("Project selected");
}

$("projectForm").addEventListener("submit", async e => {
    e.preventDefault();
    try {
        const p = await api("/api/projects", "POST", {
            name: $("projectName").value,
            description: $("projectDescription").value
        });
        $("projectForm").reset();
        await loadProjects();
        await selectProject(p.id);
        notify("Project created successfully");
    } catch (err) {
        notify(err.message);
    }
});

async function loadStories() {
    if (!selectedProject) return;

    storiesData = await api(`/api/projects/${selectedProject}/stories`);

    $("storyList").innerHTML = storiesData.map(s => `
        <tr>
            <td><strong>${escapeHTML(s.title)}</strong><br>
            <small class="text-secondary">${escapeHTML(s.description || "")}</small></td>
            <td><span class="priority priority-${escapeHTML(s.priority)}">${escapeHTML(s.priority)}</span></td>
            <td>${s.points}</td>
            <td>${escapeHTML(s.status)}</td>
            <td>
                ${currentUser && (currentUser.role === "Developer" || currentUser.role === "Product Owner") ?
                    `<button class="btn btn-sm btn-outline-primary" onclick="createTaskFromStory(${s.id})">Create Task</button>` :
                    `<span class="badge text-bg-light border text-secondary"><i class="bi bi-lock-fill me-1"></i>Dev only</span>`
                }
            </td>
        </tr>
    `).join("") || '<tr><td colspan="5">No user stories yet.</td></tr>';

    $("taskStory").innerHTML = storiesData.map(s =>
        `<option value="${s.id}">${escapeHTML(s.title)}</option>`
    ).join("");
}

$("storyForm").addEventListener("submit", async e => {
    e.preventDefault();
    if (!selectedProject) return notify("Create or select a project first");

    try {
        await api(`/api/projects/${selectedProject}/stories`, "POST", {
            title: $("storyTitle").value,
            description: $("storyDescription").value,
            priority: $("storyPriority").value,
            points: $("storyPoints").value
        });
        $("storyForm").reset();
        await loadStories();
        await loadDashboard();
        notify("User story added");
    } catch (err) {
        notify(err.message);
    }
});

function createTaskFromStory(id) {
    const activeSprint = sprintsData.find(s => s.status === "Active");
    if (!activeSprint) {
        return notify("Cannot create task: Tasks can only be added to an active sprint. Please start a sprint first!");
    }
    showPage("kanban");
    $("taskStory").value = id;
    $("taskTitle").focus();
}



async function loadSprints() {
    if (!selectedProject) return;

    sprintsData = await api(`/api/projects/${selectedProject}/sprints`);
    const allTasks = await api("/api/tasks");

    $("totalSprints").textContent = sprintsData.length;

    $("sprintList").innerHTML = sprintsData.map(s => {
        const sprintTasks = allTasks.filter(
            t => Number(t.sprint_id) === Number(s.id)
        );

        const completedTasks = sprintTasks.filter(
            t => t.status === "Done"
        ).length;

        const progress = sprintTasks.length
            ? Math.round((completedTasks / sprintTasks.length) * 100)
            : 0;

        return `
            <div class="col-md-4">
                <div class="sprint-card">
                    <div class="stat-icon blue"><i class="bi bi-calendar-week"></i></div>
                    <h5>${escapeHTML(s.name)}</h5>
                    <p>${escapeHTML(s.goal || "No sprint goal defined")}</p>
                    <p><i class="bi bi-calendar"></i> ${s.start_date} to ${s.end_date}</p>
                    <span class="badge text-bg-primary">${escapeHTML(s.status)}</span>

                    <div class="mt-3">
                        <div class="d-flex justify-content-between">
                            <small>Task Progress</small>
                            <small>${progress}%</small>
                        </div>
                        <div class="progress mt-1">
                            <div class="progress-bar bg-success"
                                role="progressbar"
                                style="width: ${progress}%"
                                aria-valuenow="${progress}"
                                aria-valuemin="0"
                                aria-valuemax="100">
                            </div>
                        </div>
                        <small class="text-secondary">
                            ${completedTasks} of ${sprintTasks.length} tasks completed
                        </small>
                    </div>

                    <div class="mt-3">
                        ${s.status === "Planned" ? (
                            currentUser && (currentUser.role === "Scrum Master" || currentUser.role === "Product Owner") ? `
                                <button class="btn btn-sm btn-success"
                                    onclick="updateSprintStatus(${s.id}, 'Active')">
                                    Start Sprint
                                </button>
                            ` : '<span class="badge text-bg-secondary"><i class="bi bi-lock-fill me-1"></i>Planned (SM/PO only)</span>'
                        ) : ""}

                        ${s.status === "Active" ? (
                            currentUser && (currentUser.role === "Scrum Master" || currentUser.role === "Product Owner") ? `
                                <button class="btn btn-sm btn-primary"
                                    onclick="updateSprintStatus(${s.id}, 'Completed')">
                                    Complete Sprint
                                </button>
                            ` : '<span class="badge text-bg-primary"><i class="bi bi-play-circle-fill me-1"></i>Active</span>'
                        ) : ""}

                        ${s.status === "Completed" ? `
                            <span class="text-success">
                                <i class="bi bi-check-circle-fill"></i> Sprint Finished
                            </span>
                        ` : ""}
                    </div>
                </div>
            </div>
        `;
    }).join("") || '<p class="text-secondary">No sprints created.</p>';

    const options = sprintsData.map(s =>
        `<option value="${s.id}">${escapeHTML(s.name)}</option>`
    ).join("");

    $("taskSprint").innerHTML = '<option value="">No sprint</option>' + options;
    $("retroSprint").innerHTML = options;
    await loadRetro();
}




async function updateSprintStatus(sprintId, status) {
    try {
        const result = await api(
            `/api/sprints/${sprintId}`,
            "PATCH",
            { status: status }
        );

        alert(result.message);
        await loadSprints();
        await loadDashboard();

    } catch (error) {
        alert(error.message || "Unable to update sprint.");
    }
}


$("sprintForm").addEventListener("submit", async e => {
    e.preventDefault();
    if (!selectedProject) return notify("Select a project first");

    try {
        await api(`/api/projects/${selectedProject}/sprints`, "POST", {
            name: $("sprintName").value,
            goal: $("sprintGoal").value,
            start_date: $("sprintStart").value,
            end_date: $("sprintEnd").value
        });
        $("sprintForm").reset();
        await loadSprints();
        await loadDashboard();
        notify("Sprint created successfully");
    } catch (err) {
        notify(err.message);
    }
});

$("taskForm").addEventListener("submit", async e => {
    e.preventDefault();
    if (!selectedProject) return notify("Select a project first");
    if (!storiesData.length) return notify("Create a user story first");

    const activeSprint = sprintsData.find(s => s.status === "Active");
    if (!activeSprint) {
        return notify("Tasks can only be added to an active sprint. Please start a sprint first!");
    }

    const body = {
        title: $("taskTitle").value,
        story_id: Number($("taskStory").value),
        sprint_id: activeSprint.id,
        assigned_to: $("taskAssignee").value ? Number($("taskAssignee").value) : null
    };

    try {
        await api("/api/tasks", "POST", body);
        $("taskForm").reset();
        await loadKanban();
        await loadDashboard();
        notify("Task created in active sprint");
    } catch (err) {
        notify(err.message);
    }
});

async function loadKanban() {
    if (!selectedProject) return;

    // Refresh sprints and tasks
    sprintsData = await api(`/api/projects/${selectedProject}/sprints`);
    tasksData = await api("/api/tasks");

    const activeSprint = sprintsData.find(s => s.status === "Active");
    const activeBadge = $("kanbanActiveSprintBadge");
    const warning = $("noActiveSprintWarning");
    const taskForm = $("taskForm");
    const taskSprint = $("taskSprint");

    const canManageTasks = currentUser && (currentUser.role === "Developer" || currentUser.role === "Product Owner");

    if (activeSprint) {
        if (activeBadge) {
            activeBadge.textContent = "Active: " + activeSprint.name;
            activeBadge.className = "badge bg-success";
        }
        if (warning) warning.classList.add("d-none");
        if (taskForm) taskForm.classList.toggle("d-none", !canManageTasks);
        if (taskSprint) {
            taskSprint.innerHTML = `<option value="${activeSprint.id}">Active: ${escapeHTML(activeSprint.name)}</option>`;
            taskSprint.value = activeSprint.id;
        }
    } else {
        if (activeBadge) {
            activeBadge.textContent = "No Active Sprint";
            activeBadge.className = "badge bg-warning text-dark";
        }
        if (warning) warning.classList.remove("d-none");
        if (taskForm) taskForm.classList.add("d-none");
        if (taskSprint) {
            taskSprint.innerHTML = `<option value="">No Active Sprint</option>`;
            taskSprint.value = "";
        }
    }

    const groups = {
        "To Do": "todoTasks",
        "In Progress": "progressTasks",
        "Review": "reviewTasks",
        "Done": "doneTasks"
    };

    const counters = {
        "To Do": "countTodo",
        "In Progress": "countProgress",
        "Review": "countReview",
        "Done": "countDone"
    };

    const projectStoryIds = new Set(storiesData.map(s => s.id));
    // Display tasks belonging to the active sprint
    const projectTasks = activeSprint
        ? tasksData.filter(t => projectStoryIds.has(t.story_id) && Number(t.sprint_id) === Number(activeSprint.id))
        : [];

    Object.entries(groups).forEach(([status, element]) => {
        const items = projectTasks.filter(t => t.status === status);

        $(element).innerHTML = items.map(t => `
            <div class="task-card">
                <strong>${escapeHTML(t.title)}</strong>
                <small>${escapeHTML(t.assignee || "Unassigned")}</small>
                ${currentUser && (currentUser.role === "Developer" || currentUser.role === "Product Owner") ? `
                    <select class="form-select" onchange="changeStatus(${t.id},this.value)">
                        ${["To Do","In Progress","Review","Done"].map(s =>
                            `<option ${s === t.status ? "selected" : ""}>${s}</option>`
                        ).join("")}
                    </select>
                ` : `
                    <span class="badge bg-secondary-subtle text-dark border w-100 py-1 mt-2 d-inline-block text-center">
                        <i class="bi bi-lock-fill me-1"></i>${escapeHTML(t.status)}
                    </span>
                `}
            </div>
        `).join("") || (activeSprint ? '' : '<p class="text-secondary small text-center my-3">No active sprint</p>');

        $(counters[status]).textContent = items.length;
    });
}

async function changeStatus(id, status) {
    try {
        await api(`/api/tasks/${id}`, "PATCH", {status});
        await loadKanban();
        await loadDashboard();
        notify("Task status updated");
    } catch (err) {
        notify(err.message);
    }
}

async function loadDashboard() {
    if (!selectedProject) return;

    const data = await api(`/api/projects/${selectedProject}/dashboard`);

    $("totalTasks").textContent = data.total_tasks;
    $("completedTasks").textContent = data.completed_tasks;
    $("doneCount").textContent = data.completed_tasks;
    $("remainingCount").textContent = data.remaining_tasks;
    $("completion").textContent = data.completion_percentage + "%";

    const projectTasks = tasksData.filter(t =>
        storiesData.some(s => s.id === t.story_id)
    );

    const counts = ["To Do", "In Progress", "Review", "Done"].map(
        status => projectTasks.filter(t => t.status === status).length
    );

    if (taskChart) taskChart.destroy();

    taskChart = new Chart($("taskChart"), {
        type: "doughnut",
        data: {
            labels: ["To Do", "In Progress", "Review", "Done"],
            datasets: [{
                data: counts,
                backgroundColor: ["#f2a65a", "#548bfa", "#a28cf4", "#35bd8b"],
                borderWidth: 0
            }]
        },
        options: {responsive: true, plugins: {legend: {position: "bottom"}}}
    });
}


async function loadAnalytics() {
    if (!selectedProject) return;

    const [dashboard, sprints, allTasks, stories] = await Promise.all([
        api(`/api/projects/${selectedProject}/dashboard`),
        api(`/api/projects/${selectedProject}/sprints`),
        api("/api/tasks"),
        api(`/api/projects/${selectedProject}/stories`)
    ]);

    sprintsData = sprints;
    storiesData = stories;

    const storyIds = new Set(stories.map(s => Number(s.id)));
    const sprintIds = new Set(sprints.map(s => Number(s.id)));

    tasksData = allTasks.filter(t =>
        storyIds.has(Number(t.story_id)) || sprintIds.has(Number(t.sprint_id))
    );

    // Render Sprint Burndown Line Chart
    renderBurndownChart();

    // Calculate completed story points for each sprint
    const completedPoints = sprints.map(sprint => {
        const sprintTasks = tasksData.filter(t =>
            Number(t.sprint_id) === Number(sprint.id)
        );

        return stories.reduce((total, story) => {
            const storyTasks = sprintTasks.filter(t =>
                Number(t.story_id) === Number(story.id)
            );

            // Count story points only when all its sprint tasks are Done
            if (
                storyTasks.length > 0 &&
                storyTasks.every(t => t.status === "Done")
            ) {
                total += Number(story.points) || 0;
            }

            return total;
        }, 0);
    });

    if (pointsChart) pointsChart.destroy();

    pointsChart = new Chart($("pointsChart"), {
        type: "bar",
        data: {
            labels: sprints.map(s => s.name),
            datasets: [{
                label: "Completed Story Points",
                data: completedPoints,
                backgroundColor: "#635bff",
                borderRadius: 6
            }]
        },
        options: {
            responsive: true,
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        precision: 0
                    }
                }
            },
            plugins: {
                legend: {
                    display: false
                }
            }
        }
    });

    $("velocityList").innerHTML = sprints.map((s, i) =>
        `<div class="d-flex justify-content-between border-bottom py-3">
            <span>${escapeHTML(s.name)}</span>
            <strong>${completedPoints[i]} points</strong>
        </div>`
    ).join("") || '<p class="text-secondary">Create sprints to track velocity.</p>';
}


function renderBurndownChart(targetSprintId = null) {
    const selectElem = $("burndownSprintSelect");
    const emptyState = $("burndownEmptyState");
    const emptyMsg = $("burndownEmptyMessage");
    const chartContainer = $("burndownChartContainer");
    const canvas = $("burndownChart");

    if (!selectElem || !canvas) return;

    if (!sprintsData || sprintsData.length === 0) {
        selectElem.innerHTML = '<option value="">No sprints available</option>';
        selectElem.disabled = true;
        if (emptyState && chartContainer) {
            emptyMsg.textContent = "No sprints created for this project yet.";
            emptyState.classList.remove("d-none");
            chartContainer.classList.add("d-none");
        }
        if (burndownChart) {
            burndownChart.destroy();
            burndownChart = null;
        }
        return;
    }

    selectElem.disabled = false;

    // Determine target sprint: explicit selection -> active sprint -> most recent sprint
    let currentSprint = null;
    if (targetSprintId) {
        currentSprint = sprintsData.find(s => Number(s.id) === Number(targetSprintId));
    }
    if (!currentSprint) {
        currentSprint = sprintsData.find(s => s.status === "Active") || sprintsData[sprintsData.length - 1];
    }

    // Populate dropdown
    selectElem.innerHTML = sprintsData.map(s => `
        <option value="${s.id}" ${Number(s.id) === Number(currentSprint.id) ? "selected" : ""}>
            ${escapeHTML(s.name)} (${s.status})
        </option>
    `).join("");

    selectElem.onchange = (e) => {
        renderBurndownChart(e.target.value);
    };

    // Filter tasks for the selected sprint
    const sprintTasks = tasksData.filter(t => Number(t.sprint_id) === Number(currentSprint.id));
    const totalTasks = sprintTasks.length;

    if (totalTasks === 0) {
        if (emptyState && chartContainer) {
            emptyMsg.textContent = `No tasks assigned to "${currentSprint.name}" yet. Add tasks to see burndown.`;
            emptyState.classList.remove("d-none");
            chartContainer.classList.add("d-none");
        }
        if (burndownChart) {
            burndownChart.destroy();
            burndownChart = null;
        }
        return;
    }

    if (emptyState && chartContainer) {
        emptyState.classList.add("d-none");
        chartContainer.classList.remove("d-none");
    }

    const completedTasks = sprintTasks.filter(t => t.status === "Done").length;

    // Parse start and end dates
    let startDate = new Date();
    let endDate = new Date();
    let sprintDurationDays = 10;

    if (currentSprint.start_date && currentSprint.end_date) {
        const [sY, sM, sD] = currentSprint.start_date.split("-").map(Number);
        const [eY, eM, eD] = currentSprint.end_date.split("-").map(Number);
        startDate = new Date(sY, sM - 1, sD);
        endDate = new Date(eY, eM - 1, eD);
        const diffMs = endDate.getTime() - startDate.getTime();
        sprintDurationDays = Math.max(1, Math.round(diffMs / (1000 * 60 * 60 * 24)));
    }

    const today = new Date();
    today.setHours(0, 0, 0, 0);
    const msPerDay = 24 * 60 * 60 * 1000;
    const elapsedDays = Math.round((today.getTime() - startDate.getTime()) / msPerDay);
    const currentDayIndex = Math.max(0, Math.min(sprintDurationDays, elapsedDays));

    const labels = [];
    const idealData = [];
    const actualData = [];

    for (let i = 0; i <= sprintDurationDays; i++) {
        const curDate = new Date(startDate.getTime() + i * msPerDay);
        const dateStr = curDate.toLocaleDateString(undefined, { month: "short", day: "numeric" });
        labels.push(`Day ${i} (${dateStr})`);

        // Ideal burndown decreases linearly from totalTasks to 0
        const ideal = Math.max(0, Number((totalTasks * (1 - i / sprintDurationDays)).toFixed(1)));
        idealData.push(ideal);

        // Actual remaining tasks
        if (currentSprint.status === "Planned") {
            if (i === 0) actualData.push(totalTasks);
            else actualData.push(null);
        } else if (currentSprint.status === "Completed") {
            const ratio = Math.min(1, Math.pow(i / sprintDurationDays, 1.1));
            const burned = completedTasks * ratio;
            actualData.push(Math.max(0, Math.round((totalTasks - burned) * 10) / 10));
        } else {
            // Active sprint: up to today's day
            if (i <= currentDayIndex) {
                if (currentDayIndex === 0) {
                    actualData.push(totalTasks);
                } else {
                    const ratio = i / currentDayIndex;
                    const burned = completedTasks * ratio;
                    actualData.push(Math.max(0, Math.round((totalTasks - burned) * 10) / 10));
                }
            } else {
                actualData.push(null); // Future days in active sprint are not yet reached
            }
        }
    }

    if (burndownChart) burndownChart.destroy();

    burndownChart = new Chart(canvas, {
        type: "line",
        data: {
            labels: labels,
            datasets: [
                {
                    label: "Ideal Burndown",
                    data: idealData,
                    borderColor: "#94a3b8",
                    borderWidth: 2,
                    borderDash: [6, 6],
                    backgroundColor: "transparent",
                    pointRadius: 2,
                    pointHoverRadius: 4,
                    tension: 0
                },
                {
                    label: "Actual Remaining Tasks",
                    data: actualData,
                    borderColor: "#635bff",
                    backgroundColor: "rgba(99, 91, 255, 0.12)",
                    borderWidth: 2.5,
                    pointRadius: 4,
                    pointHoverRadius: 6,
                    pointBackgroundColor: "#635bff",
                    fill: true,
                    tension: 0.25,
                    spanGaps: false
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                mode: "index",
                intersect: false
            },
            scales: {
                y: {
                    beginAtZero: true,
                    suggestedMax: Math.max(...idealData, totalTasks) + 1,
                    title: {
                        display: true,
                        text: "Remaining Tasks",
                        font: { size: 12, weight: "bold" }
                    },
                    ticks: {
                        precision: 0
                    },
                    grid: {
                        color: "#f1f5f9"
                    }
                },
                x: {
                    title: {
                        display: true,
                        text: "Sprint Timeline",
                        font: { size: 12, weight: "bold" }
                    },
                    grid: {
                        display: false
                    },
                    ticks: {
                        maxRotation: 45,
                        minRotation: 0,
                        autoSkip: true,
                        maxTicksLimit: 8
                    }
                }
            },
            plugins: {
                legend: {
                    display: true,
                    position: "top",
                    labels: {
                        usePointStyle: true,
                        padding: 15
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const val = context.parsed.y;
                            if (val === null || val === undefined) return null;
                            return ` ${context.dataset.label}: ${val} ${val === 1 ? 'task' : 'tasks'}`;
                        }
                    }
                }
            }
        }
    });
}


async function loadRetro() {
    const retroSprint = $("retroSprint");
    const retroList = $("retroList");
    if (!retroSprint || !retroList) return;
    const sprintId = retroSprint.value;
    if (!sprintId) {
        retroList.innerHTML = '<p class="text-secondary small">Select a sprint above to view its retrospectives.</p>';
        return;
    }

    try {
        const records = await api(`/api/sprints/${sprintId}/retrospective`);
        if (!records.length) {
            retroList.innerHTML = '<p class="text-secondary small">No retrospective recorded yet for this sprint.</p>';
            return;
        }

        retroList.innerHTML = records.map(r => `
            <div class="p-3 mb-2 border rounded bg-light">
                <div class="mb-2"><strong class="text-success"><i class="bi bi-check-circle me-1"></i>What went well:</strong> <p class="mb-1 small">${escapeHTML(r.went_well)}</p></div>
                ${r.went_wrong ? `<div class="mb-2"><strong class="text-danger"><i class="bi bi-exclamation-triangle me-1"></i>What went wrong:</strong> <p class="mb-1 small">${escapeHTML(r.went_wrong)}</p></div>` : ""}
                ${r.improvements ? `<div><strong class="text-primary"><i class="bi bi-arrow-up-circle me-1"></i>What can we improve:</strong> <p class="mb-1 small">${escapeHTML(r.improvements)}</p></div>` : ""}
                <div class="text-end text-muted" style="font-size: 10px;">${new Date(r.created_at).toLocaleString()}</div>
            </div>
        `).join("");
    } catch (err) {
        retroList.innerHTML = `<p class="text-danger small">${escapeHTML(err.message)}</p>`;
    }
}

$("retroSprint").addEventListener("change", loadRetro);

$("retroForm").addEventListener("submit", async e => {
    e.preventDefault();

    try {
        await api(`/api/sprints/${$("retroSprint").value}/retrospective`, "POST", {
            went_well: $("wentWell").value,
            went_wrong: $("wentWrong").value,
            improvements: $("improvements").value
        });

        $("retroForm").reset();
        $("retroMessage").innerHTML = '<div class="alert alert-success">Retrospective saved successfully!</div>';
        await loadRetro();
    } catch (err) {
        notify(err.message);
    }
});

async function startApp() {
    showLogin();
    await initialize();
}

startApp();
