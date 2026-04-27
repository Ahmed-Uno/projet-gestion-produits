document.addEventListener("DOMContentLoaded", async () => {
    const user = await FreshHub.initShell({ pageKey: "products" });
    if (!user) return;

    const state = {
        products: [],
        categories: [],
        suppliers: [],
        lots: [],
        warehouses: [],
    };

    const productModal = new bootstrap.Modal(document.getElementById("productModal"));
    const lotModal = new bootstrap.Modal(document.getElementById("lotModal"));
    const categoryModal = new bootstrap.Modal(document.getElementById("categoryModal"));
    const consumeModal = new bootstrap.Modal(document.getElementById("consumeModal"));

    document.getElementById("openProductModal").addEventListener("click", async () => {
        const form = document.getElementById("productForm");
        try {
            await ensureProductFormData();
        } catch (error) {
            FreshHub.showToast(FreshHub.getErrorMessage(error, "Impossible de charger les categories du produit."), "danger");
            return;
        }
        form.reset();
        form.elements.id.value = "";
        if (!state.categories.length) {
            FreshHub.showToast("Aucune categorie disponible. Creez d'abord une categorie.", "warning");
            return;
        }
        form.elements.category.value = String(state.categories[0].id);
        [...document.getElementById("productSuppliersSelect").options].forEach((option) => {
            option.selected = false;
        });
        productModal.show();
    });
    document.getElementById("openLotModal").addEventListener("click", async () => {
        const form = document.getElementById("lotForm");
        try {
            await ensureLotFormData();
        } catch (error) {
            FreshHub.showToast(FreshHub.getErrorMessage(error, "Impossible de charger les produits pour le lot."), "danger");
            return;
        }
        form.reset();
        form.elements.id.value = "";
        if (!state.products.length) {
            FreshHub.showToast("Aucun produit disponible. Ajoutez d'abord un produit.", "warning");
            return;
        }
        form.elements.product.value = String(state.products[0].id);
        lotModal.show();
    });
    document.getElementById("openCategoryModal").addEventListener("click", () => {
        document.getElementById("categoryForm").reset();
        categoryModal.show();
    });
    document.getElementById("productSearch").addEventListener("input", renderProducts);

    async function loadData() {
        const [products, categories, suppliers, lots, warehouses] = await Promise.allSettled([
            FreshHub.apiFetch("/api/products/"),
            FreshHub.apiFetch("/api/categories/"),
            FreshHub.apiFetch("/api/suppliers/"),
            FreshHub.apiFetch("/api/lots/"),
            FreshHub.apiFetch("/api/warehouses/"),
        ]);

        if (products.status === "fulfilled") {
            state.products = FreshHub.flattenResults(products.value);
        }
        if (categories.status === "fulfilled") {
            state.categories = FreshHub.flattenResults(categories.value);
        }
        if (suppliers.status === "fulfilled") {
            state.suppliers = FreshHub.flattenResults(suppliers.value);
        }
        if (lots.status === "fulfilled") {
            state.lots = FreshHub.flattenResults(lots.value);
        }
        if (warehouses.status === "fulfilled") {
            state.warehouses = FreshHub.flattenResults(warehouses.value);
        }

        hydrateSelects();
        renderWarehouseSummary();
        renderProducts();
        renderLots();

        const failures = [products, categories, suppliers, lots, warehouses].filter((result) => result.status === "rejected");
        if (failures.length) {
            FreshHub.showToast("Certaines donnees n'ont pas pu etre chargees. Le formulaire reessaiera automatiquement.", "warning");
        }
    }

    async function ensureProductFormData() {
        const [categories, suppliers] = await Promise.all([
            FreshHub.apiFetch("/api/categories/"),
            FreshHub.apiFetch("/api/suppliers/"),
        ]);
        state.categories = FreshHub.flattenResults(categories);
        state.suppliers = FreshHub.flattenResults(suppliers);
        fillSelect("productCategorySelect", state.categories, "name");
        fillSelect("productSuppliersSelect", state.suppliers, "name", true);
    }

    async function ensureLotFormData() {
        const products = await FreshHub.apiFetch("/api/products/");
        state.products = FreshHub.flattenResults(products);
        fillSelect("lotProductSelect", state.products, "name");
    }

    function hydrateSelects() {
        fillSelect("productCategorySelect", state.categories, "name");
        fillSelect("lotProductSelect", state.products, "name");
        fillSelect("productSuppliersSelect", state.suppliers, "name", true);
    }

    function fillSelect(id, items, labelKey, multiple = false) {
        const select = document.getElementById(id);
        if (!select) return;
        const placeholder = multiple ? "" : `<option value="">Selectionner</option>`;
        select.innerHTML = placeholder + items.map((item) => `<option value="${item.id}">${FreshHub.escapeHtml(item[labelKey])}</option>`).join("");
    }

    function renderWarehouseSummary() {
        const warehouse = state.warehouses[0];
        const banner = document.getElementById("mainWarehouseBanner");
        const summary = document.getElementById("warehouseSummary");

        if (!warehouse) {
            banner.textContent = "L'entrepot principal sera cree automatiquement au premier ajout de lot.";
            summary.innerHTML = `<div class="empty-state">Aucun entrepot trouve pour le moment.</div>`;
            return;
        }

        banner.textContent = `Entrepot principal actif: ${warehouse.name}`;
        summary.innerHTML = `
            <div class="metric-chip mb-3">${FreshHub.escapeHtml(warehouse.code)}</div>
            <h4 class="mb-2">${FreshHub.escapeHtml(warehouse.name)}</h4>
            <div class="small text-muted mb-2">${FreshHub.escapeHtml(warehouse.city || "Casablanca")}</div>
            <div class="fw-semibold mb-1">Capacite: ${FreshHub.escapeHtml(warehouse.capacity || 0)}</div>
            <div class="small text-muted">${FreshHub.escapeHtml(warehouse.address || "Entrepot unique utilise par toute l'application.")}</div>
        `;
    }

    function renderProducts() {
        const container = document.getElementById("productCards");
        const query = document.getElementById("productSearch").value.trim().toLowerCase();
        const filtered = state.products.filter((product) => {
            return [product.name, product.category_name, product.description].join(" ").toLowerCase().includes(query);
        });

        if (!filtered.length) {
            container.innerHTML = `<div class="col-12"><div class="empty-state glass-card">Aucun produit a afficher.</div></div>`;
            return;
        }

        container.innerHTML = filtered.map((product) => {
            const stock = Number(product.current_stock || 0);
            const threshold = Number(product.alert_threshold || 0);
            const statusClass = stock <= 0 ? "status-danger" : stock <= threshold ? "status-warning" : "status-ok";
            const statusLabel = stock <= 0 ? "Rupture" : stock <= threshold ? "Stock faible" : "Disponible";
            const placeholder = FreshHub.escapeHtml(product.name.slice(0, 2).toUpperCase());
            return `
                <div class="col-md-6 col-xl-4">
                    <div class="glass-card product-card">
                        <div class="product-cover">
                            ${product.image_url ? `<img src="${FreshHub.escapeHtml(product.image_url)}" alt="${FreshHub.escapeHtml(product.name)}">` : `<div class="product-placeholder">${placeholder}</div>`}
                        </div>
                        <div class="d-flex justify-content-between align-items-start gap-3">
                            <div>
                                <div class="metric-chip">${FreshHub.escapeHtml(product.category_name || "Sans categorie")}</div>
                                <h4 class="mt-3 mb-1">${FreshHub.escapeHtml(product.name)}</h4>
                                <p class="small text-muted">${FreshHub.escapeHtml(product.description || "Produit suivi dans FreshHub.")}</p>
                            </div>
                            <span class="status-pill ${statusClass}">${statusLabel}</span>
                        </div>
                        <div class="d-flex justify-content-between mt-3">
                            <div>
                                <div class="small text-muted">Stock</div>
                                <div class="fw-semibold">${stock} ${FreshHub.escapeHtml(product.unit)}</div>
                            </div>
                            <div>
                                <div class="small text-muted">Prix unitaire</div>
                                <div class="fw-semibold">${FreshHub.formatCurrency(product.unit_price)}</div>
                            </div>
                        </div>
                        <div class="d-flex justify-content-between mt-2">
                            <div>
                                <div class="small text-muted">Valeur stock</div>
                                <div class="fw-semibold">${FreshHub.formatCurrency(product.stock_value)}</div>
                            </div>
                            <div>
                                <div class="small text-muted">Seuil</div>
                                <div class="fw-semibold">${threshold} ${FreshHub.escapeHtml(product.unit)}</div>
                            </div>
                        </div>
                        <div class="d-flex gap-2 mt-4">
                            <button class="btn btn-outline-success btn-sm flex-fill edit-product" data-product-id="${product.id}">Editer</button>
                            <button class="btn btn-success btn-sm flex-fill consume-product" data-product-id="${product.id}">Consommer</button>
                            <button class="btn btn-outline-danger btn-sm delete-product" data-product-id="${product.id}">Supprimer</button>
                        </div>
                    </div>
                </div>
            `;
        }).join("");
    }

    function renderLots() {
        const tbody = document.getElementById("lotTableBody");
        if (!state.lots.length) {
            tbody.innerHTML = `<tr><td colspan="6" class="text-center text-muted py-4">Aucun lot disponible.</td></tr>`;
            return;
        }
        tbody.innerHTML = state.lots.map((lot) => `
            <tr>
                <td class="fw-semibold">${FreshHub.escapeHtml(lot.code)}</td>
                <td>${FreshHub.escapeHtml(lot.product_name)}</td>
                <td>${FreshHub.escapeHtml(lot.quantity)}</td>
                <td>${FreshHub.formatDateTime(lot.entry_date)}</td>
                <td>${FreshHub.formatDateTime(lot.expiration_date)}</td>
                <td class="text-end">
                    <button class="btn btn-outline-success btn-sm edit-lot" data-lot-id="${lot.id}">Editer</button>
                    <button class="btn btn-outline-danger btn-sm delete-lot" data-lot-id="${lot.id}">Supprimer</button>
                </td>
            </tr>
        `).join("");
    }

    document.getElementById("productCards").addEventListener("click", async (event) => {
        const editButton = event.target.closest(".edit-product");
        const consumeButton = event.target.closest(".consume-product");
        const deleteButton = event.target.closest(".delete-product");

        if (editButton) {
            const product = state.products.find((item) => item.id === Number(editButton.dataset.productId));
            if (!product) return;
            const form = document.getElementById("productForm");
            form.reset();
            form.elements.id.value = product.id;
            form.elements.name.value = product.name;
            form.elements.category.value = product.category;
            form.elements.unit.value = product.unit;
            form.elements.unit_price.value = product.unit_price;
            form.elements.alert_threshold.value = product.alert_threshold;
            form.elements.image_url.value = product.image_url || "";
            form.elements.description.value = product.description || "";
            [...document.getElementById("productSuppliersSelect").options].forEach((option) => {
                option.selected = (product.suppliers || []).includes(Number(option.value));
            });
            productModal.show();
            return;
        }

        if (consumeButton) {
            const product = state.products.find((item) => item.id === Number(consumeButton.dataset.productId));
            if (!product) return;
            document.getElementById("consumeForm").reset();
            document.getElementById("consumeProductId").value = product.id;
            document.getElementById("consumeProductLabel").value = `${product.name} (${product.current_stock} ${product.unit})`;
            consumeModal.show();
            return;
        }

        if (deleteButton) {
            const productId = Number(deleteButton.dataset.productId);
            if (!window.confirm("Supprimer ce produit ?")) return;
            try {
                await FreshHub.apiFetch(`/api/products/${productId}/`, { method: "DELETE" });
                FreshHub.showToast("Produit supprime.");
                await loadData();
            } catch (error) {
                FreshHub.showToast(FreshHub.getErrorMessage(error, "Suppression du produit impossible."), "danger");
            }
        }
    });

    document.getElementById("lotTableBody").addEventListener("click", async (event) => {
        const editButton = event.target.closest(".edit-lot");
        const deleteButton = event.target.closest(".delete-lot");

        if (editButton) {
            const lot = state.lots.find((item) => item.id === Number(editButton.dataset.lotId));
            if (!lot) return;
            const form = document.getElementById("lotForm");
            form.reset();
            form.elements.id.value = lot.id;
            form.elements.product.value = lot.product;
            form.elements.quantity.value = lot.quantity;
            form.elements.entry_date.value = lot.entry_date.slice(0, 16);
            form.elements.expiration_date.value = lot.expiration_date.slice(0, 16);
            lotModal.show();
            return;
        }

        if (deleteButton) {
            if (!window.confirm("Supprimer ce lot ?")) return;
            try {
                await FreshHub.apiFetch(`/api/lots/${deleteButton.dataset.lotId}/`, { method: "DELETE" });
                FreshHub.showToast("Lot supprime.");
                await loadData();
            } catch (error) {
                FreshHub.showToast(FreshHub.getErrorMessage(error, "Suppression du lot impossible."), "danger");
            }
        }
    });

    document.getElementById("productForm").addEventListener("submit", async (event) => {
        event.preventDefault();
        const form = event.currentTarget;
        const payload = FreshHub.normaliseForm(form);
        const submitButton = form.querySelector('button[type="submit"]');

        if (!payload.name?.trim()) {
            FreshHub.showToast("Le nom du produit est obligatoire.", "warning");
            return;
        }
        if (!payload.category) {
            FreshHub.showToast("Selectionnez une categorie.", "warning");
            return;
        }
        if (!payload.unit?.trim()) {
            FreshHub.showToast("L'unite du produit est obligatoire.", "warning");
            return;
        }
        if (payload.unit_price === undefined || payload.alert_threshold === undefined) {
            FreshHub.showToast("Renseignez le prix unitaire et le seuil d'alerte.", "warning");
            return;
        }

        payload.suppliers = [...document.getElementById("productSuppliersSelect").selectedOptions].map((option) => Number(option.value));
        payload.category = Number(payload.category);
        payload.unit_price = Number(payload.unit_price);
        payload.alert_threshold = Number(payload.alert_threshold);

        if (Number.isNaN(payload.category) || payload.category <= 0) {
            FreshHub.showToast("Categorie invalide.", "warning");
            return;
        }
        if (Number.isNaN(payload.unit_price) || payload.unit_price < 0) {
            FreshHub.showToast("Prix unitaire invalide.", "warning");
            return;
        }
        if (Number.isNaN(payload.alert_threshold) || payload.alert_threshold < 0) {
            FreshHub.showToast("Seuil d'alerte invalide.", "warning");
            return;
        }

        submitButton.disabled = true;
        try {
            if (payload.id) {
                const id = payload.id;
                delete payload.id;
                await FreshHub.apiFetch(`/api/products/${id}/`, { method: "PATCH", body: payload });
                FreshHub.showToast("Produit mis a jour.");
            } else {
                delete payload.id;
                await FreshHub.apiFetch("/api/products/", { method: "POST", body: payload });
                FreshHub.showToast("Produit ajoute.");
            }
            productModal.hide();
            form.reset();
            await loadData();
        } catch (error) {
            FreshHub.showToast(FreshHub.getErrorMessage(error, "Impossible d'enregistrer le produit."), "danger");
        } finally {
            submitButton.disabled = false;
        }
    });

    document.getElementById("lotForm").addEventListener("submit", async (event) => {
        event.preventDefault();
        const payload = FreshHub.normaliseForm(event.currentTarget);
        payload.product = Number(payload.product);
        payload.quantity = Number(payload.quantity);
        try {
            if (payload.id) {
                const id = payload.id;
                delete payload.id;
                await FreshHub.apiFetch(`/api/lots/${id}/`, { method: "PATCH", body: payload });
                FreshHub.showToast("Lot mis a jour.");
            } else {
                delete payload.id;
                await FreshHub.apiFetch("/api/lots/", { method: "POST", body: payload });
                FreshHub.showToast("Lot ajoute avec succes.");
            }
            lotModal.hide();
            event.currentTarget.reset();
            await loadData();
        } catch (error) {
            FreshHub.showToast(FreshHub.getErrorMessage(error, "Impossible d'enregistrer le lot."), "danger");
        }
    });

    document.getElementById("categoryForm").addEventListener("submit", async (event) => {
        event.preventDefault();
        try {
            await FreshHub.apiFetch("/api/categories/", { method: "POST", body: FreshHub.normaliseForm(event.currentTarget) });
            FreshHub.showToast("Categorie creee.");
            categoryModal.hide();
            event.currentTarget.reset();
            await loadData();
        } catch (error) {
            FreshHub.showToast(FreshHub.getErrorMessage(error, "Creation de categorie impossible."), "danger");
        }
    });

    document.getElementById("consumeForm").addEventListener("submit", async (event) => {
        event.preventDefault();
        const payload = FreshHub.normaliseForm(event.currentTarget);
        const productId = document.getElementById("consumeProductId").value;
        payload.quantity = Number(payload.quantity);
        try {
            await FreshHub.apiFetch(`/api/products/${productId}/consume/`, { method: "POST", body: payload });
            FreshHub.showToast("Consommation FIFO enregistree.");
            consumeModal.hide();
            event.currentTarget.reset();
            await loadData();
        } catch (error) {
            FreshHub.showToast(FreshHub.getErrorMessage(error, "Impossible d'effectuer la consommation FIFO."), "danger");
        }
    });

    await loadData();
});
