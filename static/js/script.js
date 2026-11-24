const $ = id => document.getElementById(id);
let currentUser = null;
let projectsData = [];
let selectedProject = null;
let storiesData = [];

function escapeHTML(str) {
    if (!str) return "";
    return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

function notify(message, type = "success") {
    const t = $("toast");
    if (!t) return;
    t.textContent = message;
    t.className = `toast-custom ${type}`;
    t.classList.remove("d-none");
    setTimeout(() => t.classList.add("d-none"), 3000);
}

async function api(endpoint, method = "GET", data = null) {
    const options = {
        method,
        headers: { "Content-Type": "application/json" }
    };
    if (data) options.body = JSON.stringify(data);
    const res = await fetch(endpoint, options);
    const json = await res.json().catch(() => ({}));
    if (!res.ok) {
        throw new Error(json.message || "An unexpected error occurred.");
    }
    return json;
}

function showPage(page) {
    document.querySelectorAll(".page-section").forEach(s => s.classList.add("d-none"));
    document.querySelectorAll(".sidebar-nav .nav-link").forEach(l => l.classList.remove("active"));
    const sec = $(`page-${page}`);
    if (sec) sec.classList.remove("d-none");
    const link = document.querySelector(`.sidebar-nav .nav-link[data-page="${page}"]`);
    if (link) link.classList.add("active");
    $("pageTitle").textContent = page === "projects" ? "Projects" : "Product Backlog";
    if (page === "backlog") loadStories();
}

document.querySelectorAll(".sidebar-nav .nav-link").forEach(l => {
    l.addEventListener("click", () => showPage(l.dataset.page));
});

function applyRoleRestrictions() {
    if (!currentUser) return;
    const isPO = currentUser.role === "Product Owner";
    const pForm = $("projectForm");
    const pNotice = $("projectRoleNotice");
    if (pForm && pNotice) {
        if (!isPO) {
            pForm.classList.add("d-none");
            pNotice.classList.remove("d-none");
        } else {
            pForm.classList.remove("d-none");
            pNotice.classList.add("d-none");
        }
    }
    const sForm = $("storyForm");
    const sNotice = $("storyRoleNotice");
    if (sForm && sNotice) {
        if (!isPO) {
            sForm.classList.add("d-none");
            sNotice.classList.remove("d-none");
        } else {
            sForm.classList.remove("d-none");
            sNotice.classList.add("d-none");
        }
    }
}

async function loadProjects() {
    projectsData = await api("/api/projects");
    const sel = $("projectSelect");
    sel.innerHTML = projectsData.map(p =>
        `<option value="${p.id}" ${p.id === selectedProject ? "selected" : ""}>${escapeHTML(p.name)}</option>`
    ).join("");

    $("projectList").innerHTML = projectsData.map(p => `
        <div class="col-md-4">
            <div class="panel h-100 d-flex flex-column">
                <h5>${escapeHTML(p.name)}</h5>
                <p class="text-secondary small flex-grow-1">${escapeHTML(p.description || "No description provided.")}</p>
                <div class="d-flex justify-content-between align-items-center mt-3 pt-3 border-top">
                    <span class="badge bg-light text-dark">${escapeHTML(p.owner)}</span>
                    <button class="btn btn-sm btn-outline-primary" onclick="selectProject(${p.id})">Open</button>
                </div>
            </div>
        </div>
    `).join("") || '<div class="col-12"><div class="alert alert-light text-center">No projects created yet.</div></div>';

    if (!selectedProject && projectsData.length) {
        await selectProject(projectsData[0].id);
    }
}

async function selectProject(id) {
    selectedProject = id;
    $("projectSelect").value = id;
    await loadStories();
    notify("Project selected");
}

$("projectSelect").addEventListener("change", e => selectProject(Number(e.target.value)));

$("projectForm").addEventListener("submit", async e => {
    e.preventDefault();
    try {
        const p = await api("/api/projects", "POST", {
            name: $("projectName").value,
            description: $("projectDescription").value
        });
        $("projectForm").reset();
        await loadProjects();
        selectProject(p.id);
        notify("Project created successfully!");
    } catch (e) {
        notify(e.message, "danger");
    }
});

async function loadStories() {
    if (!selectedProject) return;
    storiesData = await api(`/api/projects/${selectedProject}/stories`);
    $("storyList").innerHTML = storiesData.map(s => `
        <tr>
            <td><strong>${escapeHTML(s.title)}</strong><div class="small text-secondary">${escapeHTML(s.description || "")}</div></td>
            <td><span class="badge bg-secondary">${escapeHTML(s.priority)}</span></td>
            <td><span class="badge bg-primary">${s.points} pts</span></td>
            <td><span class="badge bg-info text-dark">${escapeHTML(s.status)}</span></td>
            <td>
                ${currentUser.role === "Product Owner" ? `<button class="btn btn-sm btn-outline-danger" onclick="deleteStory(${s.id})"><i class="bi bi-trash"></i></button>` : ""}
            </td>
        </tr>
    `).join("") || '<tr><td colspan="5" class="text-center text-secondary py-3">No user stories in backlog.</td></tr>';
}

async function deleteStory(id) {
    if (!confirm("Are you sure you want to delete this user story?")) return;
    try {
        await api(`/api/stories/${id}`, "DELETE");
        await loadStories();
        notify("Story deleted");
    } catch (e) {
        notify(e.message, "danger");
    }
}

$("storyForm").addEventListener("submit", async e => {
    e.preventDefault();
    if (!selectedProject) return notify("Please select a project first.", "danger");
    try {
        await api(`/api/projects/${selectedProject}/stories`, "POST", {
            title: $("storyTitle").value,
            description: $("storyDescription").value,
            priority: $("storyPriority").value,
            points: Number($("storyPoints").value)
        });
        $("storyForm").reset();
        await loadStories();
        notify("User story added to backlog!");
    } catch (e) {
        notify(e.message, "danger");
    }
});

$("toRegister").addEventListener("click", e => {
    e.preventDefault();
    $("loginBox").classList.add("d-none");
    $("registerBox").classList.remove("d-none");
    $("authError").classList.add("d-none");
});

$("toLogin").addEventListener("click", e => {
    e.preventDefault();
    $("registerBox").classList.add("d-none");
    $("loginBox").classList.remove("d-none");
    $("regError").classList.add("d-none");
});

$("loginForm").addEventListener("submit", async e => {
    e.preventDefault();
    const err = $("authError");
    err.classList.add("d-none");
    try {
        const res = await api("/api/login", "POST", {
            email: $("loginEmail").value.trim(),
            password: $("loginPassword").value
        });
        currentUser = res.user;
        $("authScreen").classList.add("d-none");
        $("appShell").classList.remove("d-none");
        $("userName").textContent = currentUser.name;
        $("userRoleBadge").textContent = currentUser.role;
        applyRoleRestrictions();
        await loadProjects();
        notify("Welcome back!");
    } catch (e) {
        err.textContent = e.message;
        err.classList.remove("d-none");
    }
});

$("registerForm").addEventListener("submit", async e => {
    e.preventDefault();
    const err = $("regError");
    err.classList.add("d-none");
    try {
        const res = await api("/api/register", "POST", {
            name: $("regName").value.trim(),
            email: $("regEmail").value.trim(),
            password: $("regPassword").value,
            role: $("regRole").value
        });
        currentUser = res.user;
        $("authScreen").classList.add("d-none");
        $("appShell").classList.remove("d-none");
        $("userName").textContent = currentUser.name;
        $("userRoleBadge").textContent = currentUser.role;
        applyRoleRestrictions();
        await loadProjects();
        notify("Account created successfully!");
    } catch (e) {
        err.textContent = e.message;
        err.classList.remove("d-none");
    }
});

$("logoutBtn").addEventListener("click", async () => {
    try {
        await api("/api/logout", "POST");
    } catch (_) {}
    window.location.reload();
});

window.addEventListener("DOMContentLoaded", async () => {
    try {
        currentUser = await api("/api/me");
        $("authScreen").classList.add("d-none");
        $("appShell").classList.remove("d-none");
        $("userName").textContent = currentUser.name;
        $("userRoleBadge").textContent = currentUser.role;
        applyRoleRestrictions();
        await loadProjects();
    } catch (_) {
        $("authScreen").classList.remove("d-none");
        $("appShell").classList.add("d-none");
    }
});
