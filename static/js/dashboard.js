document.addEventListener("DOMContentLoaded", async () => {
    const user = await FreshHub.initShell({ pageKey: "dashboard" });
    if (!user) return;

    let categoryChart;
    let evolutionChart;

    async function loadDashboard() {
        const [summary, notificationsResponse] = await Promise.all([
            FreshHub.apiFetch("/api/dashboard/summary/"),
            FreshHub.apiFetch("/api/notifications/"),
        ]);
        const notifications = FreshHub.flattenResults(notificationsResponse);

        document.getElementById("totalProducts").textContent = summary.total_products ?? 0;
        document.getElementById("lowStockCount").textContent = summary.low_stock_count ?? 0;
        document.getElementById("expiringSoonCount").textContent = summary.expiring_soon_count ?? 0;
        document.getElementById("inventoryValue").textContent = FreshHub.formatCurrency(summary.inventory_value ?? 0);
        document.getElementById("warehouseName").textContent = summary.warehouse_name || "Entrepot principal";

        renderAlerts(notifications);
        categoryChart = renderCategoryChart(summary.stock_per_category || [], categoryChart);
        evolutionChart = renderEvolutionChart(summary.stock_evolution || [], evolutionChart);
    }

    function renderAlerts(notifications) {
        const container = document.getElementById("recentAlerts");
        if (!notifications.length) {
            container.innerHTML = `<div class="empty-state">Aucune alerte recente.</div>`;
            return;
        }

        container.innerHTML = notifications.slice(0, 8).map((item) => `
            <div class="timeline-item">
                <div class="d-flex justify-content-between gap-3">
                    <div>
                        <div class="fw-semibold">${FreshHub.escapeHtml(item.title)}</div>
                        <div class="small text-muted">${FreshHub.escapeHtml(item.message)}</div>
                    </div>
                    <span class="status-pill ${item.level === "CRITICAL" ? "status-danger" : item.level === "WARNING" ? "status-warning" : "status-ok"}">
                        ${FreshHub.escapeHtml(item.level)}
                    </span>
                </div>
                <div class="small text-muted mt-2">${FreshHub.formatDateTime(item.created_at)}</div>
            </div>
        `).join("");
    }

    function renderCategoryChart(data, chartInstance) {
        const ctx = document.getElementById("categoryChart");
        chartInstance?.destroy();
        return new Chart(ctx, {
            type: "doughnut",
            data: {
                labels: data.map((item) => item.label),
                datasets: [{
                    data: data.map((item) => item.value),
                    backgroundColor: ["#2ecc71", "#27ae60", "#16a085", "#1abc9c", "#f1c40f", "#e67e22"],
                    borderWidth: 0,
                }],
            },
            options: {
                plugins: {
                    legend: { position: "bottom" },
                },
            },
        });
    }

    function renderEvolutionChart(data, chartInstance) {
        const ctx = document.getElementById("evolutionChart");
        chartInstance?.destroy();
        return new Chart(ctx, {
            type: "line",
            data: {
                labels: data.map((item) => item.day),
                datasets: [
                    {
                        label: "Entrees",
                        data: data.map((item) => item.entry),
                        borderColor: "#2ecc71",
                        backgroundColor: "rgba(46, 204, 113, 0.18)",
                        fill: true,
                        tension: 0.35,
                    },
                    {
                        label: "Consommations",
                        data: data.map((item) => item.consumption),
                        borderColor: "#e67e22",
                        backgroundColor: "rgba(230, 126, 34, 0.12)",
                        fill: true,
                        tension: 0.35,
                    },
                    {
                        label: "Ajustements",
                        data: data.map((item) => item.adjustment),
                        borderColor: "#3498db",
                        backgroundColor: "rgba(52, 152, 219, 0.12)",
                        fill: true,
                        tension: 0.35,
                    },
                ],
            },
            options: {
                responsive: true,
                plugins: {
                    legend: { position: "bottom" },
                },
            },
        });
    }

    await loadDashboard();
});
