window.FreshHub = (() => {
    const ACCESS_KEY = "freshhub_access";
    const REFRESH_KEY = "freshhub_refresh";
    const USER_KEY = "freshhub_user";
    let currentUser = null;

    function getAccessToken() {
        return localStorage.getItem(ACCESS_KEY);
    }

    function getRefreshToken() {
        return localStorage.getItem(REFRESH_KEY);
    }

    function setSession(payload) {
        localStorage.setItem(ACCESS_KEY, payload.access);
        localStorage.setItem(REFRESH_KEY, payload.refresh);
        localStorage.setItem(USER_KEY, JSON.stringify(payload.user));
        currentUser = payload.user;
    }

    function clearSession() {
        localStorage.removeItem(ACCESS_KEY);
        localStorage.removeItem(REFRESH_KEY);
        localStorage.removeItem(USER_KEY);
        currentUser = null;
    }

    function parseStoredUser() {
        if (currentUser) return currentUser;
        const raw = localStorage.getItem(USER_KEY);
        if (!raw) return null;
        try {
            currentUser = JSON.parse(raw);
            return currentUser;
        } catch (error) {
            clearSession();
            return null;
        }
    }

    async function refreshAccessToken() {
        const refresh = getRefreshToken();
        if (!refresh) return null;

        const response = await fetch("/api/auth/refresh/", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ refresh }),
        });

        if (!response.ok) {
            clearSession();
            return null;
        }

        const payload = await response.json();
        localStorage.setItem(ACCESS_KEY, payload.access);
        if (payload.refresh) {
            localStorage.setItem(REFRESH_KEY, payload.refresh);
        }
        return payload.access;
    }

    async function apiFetch(url, options = {}, retry = true) {
        const headers = new Headers(options.headers || {});
        const access = getAccessToken();
        if (access) {
            headers.set("Authorization", `Bearer ${access}`);
        }

        let body = options.body;
        if (body && !(body instanceof FormData) && typeof body !== "string") {
            headers.set("Content-Type", "application/json");
            body = JSON.stringify(body);
        }

        const response = await fetch(url, {
            ...options,
            headers,
            body,
        });

        if (response.status === 401 && retry && getRefreshToken()) {
            const refreshed = await refreshAccessToken();
            if (refreshed) {
                return apiFetch(url, options, false);
            }
        }

        if (response.status === 204) {
            return null;
        }

        const isJson = response.headers.get("content-type")?.includes("application/json");
        const data = isJson ? await response.json() : await response.text();
        if (!response.ok) {
            const error = new Error(typeof data === "string" ? data : JSON.stringify(data));
            error.payload = data;
            throw error;
        }
        return data;
    }

    async function fetchCurrentUser() {
        if (!getAccessToken()) return null;
        const user = await apiFetch("/api/auth/me/");
        currentUser = user;
        localStorage.setItem(USER_KEY, JSON.stringify(user));
        return user;
    }

    function getCurrentUser() {
        return currentUser || parseStoredUser();
    }

    function getInitials(name) {
        return (name || "FH")
            .split(" ")
            .map((part) => part[0])
            .join("")
            .slice(0, 2)
            .toUpperCase();
    }

    function escapeHtml(value) {
        return String(value ?? "")
            .replaceAll("&", "&amp;")
            .replaceAll("<", "&lt;")
            .replaceAll(">", "&gt;")
            .replaceAll('"', "&quot;");
    }

    function flattenResults(data) {
        if (!data) return [];
        return Array.isArray(data) ? data : data.results || [];
    }

    function formatDate(value) {
        if (!value) return "-";
        return new Intl.DateTimeFormat("fr-FR", { dateStyle: "medium" }).format(new Date(value));
    }

    function formatDateTime(value) {
        if (!value) return "-";
        return new Intl.DateTimeFormat("fr-FR", { dateStyle: "medium", timeStyle: "short" }).format(new Date(value));
    }

    function formatCurrency(value) {
        return new Intl.NumberFormat("fr-MA", {
            style: "currency",
            currency: "MAD",
            minimumFractionDigits: 2,
        }).format(Number(value || 0));
    }

    function showToast(message, variant = "success") {
        const container = document.getElementById("toastContainer");
        if (!container) return;

        const wrapper = document.createElement("div");
        wrapper.className = "toast align-items-center text-bg-" + (variant === "danger" ? "danger" : variant === "warning" ? "warning" : "success") + " border-0";
        wrapper.role = "alert";
        wrapper.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">${escapeHtml(message)}</div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        `;
        container.appendChild(wrapper);
        const toast = new bootstrap.Toast(wrapper, { delay: 3000 });
        toast.show();
        wrapper.addEventListener("hidden.bs.toast", () => wrapper.remove());
    }

    function getErrorMessage(error, fallback = "Une erreur est survenue.") {
        const payload = error?.payload;

        if (!payload) {
            return error?.message || fallback;
        }

        if (typeof payload === "string") {
            if (payload.includes("<html") || payload.includes("<!DOCTYPE") || payload.includes("<body")) {
                return fallback;
            }
            return payload;
        }

        if (Array.isArray(payload)) {
            return payload.map((item) => String(item)).join(" ");
        }

        if (typeof payload === "object") {
            if (payload.detail) {
                return Array.isArray(payload.detail) ? payload.detail.join(" ") : String(payload.detail);
            }

            const parts = Object.entries(payload).flatMap(([field, value]) => {
                const label = field === "non_field_errors" ? "" : `${field}: `;
                if (Array.isArray(value)) {
                    return `${label}${value.join(" ")}`.trim();
                }
                return `${label}${String(value)}`.trim();
            });

            if (parts.length) {
                return parts.join(" | ");
            }
        }

        return fallback;
    }

    function normaliseForm(form) {
        const raw = Object.fromEntries(new FormData(form).entries());
        Object.keys(raw).forEach((key) => {
            if (raw[key] === "") {
                delete raw[key];
            }
        });
        return raw;
    }

    async function loadNotifications() {
        try {
            const notifications = flattenResults(await apiFetch("/api/notifications/"));
            const unreadCount = notifications.filter((item) => !item.is_read).length;
            const badge = document.getElementById("notificationCount");
            const list = document.getElementById("notificationList");
            if (badge) badge.textContent = unreadCount;
            if (list) {
                if (!notifications.length) {
                    list.innerHTML = `<div class="empty-state">Aucune notification pour le moment.</div>`;
                } else {
                    list.innerHTML = notifications
                        .slice(0, 10)
                        .map((item) => `
                            <div class="notification-item">
                                <div class="d-flex justify-content-between align-items-start gap-3">
                                    <div>
                                        <div class="fw-semibold">${escapeHtml(item.title)}</div>
                                        <div class="small text-muted">${escapeHtml(item.message)}</div>
                                    </div>
                                    <span class="status-pill ${item.level === "CRITICAL" ? "status-danger" : item.level === "WARNING" ? "status-warning" : "status-ok"}">
                                        ${escapeHtml(item.level)}
                                    </span>
                                </div>
                                <div class="small text-muted mt-2">${formatDateTime(item.created_at)}</div>
                            </div>
                        `)
                        .join("");
                }
            }
            return notifications;
        } catch (error) {
            return [];
        }
    }

    function initTheme() {
        const savedTheme = localStorage.getItem("freshhub_theme");
        if (savedTheme === "dark") {
            document.body.classList.add("dark-mode");
        }
        document.getElementById("themeToggle")?.addEventListener("click", () => {
            document.body.classList.toggle("dark-mode");
            localStorage.setItem("freshhub_theme", document.body.classList.contains("dark-mode") ? "dark" : "light");
        });
    }

    function bindLogout() {
        document.getElementById("logoutButton")?.addEventListener("click", async () => {
            const refresh = getRefreshToken();
            try {
                if (refresh) {
                    await apiFetch("/api/auth/logout/", { method: "POST", body: { refresh } });
                }
            } catch (error) {
                // Best effort logout.
            }
            clearSession();
            window.location.href = "/login/";
        });
    }

    async function initShell({ pageKey, requireAdmin = false } = {}) {
        initTheme();
        bindLogout();

        if (!getAccessToken()) {
            window.location.href = "/login/";
            return null;
        }

        let user = parseStoredUser();
        try {
            user = await fetchCurrentUser();
        } catch (error) {
            clearSession();
            window.location.href = "/login/";
            return null;
        }

        if (requireAdmin && user.role !== "ADMIN") {
            showToast("Acces reserve aux administrateurs.", "warning");
        }

        document.getElementById("currentUserName")?.replaceChildren(document.createTextNode(user.full_name || user.username));
        document.getElementById("currentUserRole")?.replaceChildren(document.createTextNode(user.role));
        document.getElementById("userInitials")?.replaceChildren(document.createTextNode(getInitials(user.full_name || user.username)));

        const currentPage = pageKey || document.body.dataset.page;
        document.querySelectorAll("[data-nav]").forEach((link) => {
            link.classList.toggle("active", link.dataset.nav === currentPage);
        });

        const markReadButton = document.getElementById("markNotificationsRead");
        markReadButton?.addEventListener("click", async () => {
            await apiFetch("/api/notifications/mark-all-read/", { method: "POST" });
            await loadNotifications();
        });

        await loadNotifications();
        setInterval(loadNotifications, 60000);
        return user;
    }

    return {
        apiFetch,
        clearSession,
        escapeHtml,
        flattenResults,
        formatDate,
        formatDateTime,
        formatCurrency,
        getErrorMessage,
        getCurrentUser,
        initShell,
        normaliseForm,
        setSession,
        showToast,
    };
})();
