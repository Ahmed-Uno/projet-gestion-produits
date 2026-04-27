document.addEventListener("DOMContentLoaded", async () => {
    const user = await FreshHub.initShell({ pageKey: "suppliers" });
    if (!user) return;

    const state = {
        suppliers: [],
        orders: [],
        products: [],
        warehouses: [],
    };

    const supplierModal = new bootstrap.Modal(document.getElementById("supplierModal"));
    const orderModal = new bootstrap.Modal(document.getElementById("orderModal"));

    document.getElementById("openSupplierModal").addEventListener("click", () => {
        document.getElementById("supplierForm").reset();
        document.querySelector('#supplierForm [name="id"]').value = "";
        supplierModal.show();
    });
    document.getElementById("openOrderModal").addEventListener("click", () => {
        document.getElementById("orderForm").reset();
        document.querySelector('#orderForm [name="id"]').value = "";
        orderModal.show();
    });

    async function loadData() {
        const [suppliers, orders, products, warehouses] = await Promise.all([
            FreshHub.apiFetch("/api/suppliers/"),
            FreshHub.apiFetch("/api/orders/"),
            FreshHub.apiFetch("/api/products/"),
            FreshHub.apiFetch("/api/warehouses/"),
        ]);

        state.suppliers = FreshHub.flattenResults(suppliers);
        state.orders = FreshHub.flattenResults(orders);
        state.products = FreshHub.flattenResults(products);
        state.warehouses = FreshHub.flattenResults(warehouses);
        hydrateOrderSelects();
        renderSuppliers();
        renderOrders();
        renderStats();
    }

    function hydrateOrderSelects() {
        const fill = (id, items, key) => {
            document.getElementById(id).innerHTML = `<option value="">Selectionner</option>` + items.map((item) => `<option value="${item.id}">${FreshHub.escapeHtml(item[key])}</option>`).join("");
        };
        fill("orderSupplierSelect", state.suppliers, "name");
        fill("orderProductSelect", state.products, "name");
    }

    function renderStats() {
        document.getElementById("supplierCount").textContent = state.suppliers.length;
        document.getElementById("openOrdersCount").textContent = state.orders.filter((order) => ["DRAFT", "SENT", "CONFIRMED"].includes(order.status)).length;
        document.getElementById("supplierWarehouseName").textContent = state.warehouses[0]?.name || "Principal";
    }

    function renderSuppliers() {
        const tbody = document.getElementById("supplierTableBody");
        if (!state.suppliers.length) {
            tbody.innerHTML = `<tr><td colspan="6" class="text-center text-muted py-4">Aucun fournisseur.</td></tr>`;
            return;
        }
        tbody.innerHTML = state.suppliers.map((supplier) => `
            <tr>
                <td class="fw-semibold">${FreshHub.escapeHtml(supplier.name)}</td>
                <td>${FreshHub.escapeHtml(supplier.contact_person || "-")}</td>
                <td>${FreshHub.escapeHtml(supplier.email)}</td>
                <td>${FreshHub.escapeHtml(supplier.phone || "-")}</td>
                <td>${FreshHub.escapeHtml(supplier.product_count || 0)}</td>
                <td class="text-end">
                    <button class="btn btn-outline-success btn-sm edit-supplier" data-supplier-id="${supplier.id}">Editer</button>
                    <button class="btn btn-outline-danger btn-sm delete-supplier" data-supplier-id="${supplier.id}">Supprimer</button>
                </td>
            </tr>
        `).join("");
    }

    function renderOrders() {
        const tbody = document.getElementById("orderTableBody");
        if (!state.orders.length) {
            tbody.innerHTML = `<tr><td colspan="8" class="text-center text-muted py-4">Aucune commande.</td></tr>`;
            return;
        }
        tbody.innerHTML = state.orders.map((order) => `
            <tr>
                <td class="fw-semibold">${FreshHub.escapeHtml(order.order_number)}</td>
                <td>${FreshHub.escapeHtml(order.supplier_name)}</td>
                <td>${FreshHub.escapeHtml(order.product_name)}</td>
                <td>${FreshHub.escapeHtml(order.quantity)}</td>
                <td>${FreshHub.formatCurrency(order.estimated_total)}</td>
                <td><span class="status-pill ${order.status === "RECEIVED" ? "status-ok" : order.status === "CANCELLED" ? "status-danger" : "status-warning"}">${FreshHub.escapeHtml(order.status)}</span></td>
                <td>${order.email_sent_at ? FreshHub.formatDateTime(order.email_sent_at) : "-"}</td>
                <td class="text-end">
                    <button class="btn btn-outline-success btn-sm edit-order" data-order-id="${order.id}">Editer</button>
                    <button class="btn btn-outline-success btn-sm resend-order-email" data-order-id="${order.id}">Email</button>
                    <button class="btn btn-outline-danger btn-sm delete-order" data-order-id="${order.id}">Supprimer</button>
                </td>
            </tr>
        `).join("");
    }

    document.getElementById("supplierForm").addEventListener("submit", async (event) => {
        event.preventDefault();
        const payload = FreshHub.normaliseForm(event.currentTarget);
        try {
            if (payload.id) {
                const id = payload.id;
                delete payload.id;
                await FreshHub.apiFetch(`/api/suppliers/${id}/`, { method: "PATCH", body: payload });
                FreshHub.showToast("Fournisseur mis a jour.");
            } else {
                delete payload.id;
                await FreshHub.apiFetch("/api/suppliers/", { method: "POST", body: payload });
                FreshHub.showToast("Fournisseur ajoute.");
            }
            supplierModal.hide();
            event.currentTarget.reset();
            await loadData();
        } catch (error) {
            FreshHub.showToast("Impossible d'enregistrer le fournisseur.", "danger");
        }
    });

    document.getElementById("orderForm").addEventListener("submit", async (event) => {
        event.preventDefault();
        const payload = FreshHub.normaliseForm(event.currentTarget);
        payload.supplier = Number(payload.supplier);
        payload.product = Number(payload.product);
        payload.quantity = Number(payload.quantity);
        try {
            if (payload.id) {
                const id = payload.id;
                delete payload.id;
                await FreshHub.apiFetch(`/api/orders/${id}/`, { method: "PATCH", body: payload });
                FreshHub.showToast("Commande mise a jour.");
            } else {
                delete payload.id;
                await FreshHub.apiFetch("/api/orders/", { method: "POST", body: payload });
                FreshHub.showToast("Commande creee.");
            }
            orderModal.hide();
            event.currentTarget.reset();
            await loadData();
        } catch (error) {
            FreshHub.showToast("Impossible d'enregistrer la commande.", "danger");
        }
    });

    document.getElementById("supplierTableBody").addEventListener("click", async (event) => {
        const editButton = event.target.closest(".edit-supplier");
        const deleteButton = event.target.closest(".delete-supplier");

        if (editButton) {
            const supplier = state.suppliers.find((item) => item.id === Number(editButton.dataset.supplierId));
            if (!supplier) return;
            const form = document.getElementById("supplierForm");
            form.reset();
            form.elements.id.value = supplier.id;
            form.elements.name.value = supplier.name;
            form.elements.contact_person.value = supplier.contact_person || "";
            form.elements.email.value = supplier.email;
            form.elements.phone.value = supplier.phone || "";
            form.elements.address.value = supplier.address || "";
            form.elements.lead_time_days.value = supplier.lead_time_days || 3;
            supplierModal.show();
            return;
        }

        if (deleteButton) {
            if (!window.confirm("Supprimer ce fournisseur ?")) return;
            try {
                await FreshHub.apiFetch(`/api/suppliers/${deleteButton.dataset.supplierId}/`, { method: "DELETE" });
                FreshHub.showToast("Fournisseur supprime.");
                await loadData();
            } catch (error) {
                FreshHub.showToast("Suppression impossible.", "danger");
            }
        }
    });

    document.getElementById("orderTableBody").addEventListener("click", async (event) => {
        const resendButton = event.target.closest(".resend-order-email");
        const editButton = event.target.closest(".edit-order");
        const deleteButton = event.target.closest(".delete-order");

        if (resendButton) {
            try {
                await FreshHub.apiFetch(`/api/orders/${resendButton.dataset.orderId}/send-email/`, { method: "POST" });
                FreshHub.showToast("Email de commande reprogramme.");
            } catch (error) {
                FreshHub.showToast("Renvoi impossible.", "danger");
            }
            return;
        }

        if (editButton) {
            const order = state.orders.find((item) => item.id === Number(editButton.dataset.orderId));
            if (!order) return;
            const form = document.getElementById("orderForm");
            form.reset();
            form.elements.id.value = order.id;
            form.elements.supplier.value = order.supplier;
            form.elements.product.value = order.product;
            form.elements.quantity.value = order.quantity;
            form.elements.expected_delivery.value = order.expected_delivery || "";
            form.elements.status.value = order.status;
            form.elements.notes.value = order.notes || "";
            orderModal.show();
            return;
        }

        if (deleteButton) {
            if (!window.confirm("Supprimer cette commande ?")) return;
            try {
                await FreshHub.apiFetch(`/api/orders/${deleteButton.dataset.orderId}/`, { method: "DELETE" });
                FreshHub.showToast("Commande supprimee.");
                await loadData();
            } catch (error) {
                FreshHub.showToast("Suppression impossible.", "danger");
            }
        }
    });

    await loadData();
});
