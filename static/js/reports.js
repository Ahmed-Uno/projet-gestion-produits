document.addEventListener("DOMContentLoaded", async () => {
    const user = await FreshHub.initShell({ pageKey: "reports" });
    if (!user) return;

    async function loadReports() {
        const response = await FreshHub.apiFetch("/api/reports/");
        renderReports(FreshHub.flattenResults(response));
    }

    function renderReports(reports) {
        const tbody = document.getElementById("reportTableBody");
        if (!reports.length) {
            tbody.innerHTML = `<tr><td colspan="7" class="text-center text-muted py-4">Aucun rapport genere.</td></tr>`;
            return;
        }
        tbody.innerHTML = reports.map((report) => `
            <tr>
                <td class="fw-semibold">${FreshHub.escapeHtml(report.name)}</td>
                <td>${FreshHub.escapeHtml(report.kind)}</td>
                <td>${FreshHub.escapeHtml(report.format)}</td>
                <td>${FreshHub.escapeHtml(report.period_start)} - ${FreshHub.escapeHtml(report.period_end)}</td>
                <td><span class="status-pill ${report.status === "GENERATED" ? "status-ok" : report.status === "FAILED" ? "status-danger" : "status-warning"}">${FreshHub.escapeHtml(report.status)}</span></td>
                <td>${report.download_url ? `<a class="btn btn-outline-success btn-sm" target="_blank" href="${FreshHub.escapeHtml(report.download_url)}">Telecharger</a>` : "-"}</td>
                <td class="text-end"><button class="btn btn-outline-danger btn-sm delete-report" data-report-id="${report.id}">Supprimer</button></td>
            </tr>
        `).join("");
    }

    document.getElementById("generateWeeklyReports").addEventListener("click", async () => {
        try {
            await FreshHub.apiFetch("/api/reports/weekly/", { method: "POST" });
            FreshHub.showToast("Rapports hebdomadaires generes.");
            await loadReports();
        } catch (error) {
            FreshHub.showToast("Generation hebdomadaire impossible.", "danger");
        }
    });

    document.getElementById("reportForm").addEventListener("submit", async (event) => {
        event.preventDefault();
        try {
            await FreshHub.apiFetch("/api/reports/", { method: "POST", body: FreshHub.normaliseForm(event.currentTarget) });
            FreshHub.showToast("Rapport genere avec succes.");
            event.currentTarget.reset();
            await loadReports();
        } catch (error) {
            FreshHub.showToast("Impossible de generer le rapport.", "danger");
        }
    });

    document.getElementById("reportTableBody").addEventListener("click", async (event) => {
        const button = event.target.closest(".delete-report");
        if (!button) return;
        if (!window.confirm("Supprimer ce rapport ?")) return;
        try {
            await FreshHub.apiFetch(`/api/reports/${button.dataset.reportId}/`, { method: "DELETE" });
            FreshHub.showToast("Rapport supprime.");
            await loadReports();
        } catch (error) {
            FreshHub.showToast("Suppression du rapport impossible.", "danger");
        }
    });

    await loadReports();
});
