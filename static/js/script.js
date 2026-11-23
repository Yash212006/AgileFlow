const $ = id => document.getElementById(id);
let currentUser = null;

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
    } catch (_) {
        $("authScreen").classList.remove("d-none");
        $("appShell").classList.add("d-none");
    }
});
