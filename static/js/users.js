document.addEventListener("DOMContentLoaded", async () => {
    const user = await FreshHub.initShell({ pageKey: "users", requireAdmin: true });
    if (!user) return;

    const accessState = document.getElementById("usersAccessState");
    const openUserModalButton = document.getElementById("openUserModal");
    const userModal = new bootstrap.Modal(document.getElementById("userModal"));

    if (user.role !== "ADMIN") {
        accessState.classList.remove("d-none");
        openUserModalButton.classList.add("d-none");
        return;
    }

    openUserModalButton.addEventListener("click", () => {
        const form = document.getElementById("userForm");
        form.reset();
        form.elements.id.value = "";
        togglePasswordFields(true);
        userModal.show();
    });

    async function loadUsers() {
        try {
            const response = await FreshHub.apiFetch("/api/auth/users/");
            renderUsers(FreshHub.flattenResults(response));
        } catch (error) {
            FreshHub.showToast(FreshHub.getErrorMessage(error, "Impossible de charger les utilisateurs."), "danger");
        }
    }

    function togglePasswordFields(isCreateMode) {
        document.querySelectorAll(".password-field").forEach((field) => {
            field.classList.toggle("d-none", !isCreateMode);
        });
        document.querySelector('#userForm [name="password"]').required = isCreateMode;
        document.querySelector('#userForm [name="password_confirm"]').required = isCreateMode;
    }

    function renderUsers(users) {
        const tbody = document.getElementById("userTableBody");
        if (!users.length) {
            tbody.innerHTML = `<tr><td colspan="7" class="text-center text-muted py-4">Aucun utilisateur.</td></tr>`;
            return;
        }
        tbody.innerHTML = users.map((member) => `
            <tr>
                <td class="fw-semibold">${FreshHub.escapeHtml(member.full_name || member.username)}</td>
                <td>${FreshHub.escapeHtml(member.username)}</td>
                <td>${FreshHub.escapeHtml(member.email || "-")}</td>
                <td><span class="status-pill ${member.role === "ADMIN" ? "status-ok" : "status-warning"}">${FreshHub.escapeHtml(member.role)}</span></td>
                <td>${FreshHub.escapeHtml(member.department || "-")}</td>
                <td>${member.is_active ? "Oui" : "Non"}</td>
                <td class="text-end">
                    <button class="btn btn-outline-success btn-sm edit-user" data-user-id="${member.id}">Editer</button>
                    <button class="btn btn-outline-danger btn-sm delete-user" data-user-id="${member.id}" ${member.id === user.id ? "disabled title=\"Impossible de supprimer l'utilisateur connecte\"" : ""}>Supprimer</button>
                </td>
            </tr>
        `).join("");
    }

    document.getElementById("userForm").addEventListener("submit", async (event) => {
        event.preventDefault();
        const payload = FreshHub.normaliseForm(event.currentTarget);
        payload.is_active = payload.is_active === "true";

        try {
            if (payload.id) {
                const id = payload.id;
                delete payload.id;
                delete payload.password;
                delete payload.password_confirm;
                await FreshHub.apiFetch(`/api/auth/users/${id}/`, { method: "PATCH", body: payload });
                FreshHub.showToast("Utilisateur mis a jour.");
            } else {
                delete payload.id;
                await FreshHub.apiFetch("/api/auth/users/", { method: "POST", body: payload });
                FreshHub.showToast("Utilisateur cree.");
            }
            event.currentTarget.reset();
            userModal.hide();
            await loadUsers();
        } catch (error) {
            FreshHub.showToast(FreshHub.getErrorMessage(error, "Impossible d'enregistrer l'utilisateur."), "danger");
        }
    });

    document.getElementById("userTableBody").addEventListener("click", async (event) => {
        const editButton = event.target.closest(".edit-user");
        const deleteButton = event.target.closest(".delete-user");

        if (editButton) {
            const response = await FreshHub.apiFetch("/api/auth/users/");
            const members = FreshHub.flattenResults(response);
            const member = members.find((item) => item.id === Number(editButton.dataset.userId));
            if (!member) return;
            const form = document.getElementById("userForm");
            form.reset();
            form.elements.id.value = member.id;
            form.elements.username.value = member.username;
            form.elements.email.value = member.email || "";
            form.elements.first_name.value = member.first_name || "";
            form.elements.last_name.value = member.last_name || "";
            form.elements.phone.value = member.phone || "";
            form.elements.department.value = member.department || "";
            form.elements.role.value = member.role;
            form.elements.is_active.value = member.is_active ? "true" : "false";
            togglePasswordFields(false);
            userModal.show();
            return;
        }

        if (deleteButton) {
            if (deleteButton.disabled) {
                FreshHub.showToast("Vous ne pouvez pas supprimer l'administrateur actuellement connecte.", "warning");
                return;
            }
            if (!window.confirm("Supprimer cet utilisateur ?")) return;
            try {
                await FreshHub.apiFetch(`/api/auth/users/${deleteButton.dataset.userId}/`, { method: "DELETE" });
                FreshHub.showToast("Utilisateur supprime.");
                await loadUsers();
            } catch (error) {
                FreshHub.showToast(FreshHub.getErrorMessage(error, "Suppression impossible."), "danger");
            }
        }
    });

    await loadUsers();
});
