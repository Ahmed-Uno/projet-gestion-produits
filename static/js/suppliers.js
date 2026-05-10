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
    const orderForm = document.getElementById("orderForm");
    const orderProductSelect = document.getElementById("orderProductSelect");
    const orderSupplierSelect = document.getElementById("orderSupplierSelect");

    document.getElementById("openSupplierModal").addEventListener("click", () => {
        document.getElementById("supplierForm").reset();
        document.querySelector('#supplierForm [name="id"]').value = "";
        supplierModal.show();
    });
    document.getElementById("openOrderModal").addEventListener("click", () => {
        orderForm.reset();
        orderForm.elements.id.value = "";
        orderForm.elements.status.value = "DRAFT";
        syncOrderSupplierOptions();
        orderModal.show();
    });

    async function loadData() {
        try {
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
        } catch (error) {
            FreshHub.showToast(FreshHub.getErrorMessage(error, "Impossible de charger les donnees fournisseurs."), "danger");
        }
    }

    function hydrateOrderSelects() {
        fillSelect(orderProductSelect, state.products, "name");
        syncOrderSupplierOptions();
    }

    function fillSelect(element, items, key, selectedValue = "") {
        const selected = String(selectedValue || "");
        element.innerHTML = `<option value="">Selectionner</option>` + items.map((item) => {
            const value = String(item.id);
            const isSelected = value === selected ? " selected" : "";
            return `<option value="${value}"${isSelected}>${FreshHub.escapeHtml(item[key])}</option>`;
        }).join("");
    }

    function getSuppliersForSelectedProduct(productId) {
        if (!productId) {
            return state.suppliers;
        }
        const product = state.products.find((item) => item.id === Number(productId));
        if (!product) {
            return [];
        }
        const linkedSupplierIds = new Set((product.supplier_details || []).map((supplier) => supplier.id));
        return state.suppliers.filter((supplier) => linkedSupplierIds.has(supplier.id));
    }

    function syncOrderSupplierOptions(selectedSupplierId = "") {
        const availableSuppliers = getSuppliersForSelectedProduct(orderProductSelect.value);
        const previousSupplierId = selectedSupplierId || orderSupplierSelect.value;
        fillSelect(orderSupplierSelect, availableSuppliers, "name", previousSupplierId);
        if (!orderSupplierSelect.value && availableSuppliers.length === 1) {
            orderSupplierSelect.value = String(availableSuppliers[0].id);
        }
    }

    function handleOrderEmailResult(result, messages) {
        const deliveryMode = result.email_delivery_mode || result.delivery_mode;
        if (deliveryMode === "async") {
            FreshHub.showToast(messages.async);
            return;
        }
        if (deliveryMode === "mailto" && result.mailto_url) {
            FreshHub.showToast(messages.mailto);
            window.location.href = result.mailto_url;
            return;
        }
        FreshHub.showToast(messages.sync);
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
                    <button class="btn btn-outline-success btn-sm resend-order-email" data-order-id="${order.id}">Ouvrir email</button>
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
            FreshHub.showToast(FreshHub.getErrorMessage(error, "Impossible d'enregistrer le fournisseur."), "danger");
        }
    });

    orderProductSelect.addEventListener("change", () => {
        syncOrderSupplierOptions();
    });

    orderForm.addEventListener("submit", async (event) => {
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
                const result = await FreshHub.apiFetch("/api/orders/", { method: "POST", body: payload });
                handleOrderEmailResult(result, {
                    async: "Commande creee. Email programme.",
                    mailto: "Commande creee. Brouillon d'email ouvert.",
                    sync: "Commande creee et email envoye.",
                });
            }
            orderModal.hide();
            event.currentTarget.reset();
            syncOrderSupplierOptions();
            await loadData();
        } catch (error) {
            FreshHub.showToast(FreshHub.getErrorMessage(error, "Impossible d'enregistrer la commande."), "danger");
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
                FreshHub.showToast(FreshHub.getErrorMessage(error, "Suppression impossible."), "danger");
            }
        }
    });

    document.getElementById("orderTableBody").addEventListener("click", async (event) => {
        const resendButton = event.target.closest(".resend-order-email");
        const editButton = event.target.closest(".edit-order");
        const deleteButton = event.target.closest(".delete-order");

        if (resendButton) {
            try {
                const result = await FreshHub.apiFetch(`/api/orders/${resendButton.dataset.orderId}/send-email/`, { method: "POST" });
                handleOrderEmailResult(result, {
                    async: "Email de commande reprogramme.",
                    mailto: "Brouillon d'email ouvert.",
                    sync: "Email de commande envoye.",
                });
                await loadData();
            } catch (error) {
                FreshHub.showToast(FreshHub.getErrorMessage(error, "Renvoi impossible."), "danger");
            }
            return;
        }

        if (editButton) {
            const order = state.orders.find((item) => item.id === Number(editButton.dataset.orderId));
            if (!order) return;
            orderForm.reset();
            orderForm.elements.id.value = order.id;
            orderForm.elements.product.value = order.product;
            syncOrderSupplierOptions(String(order.supplier));
            orderForm.elements.supplier.value = String(order.supplier);
            orderForm.elements.quantity.value = order.quantity;
            orderForm.elements.expected_delivery.value = order.expected_delivery || "";
            orderForm.elements.status.value = order.status;
            orderForm.elements.notes.value = order.notes || "";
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
                FreshHub.showToast(FreshHub.getErrorMessage(error, "Suppression impossible."), "danger");
            }
        }
    });

    await loadData();
});
