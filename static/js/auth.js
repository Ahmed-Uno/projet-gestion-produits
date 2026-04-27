document.addEventListener("DOMContentLoaded", () => {
    const loginForm = document.getElementById("loginForm");
    const registerForm = document.getElementById("registerForm");

    if (localStorage.getItem("freshhub_access")) {
        window.location.href = "/";
        return;
    }

    loginForm?.addEventListener("submit", async (event) => {
        event.preventDefault();
        const payload = FreshHub.normaliseForm(loginForm);
        try {
            const data = await FreshHub.apiFetch("/api/auth/login/", { method: "POST", body: payload }, false);
            FreshHub.setSession(data);
            FreshHub.showToast("Connexion reussie.");
            window.location.href = "/";
        } catch (error) {
            FreshHub.showToast("Identifiants invalides.", "danger");
        }
    });

    registerForm?.addEventListener("submit", async (event) => {
        event.preventDefault();
        const payload = FreshHub.normaliseForm(registerForm);
        try {
            await FreshHub.apiFetch("/api/auth/register/", { method: "POST", body: payload }, false);
            FreshHub.showToast("Compte cree avec succes.");
            window.location.href = "/login/";
        } catch (error) {
            FreshHub.showToast("Impossible de creer le compte.", "danger");
        }
    });
});
