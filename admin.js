
const API_BASE = "";

let currentAdmin = null;
let measurementRecords = [];

let dashboardData = {
    appointments: [],
    orders: [],
    customers: [],
    reviews: []
};

const ORDER_STATUSES = [
    "Placed",
    "Confirmed",
    "Measured",
    "In Progress",
    "Trial",
    "Ready",
    "Completed",
    "Cancelled"
];

const APPOINTMENT_STATUSES = [
    "Booked",
    "Requested",
    "Confirmed",
    "Completed",
    "Cancelled"
];


// ---------------- API REQUEST ----------------

async function apiRequest(endpoint, options = {}) {
    const response = await fetch(API_BASE + endpoint, {
        ...options,
        credentials: "include",
        headers: {
            "Content-Type": "application/json",
            ...(options.headers || {})
        }
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        throw new Error(data.message || data.error || "Request failed.");
    }

    return data;
}


// ---------------- HELPER FUNCTIONS ----------------

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[char]);
}

function getValue(object, ...keys) {
    for (const key of keys) {
        if (object && object[key] !== undefined && object[key] !== null) {
            return object[key];
        }
    }
    return "";
}

function showMessage(elementId, message, success = false) {
    const element = document.getElementById(elementId);
    if (!element) return;

    element.textContent = message;
    element.style.color = success ? "#267347" : "#C13D3D";
}

function getStatusClass(status) {
    return String(status || "")
        .toLowerCase()
        .replace(/\s+/g, "-");
}

function getInitial(name) {
    return String(name || "A").trim().charAt(0).toUpperCase();
}

function getAdminName() {
    return getValue(currentAdmin, "name", "full_name", "username") || "Admin";
}


// ---------------- LOGIN / REGISTER TABS ----------------

function showAdminLoginForm() {
    document.getElementById("adminLoginForm").hidden = false;
    document.getElementById("adminRegisterForm").hidden = true;

    document.getElementById("loginTab").classList.add("active");
    document.getElementById("registerTab").classList.remove("active");
}

function showAdminRegisterForm() {
    document.getElementById("adminLoginForm").hidden = true;
    document.getElementById("adminRegisterForm").hidden = false;

    document.getElementById("loginTab").classList.remove("active");
    document.getElementById("registerTab").classList.add("active");
}


// ---------------- LOGIN ----------------

async function handleAdminLogin(event) {
    event.preventDefault();

    const email = document.getElementById("adminLoginEmail").value.trim();
    const password = document.getElementById("adminLoginPassword").value;

    const button = document.querySelector("#adminLoginForm button[type='submit']");
    button.disabled = true;
    button.textContent = "Logging in...";

    showMessage("adminLoginMessage", "");

    try {
        const data = await apiRequest("/api/admin/login", {
            method: "POST",
            body: JSON.stringify({ email, password })
        });

        currentAdmin = data.admin || data.user || {
            name: data.name || "Admin",
            email
        };

        openDashboard();
        await loadDashboard();

    } catch (error) {
        showMessage("adminLoginMessage", error.message);
    } finally {
        button.disabled = false;
        button.innerHTML = 'Login to Dashboard <i data-lucide="arrow-right"></i>';
        refreshIcons();
    }
}


// ---------------- REGISTRATION ----------------

async function handleAdminRegister(event) {
    event.preventDefault();

    const name = document.getElementById("adminRegisterName").value.trim();
    const email = document.getElementById("adminRegisterEmail").value.trim();
    const password = document.getElementById("adminRegisterPassword").value;

    const button = document.querySelector("#adminRegisterForm button[type='submit']");
    button.disabled = true;
    button.textContent = "Creating account...";

    showMessage("adminRegisterMessage", "");

    try {
        const data = await apiRequest("/api/admin/register", {
            method: "POST",
            body: JSON.stringify({ name, email, password })
        });

        showMessage(
            "adminRegisterMessage",
            data.message || "Registration successful. Please log in.",
            true
        );

        document.getElementById("adminRegisterForm").reset();

        showAdminLoginForm();

    } catch (error) {
        showMessage("adminRegisterMessage", error.message);
    } finally {
        button.disabled = false;
        button.innerHTML = 'Create Admin Account <i data-lucide="arrow-right"></i>';
        refreshIcons();
    }
}


// ---------------- OPEN DASHBOARD ----------------

function openDashboard() {
    document.getElementById("adminAuthSection").hidden = true;
    document.getElementById("dashboardSection").hidden = false;

    const name = getAdminName();

    document.getElementById("adminNameDisplay").textContent = name;
    document.getElementById("welcomeAdminName").textContent = name;
    document.getElementById("adminInitial").textContent = getInitial(name);

    showPage("dashboard");
    refreshIcons();
}


// ---------------- DASHBOARD NAVIGATION ----------------

function showPage(pageId) {
    document.querySelectorAll(".admin-page").forEach(page => {
        page.hidden = page.id !== pageId;
    });

    document.querySelectorAll(".sidebar .nav-link").forEach(link => {
        link.classList.remove("active");

        const action = link.getAttribute("onclick") || "";

        if (action.includes("'" + pageId + "'")) {
            link.classList.add("active");
        }
    });

    const titles = {
        dashboard: "Dashboard",
        orders: "Orders",
        trials: "Appointments",
        customers: "Customers",
        designs: "Designs",
        fabrics: "Fabrics",
        measurements: "Measurements",
        tailors: "Tailors",
        payments: "Payments",
        reviews: "Reviews",
        offers: "Offers",
        settings: "Settings"
    };

    document.getElementById("currentPageTitle").textContent =
        titles[pageId] || "Dashboard";

    document.getElementById("adminSidebar").classList.remove("open");
    document.getElementById("mobileOverlay").classList.remove("show");

    refreshIcons();

    if (pageId === "measurements") {
        loadMeasurements();
    }

    if (pageId === "tailors") {
        loadTailors();
    }
}



// ---------------- CUSTOMER MEASUREMENTS ----------------

async function loadMeasurements() {
    const table = document.getElementById("measurementsTable");
    if (!table) return;

    table.innerHTML = `
        <tr><td colspan="12" class="empty-state">
            Loading customer measurements...
        </td></tr>
    `;

    try {
        const data = await apiRequest("/api/admin/measurements");

        measurementRecords = data.measurements || [];

        renderMeasurements();

    } catch (error) {
        console.error("Measurements loading error:", error);

        table.innerHTML = `
            <tr><td colspan="12" class="empty-state">
                ${escapeHTML(error.message)}
            </td></tr>
        `;

        setText("measurementCount", "Unable to load records");
    }
}

function renderMeasurements() {
    const table = document.getElementById("measurementsTable");
    const searchInput = document.getElementById("measurementSearch");

    if (!table) return;

    const search = (searchInput?.value || "").trim().toLowerCase();

    const filtered = measurementRecords.filter(record => {
        const searchable = [
            record.customer_id,
            record.customer_name,
            record.email,
            record.phone,
            record.address
        ].join(" ").toLowerCase();

        return searchable.includes(search);
    });

    setText(
        "measurementCount",
        `${filtered.length} ${filtered.length === 1 ? "record" : "records"}`
    );

    if (!filtered.length) {
        table.innerHTML = `
            <tr>
                <td colspan="12" class="empty-state">
                    ${measurementRecords.length
                        ? "No matching customer measurements found."
                        : "No customer measurements have been saved yet."}
                </td>
            </tr>
        `;
        return;
    }

    const fields = [
        "customer_id",
        "customer_name",
        "email",
        "phone",
        "address",
        "height_cm",
        "shoulder_cm",
        "bust_cm",
        "waist_cm",
        "hip_cm",
        "sleeve_cm",
        "dress_length_cm"
    ];

    table.innerHTML = filtered.map(record => `
        <tr>
            ${fields.map(field => {
                const value = getValue(record, field);
                return `<td>${escapeHTML(value === "" ? "—" : value)}</td>`;
            }).join("")}
        </tr>
    `).join("");
}

// ---------------- MOBILE SIDEBAR ----------------

function toggleSidebar() {
    document.getElementById("adminSidebar").classList.toggle("open");
    document.getElementById("mobileOverlay").classList.toggle("show");
}


// ---------------- LOAD DASHBOARD DATA ----------------

async function loadDashboard() {
    try {
        const data = await apiRequest("/api/admin/dashboard");

        const source = data.dashboard || data.data || data;

        dashboardData.orders =
            source.orders || [];

        dashboardData.appointments =
            source.appointments || [];

        dashboardData.customers =
            source.customers || [];

        dashboardData.reviews =
            source.reviews || [];

        updateStatistics(source);
        renderOrders();
        renderAppointments();
        renderCustomers();
        renderPayments();
        renderReviews(source);

    } catch (error) {
        console.error("Dashboard loading error:", error);
    }
}


// ---------------- UPDATE STATISTICS ----------------

function normalizeOrderStatus(value) {
    return String(value || "")
        .trim()
        .toLowerCase()
        .replace(/[_-]+/g, " ")
        .replace(/\s+/g, " ");
}

function countStatus(orders, statuses) {
    return orders.filter(order => {
        const status = normalizeOrderStatus(
            getValue(order, "status", "order_status", "orderStatus")
        );
        return statuses.includes(status);
    }).length;
}

function updateStatistics(data = {}) {
    const orders = dashboardData.orders || [];
    const appointments = dashboardData.appointments || [];
    const customers = dashboardData.customers || [];

    const pending = orders.filter(order => {
        const status = normalizeOrderStatus(order.status);
        return !["completed", "cancelled", "delivered"].includes(status);
    });

    setText("totalCustomers", data.total_customers ?? customers.length);
    setText("totalAppointments", data.total_appointments ?? appointments.length);
    setText("totalOrders", data.total_orders ?? orders.length);
    setText("pendingOrders", data.pending_orders ?? pending.length);

    setText("receivedCount", countStatus(orders, ["placed", "received", "confirmed"]));
    setText("measuredCount", countStatus(orders, ["measured", "measurement completed"]));
    setText("stitchingCount", countStatus(orders, ["in progress", "stitching", "stitching in progress"]));
    setText("trialCount", countStatus(orders, ["trial", "trial pending", "trial in progress"]));
    setText("readyCount", countStatus(orders, ["ready", "ready for delivery"]));

    const delivered = orders.filter(order => {
        const orderStatus = normalizeOrderStatus(order.status);
        const deliveryStatus = normalizeOrderStatus(
            getValue(order, "delivery_status", "deliveryStatus")
        );

        return ["completed", "delivered"].includes(orderStatus) ||
               deliveryStatus === "delivered";
    }).length;

    setText("deliveredCount", delivered);
}

function normalizeOrderStatus(value) {
    return String(value || "").trim().toLowerCase();
}

function countStatus(orders, statuses) {
    return orders.filter(order =>
        statuses.includes(normalizeOrderStatus(getValue(order, "status")))
    ).length;
}

function setText(id, value) {
    const element = document.getElementById(id);
    if (element) element.textContent = value;
}


// ---------------- RENDER ORDERS ----------------

function renderOrders() {
    const recentTable = document.getElementById("ordersTable");
    const allTable = document.getElementById("allOrdersTable");

    if (!dashboardData.orders.length) {
        recentTable.innerHTML = `
            <tr><td colspan="5" class="empty-state">No orders available yet.</td></tr>
        `;

        allTable.innerHTML = `
            <tr><td colspan="12" class="empty-state">No orders available yet.</td></tr>
        `;
        return;
    }

    const recent = dashboardData.orders.slice(0, 5);

    recentTable.innerHTML = recent.map(order => `
        <tr>
            <td>#${escapeHTML(getValue(order, "id", "order_id"))}</td>
            <td>${escapeHTML(getValue(order, "customer_name", "name"))}</td>
            <td>${escapeHTML(getValue(order, "outfit_type", "outfit"))}</td>
            <td>${escapeHTML(getValue(order, "order_date", "created_at", "date"))}</td>
            <td>
                <span class="status ${getStatusClass(getValue(order, "status"))}">
                    ${escapeHTML(getValue(order, "status") || "Placed")}
                </span>
            </td>
        </tr>
    `).join("");

    allTable.innerHTML = dashboardData.orders.map(order => {
        const id = getValue(order, "id", "order_id");
        const deliveryStatus = getValue(order, "delivery_status") || "Not Assigned";

        return `
            <tr>
                <td>#${escapeHTML(id)}</td>
                <td>${escapeHTML(getValue(order, "customer_name", "name"))}</td>
                <td>${escapeHTML(getValue(order, "outfit_type", "outfit"))}</td>
                <td>${escapeHTML(getValue(order, "color", "colour"))}</td>
                <td>${escapeHTML(getValue(order, "fabric"))}</td>
                <td>${escapeHTML(getValue(order, "occasion"))}</td>
                <td>
                    <span class="status ${getStatusClass(getValue(order, "status"))}">
                        ${escapeHTML(getValue(order, "status") || "Placed")}
                    </span>
                </td>
                <td>
                    <select onchange="updateOrderStatus('${escapeHTML(id)}', this.value)"
                        class="payment-status-select">
                        ${ORDER_STATUSES.map(status => `
                            <option value="${status}"
                                ${String(getValue(order, "status")).toLowerCase() === status.toLowerCase() ? "selected" : ""}>
                                ${status}
                            </option>
                        `).join("")}
                    </select>
                </td>
                <td>
                    <input type="text"
                        id="delivery-name-${escapeHTML(id)}"
                        placeholder="Delivery person"
                        value="${escapeHTML(getValue(order, "delivery_person_name") || "")}"
                        style="width:130px;padding:8px;">
                </td>
                <td>
                    <input type="tel"
                        id="delivery-phone-${escapeHTML(id)}"
                        placeholder="Phone number"
                        value="${escapeHTML(getValue(order, "delivery_person_phone") || "")}"
                        style="width:130px;padding:8px;">
                </td>
                <td>
                    <select id="delivery-status-${escapeHTML(id)}"
                        class="payment-status-select">
                        ${["Not Assigned", "Assigned", "Out for Delivery", "Delivered"].map(status => `
                            <option value="${status}"
                                ${deliveryStatus === status ? "selected" : ""}>
                                ${status}
                            </option>
                        `).join("")}
                    </select>
                </td>
                <td>
                    <button type="button"
                        onclick="saveDeliveryAssignment('${escapeHTML(id)}')">
                        Save
                    </button>
                </td>
            </tr>
        `;
    }).join("");
}


// ---------------- UPDATE ORDER STATUS ----------------

async function updateOrderStatus(orderId, status) {
    try {
        await apiRequest(`/api/admin/orders/${encodeURIComponent(orderId)}`, {
            method: "PATCH",
            body: JSON.stringify({ status })
        });

        alert("Order status updated successfully.");
        await loadDashboard();

    } catch (error) {
        alert(error.message);
    }
}


async function saveDeliveryAssignment(orderId) {
    const nameInput = document.getElementById(`delivery-name-${orderId}`);
    const phoneInput = document.getElementById(`delivery-phone-${orderId}`);
    const statusInput = document.getElementById(`delivery-status-${orderId}`);

    const delivery_person_name = nameInput.value.trim();
    const delivery_person_phone = phoneInput.value.trim();
    const delivery_status = statusInput.value;

    if (delivery_status !== "Not Assigned" &&
        (!delivery_person_name || !delivery_person_phone)) {
        alert("Enter the delivery person's name and phone number.");
        return;
    }

    try {
        const result = await apiRequest(
            `/api/admin/orders/${encodeURIComponent(orderId)}/delivery`,
            {
                method: "PATCH",
                body: JSON.stringify({
                    delivery_person_name,
                    delivery_person_phone,
                    delivery_status
                })
            }
        );

        alert(result.message || "Delivery details updated successfully.");
        await loadDashboard();

    } catch (error) {
        alert(error.message);
    }
}


// ---------------- RENDER APPOINTMENTS ----------------

function renderAppointments() {
    const recentTable = document.getElementById("appointmentsTable");
    const allTable = document.getElementById("allAppointmentsTable");

    if (!dashboardData.appointments.length) {
        recentTable.innerHTML = `
            <tr><td colspan="5" class="empty-state">No appointments available yet.</td></tr>
        `;

        allTable.innerHTML = `
            <tr><td colspan="7" class="empty-state">No appointments available yet.</td></tr>
        `;
        return;
    }

    recentTable.innerHTML = dashboardData.appointments.slice(0, 5).map(item => `
        <tr>
            <td>#${escapeHTML(getValue(item, "id", "appointment_id"))}</td>
            <td>${escapeHTML(getValue(item, "customer_name", "name"))}</td>
            <td>${escapeHTML(getValue(item, "date", "appointment_date"))}</td>
            <td>${escapeHTML(getValue(item, "time", "appointment_time"))}</td>
            <td>
                <span class="status ${getStatusClass(getValue(item, "status"))}">
                    ${escapeHTML(getValue(item, "status") || "Requested")}
                </span>
            </td>
        </tr>
    `).join("");

    allTable.innerHTML = dashboardData.appointments.map(item => {
        const id = getValue(item, "id", "appointment_id");

        return `
            <tr>
                <td>#${escapeHTML(id)}</td>
                <td>${escapeHTML(getValue(item, "customer_name", "name"))}</td>
                <td>${escapeHTML(getValue(item, "date", "appointment_date"))}</td>
                <td>${escapeHTML(getValue(item, "time", "appointment_time"))}</td>
                <td>${escapeHTML(getValue(item, "purpose", "appointment_purpose"))}</td>
                <td>
                    <span class="status ${getStatusClass(getValue(item, "status"))}">
                        ${escapeHTML(getValue(item, "status") || "Requested")}
                    </span>
                </td>
                <td>
                    <select onchange="updateAppointmentStatus('${escapeHTML(id)}', this.value)"
                        style="padding:8px;border:1px solid #DCE3EC;border-radius:7px;">
                        ${APPOINTMENT_STATUSES.map(status => `
                            <option value="${status}"
                                ${String(getValue(item, "status")).toLowerCase() === status.toLowerCase() ? "selected" : ""}>
                                ${status}
                            </option>
                        `).join("")}
                    </select>
                </td>
            </tr>
        `;
    }).join("");
}


// ---------------- UPDATE APPOINTMENT STATUS ----------------

async function updateAppointmentStatus(appointmentId, status) {
    try {
        await apiRequest(`/api/admin/appointments/${encodeURIComponent(appointmentId)}`, {
            method: "PATCH",
            body: JSON.stringify({ status })
        });

        alert("Appointment status updated successfully.");
        await loadDashboard();

    } catch (error) {
        alert(error.message);
    }
}


// ---------------- RENDER CUSTOMERS ----------------

function renderCustomers() {
    const table = document.getElementById("customersTable");

    if (!dashboardData.customers.length) {
        table.innerHTML = `
            <tr><td colspan="4" class="empty-state">No customers available yet.</td></tr>
        `;
        return;
    }

    table.innerHTML = dashboardData.customers.map(customer => `
        <tr>
            <td>#${escapeHTML(getValue(customer, "id", "customer_id"))}</td>
            <td>${escapeHTML(getValue(customer, "name", "full_name"))}</td>
            <td>${escapeHTML(getValue(customer, "email"))}</td>
            <td>${escapeHTML(getValue(customer, "phone", "phone_number") || "â€”")}</td>
        </tr>
    `).join("");
}




// ---------------- PAYMENT MANAGEMENT ----------------

function formatRupees(amount) {
    const value = Number(amount || 0);

    return "₹" + value.toLocaleString("en-IN", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });
}

function renderPayments() {
    const table = document.getElementById("paymentsTable");

    if (!table) return;

    const orders = dashboardData.orders || [];

    const paidOrders = orders.filter(order =>
        String(getValue(order, "payment_status") || "Pending").toLowerCase() === "paid"
    );

    const pendingOrders = orders.filter(order =>
        String(getValue(order, "payment_status") || "Pending").toLowerCase() === "pending"
    );

    const paidTotal = paidOrders.reduce((sum, order) =>
        sum + Number(getValue(order, "estimated_price") || 0), 0
    );

    const pendingTotal = pendingOrders.reduce((sum, order) =>
        sum + Number(getValue(order, "estimated_price") || 0), 0
    );

    const allTotal = orders.reduce((sum, order) =>
        sum + Number(getValue(order, "estimated_price") || 0), 0
    );

    setText("paymentTotalOrders", orders.length);
    setText("paymentTotalAmount", formatRupees(allTotal));
    setText("paymentPaidAmount", formatRupees(paidTotal));
    setText("paymentPendingAmount", formatRupees(pendingTotal));

    if (!orders.length) {
        table.innerHTML = `
            <tr>
                <td colspan="7" class="empty-state">
                    No order payment records available yet.
                </td>
            </tr>
        `;
        return;
    }

    table.innerHTML = orders.map(order => {
        const id = getValue(order, "id", "order_id");
        const status = getValue(order, "payment_status") || "Pending";

        return `
            <tr>
                <td>#${escapeHTML(id)}</td>
                <td>${escapeHTML(getValue(order, "customer_name", "name") || "Customer")}</td>
                <td>${escapeHTML(getValue(order, "outfit_type", "outfit") || "—")}</td>
                <td>${escapeHTML(getValue(order, "payment_mode") || "Not specified")}</td>
                <td>${formatRupees(getValue(order, "estimated_price"))}</td>
                <td>${escapeHTML(getValue(order, "payment_reference") || "Not submitted")}</td>
                <td>
                    <span class="status ${getStatusClass(status)}">
                        ${escapeHTML(status)}
                    </span>
                </td>
                <td>
                    <select
                        onchange="updatePaymentStatus('${escapeHTML(id)}', this.value)"
                        aria-label="Update payment status for order ${escapeHTML(id)}"
                        style="padding:8px;border:1px solid #DCE3EC;border-radius:7px;"
                    >
                        ${["Pending", "Paid", "Partially Paid", "Refunded"].map(option => `
                            <option value="${option}"
                                ${status.toLowerCase() === option.toLowerCase() ? "selected" : ""}>
                                ${option}
                            </option>
                        `).join("")}
                    </select>
                </td>
            </tr>
        `;
    }).join("");
}

async function updatePaymentStatus(orderId, paymentStatus) {
    try {
        const result = await apiRequest(
            `/api/admin/payments/${encodeURIComponent(orderId)}`,
            {
                method: "PATCH",
                body: JSON.stringify({ payment_status: paymentStatus })
            }
        );

        alert(result.message || "Payment status updated successfully.");
        await loadDashboard();

    } catch (error) {
        alert(error.message);
        await loadDashboard();
    }
}



/* ---------------- CUSTOMER REVIEWS ---------------- */

function renderReviews(source = {}) {
    const table = document.getElementById("adminReviewsTable");
    if (!table) return;

    const reviews = dashboardData.reviews || [];
    const average = Number(source.average_rating || 0);

    setText("adminReviewCount", source.total_reviews ?? reviews.length);
    setText("adminAverageRating", average.toFixed(1) + " / 5");

    const rounded = Math.round(average);
    setText(
        "adminReviewStars",
        "★".repeat(rounded) + "☆".repeat(5 - rounded)
    );

    if (!reviews.length) {
        table.innerHTML = `
            <tr>
                <td colspan="5" class="empty-state">
                    No customer reviews have been submitted yet.
                </td>
            </tr>
        `;
        return;
    }

    table.innerHTML = reviews.map(review => {
        const id = Number(getValue(review, "id"));
        const rating = Math.max(0, Math.min(5, Number(getValue(review, "rating")) || 0));
        const dateValue = getValue(review, "created_at") || "—";

        return `
            <tr>
                <td>
                    <strong>${escapeHTML(getValue(review, "customer_name") || "Customer")}</strong>
                    <br>
                    <small>${escapeHTML(getValue(review, "email") || "")}</small>
                </td>
                <td>
                    <span class="admin-review-stars">
                        ${"★".repeat(rating)}${"☆".repeat(5 - rating)}
                    </span>
                    <br>
                    <small>${rating} / 5</small>
                </td>
                <td><div class="admin-review-text">${escapeHTML(getValue(review, "review_text"))}</div></td>
                <td>${escapeHTML(dateValue)}</td>
                <td>
                    <button class="review-delete-button"
                        onclick="deleteCustomerReview(${id})">
                        Delete
                    </button>
                </td>
            </tr>
        `;
    }).join("");
}

async function deleteCustomerReview(reviewId) {
    if (!Number.isInteger(reviewId) || reviewId < 1) return;

    if (!confirm("Are you sure you want to delete this customer review?")) {
        return;
    }

    try {
        await apiRequest(
            `/api/admin/reviews/${reviewId}`,
            { method: "DELETE" }
        );

        await loadDashboard();
        alert("Review deleted successfully.");

    } catch (error) {
        alert(error.message);
    }
}


// ---------------- TAILOR MANAGEMENT ----------------

let tailorRecords = [];

async function loadTailors() {
    const table = document.getElementById("tailorsTable");
    if (!table) return;

    table.innerHTML = `
        <tr><td colspan="7" class="empty-state">
            Loading tailoring team...
        </td></tr>
    `;

    try {
        const data = await apiRequest("/api/admin/tailors");
        tailorRecords = data.tailors || [];
        renderTailors();
    } catch (error) {
        table.innerHTML = `
            <tr><td colspan="7" class="empty-state">
                ${escapeHTML(error.message)}
            </td></tr>
        `;
    }
}

function renderTailors() {
    const table = document.getElementById("tailorsTable");
    const search = (
        document.getElementById("tailorSearch")?.value || ""
    ).trim().toLowerCase();

    if (!table) return;

    const filtered = tailorRecords.filter(tailor => {
        const searchable = [
            tailor.name,
            tailor.phone,
            tailor.email,
            tailor.specialisation
        ].join(" ").toLowerCase();

        return searchable.includes(search);
    });

    setText(
        "tailorCount",
        `${filtered.length} ${filtered.length === 1 ? "tailor" : "tailors"}`
    );

    if (!filtered.length) {
        table.innerHTML = `
            <tr><td colspan="7" class="empty-state">
                ${tailorRecords.length
                    ? "No matching tailors found."
                    : "No tailors added yet. Add your first tailor above."}
            </td></tr>
        `;
    } else {
        table.innerHTML = filtered.map(tailor => {
            const id = Number(tailor.id);

            return `
                <tr>
                    <td>#${escapeHTML(id)}</td>
                    <td><strong>${escapeHTML(tailor.name || "—")}</strong></td>
                    <td>${escapeHTML(tailor.phone || "—")}</td>
                    <td>${escapeHTML(tailor.email || "—")}</td>
                    <td>${escapeHTML(tailor.specialisation || "—")}</td>
                    <td>${escapeHTML(tailor.assigned_orders ?? 0)}</td>
                    <td>
                        <button type="button" class="btn btn-secondary"
                            onclick="editTailor(${id})">
                            Edit
                        </button>
                        <button type="button" class="btn btn-secondary"
                            onclick="deleteTailor(${id})">
                            Delete
                        </button>
                    </td>
                </tr>
            `;
        }).join("");
    }

    populateTailorAssignmentOptions();
    refreshIcons();
}

function populateTailorAssignmentOptions() {
    const tailorSelect = document.getElementById("assignmentTailor");
    const orderSelect = document.getElementById("assignmentOrder");

    if (!tailorSelect || !orderSelect) return;

    const selectedTailor = tailorSelect.value;
    const selectedOrder = orderSelect.value;

    tailorSelect.innerHTML = `
        <option value="">Choose a tailor</option>
        ${tailorRecords.map(tailor => `
            <option value="${escapeHTML(tailor.id)}">
                ${escapeHTML(tailor.name)}
                — ${escapeHTML(tailor.specialisation || "General Tailoring")}
            </option>
        `).join("")}
    `;

    const orders = dashboardData.orders || [];

    orderSelect.innerHTML = `
        <option value="">Choose an order</option>
        ${orders.map(order => {
            const id = getValue(order, "id", "order_id");
            const customer = getValue(order, "customer_name", "name") || "Customer";
            const outfit = getValue(order, "outfit_type", "outfit") || "Custom outfit";
            const status = getValue(order, "status") || "Placed";

            return `
                <option value="${escapeHTML(id)}">
                    #${escapeHTML(id)} — ${escapeHTML(customer)}
                    — ${escapeHTML(outfit)} (${escapeHTML(status)})
                </option>
            `;
        }).join("")}
    `;

    if (selectedTailor) tailorSelect.value = selectedTailor;
    if (selectedOrder) orderSelect.value = selectedOrder;
}

async function handleTailorSubmit(event) {
    event.preventDefault();

    const id = document.getElementById("tailorId").value;

    const tailor = {
        name: document.getElementById("tailorName").value.trim(),
        phone: document.getElementById("tailorPhone").value.trim(),
        email: document.getElementById("tailorEmail").value.trim(),
        specialisation: document.getElementById("tailorSpecialisation").value,
        notes: document.getElementById("tailorNotes").value.trim()
    };

    const button = document.getElementById("tailorSubmitButton");
    button.disabled = true;

    try {
        const result = await apiRequest(
            id
                ? `/api/admin/tailors/${encodeURIComponent(id)}`
                : "/api/admin/tailors",
            {
                method: id ? "PATCH" : "POST",
                body: JSON.stringify(tailor)
            }
        );

        showMessage(
            "tailorMessage",
            result.message || (id ? "Tailor updated." : "Tailor added."),
            true
        );

        resetTailorForm();
        await loadTailors();

    } catch (error) {
        showMessage("tailorMessage", error.message);
    } finally {
        button.disabled = false;
    }
}

function editTailor(tailorId) {
    const tailor = tailorRecords.find(
        item => Number(item.id) === Number(tailorId)
    );

    if (!tailor) return;

    document.getElementById("tailorId").value = tailor.id;
    document.getElementById("tailorName").value = tailor.name || "";
    document.getElementById("tailorPhone").value = tailor.phone || "";
    document.getElementById("tailorEmail").value = tailor.email || "";
    document.getElementById("tailorSpecialisation").value =
        tailor.specialisation || "";
    document.getElementById("tailorNotes").value = tailor.notes || "";

    setText("tailorFormTitle", "Edit Tailor");

    const button = document.getElementById("tailorSubmitButton");
    button.innerHTML = '<i data-lucide="save"></i> Update Tailor';

    document.getElementById("tailorCancelButton").hidden = false;

    showMessage("tailorMessage", "");
    document.getElementById("tailorForm").scrollIntoView({
        behavior: "smooth",
        block: "start"
    });

    refreshIcons();
}

function resetTailorForm() {
    const form = document.getElementById("tailorForm");
    if (!form) return;

    form.reset();
    document.getElementById("tailorId").value = "";

    setText("tailorFormTitle", "Add Tailor");

    const button = document.getElementById("tailorSubmitButton");
    button.innerHTML = '<i data-lucide="user-plus"></i> Add Tailor';

    document.getElementById("tailorCancelButton").hidden = true;
    showMessage("tailorMessage", "");
    refreshIcons();
}

async function deleteTailor(tailorId) {
    const tailor = tailorRecords.find(
        item => Number(item.id) === Number(tailorId)
    );

    if (!tailor) return;

    if (!confirm(
        `Delete ${tailor.name} from the tailoring team?`
    )) {
        return;
    }

    try {
        const result = await apiRequest(
            `/api/admin/tailors/${encodeURIComponent(tailorId)}`,
            { method: "DELETE" }
        );

        showMessage(
            "tailorMessage",
            result.message || "Tailor deleted successfully.",
            true
        );

        await loadTailors();
    } catch (error) {
        showMessage("tailorMessage", error.message);
    }
}

async function handleTailorAssignment(event) {
    event.preventDefault();

    const tailorId = document.getElementById("assignmentTailor").value;
    const orderId = document.getElementById("assignmentOrder").value;

    if (!tailorId || !orderId) {
        showMessage("assignmentMessage", "Please select both a tailor and an order.");
        return;
    }

    try {
        const result = await apiRequest(
            `/api/admin/tailors/${encodeURIComponent(tailorId)}/assign`,
            {
                method: "POST",
                body: JSON.stringify({ order_id: Number(orderId) })
            }
        );

        showMessage(
            "assignmentMessage",
            result.message || "Order assigned successfully.",
            true
        );

        document.getElementById("assignmentForm").reset();

        await loadTailors();
    } catch (error) {
        showMessage("assignmentMessage", error.message);
    }
}



// ====================================================
//                 OFFERS MANAGEMENT
// ====================================================

let offerRecords = [];

function offerDiscountLabel(offer) {
    if (offer.discount_type === "free_delivery") return "Free Delivery";
    if (offer.discount_type === "percentage") {
        return `${Number(offer.discount_value)}% off`;
    }
    return `${formatRupees(offer.discount_value)} off`;
}

function offerCurrentStatus(offer) {
    if (!Number(offer.is_active)) return "Inactive";

    const today = new Date();
    today.setHours(0, 0, 0, 0);

    const start = new Date(`${offer.start_date}T00:00:00`);
    const end = new Date(`${offer.end_date}T00:00:00`);

    if (today < start) return "Scheduled";
    if (today > end) return "Expired";
    return "Active";
}

async function loadOffers() {
    const table = document.getElementById("offersTable");
    if (!table) return;

    table.innerHTML = '<tr><td colspan="6">Loading offers...</td></tr>';

    try {
        const data = await apiRequest("/api/admin/offers");
        offerRecords = data.offers || [];
        renderOffers();
    } catch (error) {
        table.innerHTML =
            `<tr><td colspan="6">${escapeHTML(error.message)}</td></tr>`;
    }
}

function renderOffers() {
    const table = document.getElementById("offersTable");
    if (!table) return;

    if (!offerRecords.length) {
        table.innerHTML =
            '<tr><td colspan="6">No offers found. Create your first offer above.</td></tr>';
        return;
    }

    table.innerHTML = offerRecords.map(offer => {
        const status = offerCurrentStatus(offer);
        const statusClass = status === "Active" ? "" : "inactive";

        return `
            <tr>
                <td>
                    <strong>${escapeHTML(offer.title)}</strong><br>
                    <small>${escapeHTML(offer.description || "")}</small>
                </td>
                <td><strong>${escapeHTML(offer.coupon_code)}</strong></td>
                <td>${escapeHTML(offerDiscountLabel(offer))}</td>
                <td>${escapeHTML(offer.start_date)}<br>to ${escapeHTML(offer.end_date)}</td>
                <td><span class="offer-status ${statusClass}">${status}</span></td>
                <td>
                    <button class="offer-action-btn"
                        onclick="editOffer(${Number(offer.id)})">Edit</button>
                    <button class="offer-action-btn delete"
                        type="button"
                        onclick="window.deleteOffer(${Number(offer.id)})">Delete</button>
                </td>
            </tr>
        `;
    }).join("");

    refreshIcons();
}

async function handleOfferSubmit(event) {
    event.preventDefault();

    const form = document.getElementById("offerForm");
    const id = document.getElementById("offerId").value || form.dataset.editingId || "";
    const discountType = document.getElementById("offerType").value;

    const payload = {
        title: document.getElementById("offerTitle").value.trim(),
        coupon_code: document.getElementById("offerCode").value.trim().toUpperCase(),
        description: document.getElementById("offerDescription").value.trim(),
        discount_type: discountType,
        discount_value: discountType === "free_delivery"
            ? 0 : Number(document.getElementById("offerValue").value),
        start_date: document.getElementById("offerStart").value,
        end_date: document.getElementById("offerEnd").value,
        is_active: document.getElementById("offerActive").checked
    };

    const message = document.getElementById("offerMessage");
    message.textContent = "Saving...";
    message.style.color = "#777";

    try {
        const result = await apiRequest(
            id ? `/api/admin/offers/${encodeURIComponent(id)}` : "/api/admin/offers",
            {
                method: id ? "PATCH" : "POST",
                body: JSON.stringify(payload)
            }
        );

        message.textContent = result.message || "Offer saved.";
        message.style.color = "#267347";

        resetOfferForm();
        await loadOffers();
    } catch (error) {
        message.textContent = error.message;
        message.style.color = "#C13D3D";
    }
}

function editOffer(offerId) {
    const offer = offerRecords.find(item => Number(item.id) === Number(offerId));
    if (!offer) return;

    document.getElementById("offerId").value = offer.id;
    document.getElementById("offerForm").dataset.editingId = offer.id;
    document.getElementById("offerTitle").value = offer.title || "";
    document.getElementById("offerCode").value = offer.coupon_code || "";
    document.getElementById("offerDescription").value = offer.description || "";
    document.getElementById("offerType").value = offer.discount_type;
    document.getElementById("offerValue").value = offer.discount_value;
    document.getElementById("offerStart").value = String(offer.start_date).slice(0, 10);
    document.getElementById("offerEnd").value = String(offer.end_date).slice(0, 10);
    document.getElementById("offerActive").checked = Boolean(Number(offer.is_active));

    document.getElementById("offerFormTitle").textContent = "Edit Offer";
    document.getElementById("offerSubmitButton").textContent = "Update Offer";
    document.getElementById("offerFormCard").scrollIntoView({ behavior: "smooth" });
    showMessage("offerMessage", "");
}

function resetOfferForm() {
    const form = document.getElementById("offerForm");
    if (!form) return;

    form.reset();
    document.getElementById("offerId").value = "";
    delete document.getElementById("offerForm").dataset.editingId;
    document.getElementById("offerActive").checked = true;
    document.getElementById("offerFormTitle").textContent = "Create New Offer";
    document.getElementById("offerSubmitButton").textContent = "Save Offer";
    showMessage("offerMessage", "");

    const today = new Date();
    const localToday = new Date(today.getTime() - today.getTimezoneOffset() * 60000)
        .toISOString().slice(0, 10);

    document.getElementById("offerStart").value = localToday;
    document.getElementById("offerEnd").value = localToday;
}

document.addEventListener("click", function (event) {
    const button = event.target.closest("[data-delete-offer]");
    if (!button) return;

    event.preventDefault();
    deleteOffer(button.dataset.deleteOffer);
});

window.deleteOffer = async function(offerId) {
    const offer = offerRecords.find(item => Number(item.id) === Number(offerId));
    if (!offer) {
        alert("Offer not found. Please refresh the page.");
        return;
    }

    if (!confirm(`Delete the offer "${offer.title}" (${offer.coupon_code})?`)) return;

    try {
        const result = await apiRequest(
            `/api/admin/offers/${encodeURIComponent(offerId)}`,
            { method: "DELETE" }
        );
        showMessage("offerMessage", result.message || "Offer deleted.", true);
        await loadOffers();
    } catch (error) {
        showMessage("offerMessage", error.message);
        alert("Delete failed: " + error.message);
    }
};

async function deleteOffer(offerId) {
    const offer = offerRecords.find(item => Number(item.id) === Number(offerId));
    if (!offer) return;

    if (!confirm(`Delete the offer "${offer.title}" (${offer.coupon_code})?`)) {
        return;
    }

    try {
        const result = await apiRequest(
            `/api/admin/offers/${encodeURIComponent(offerId)}`,
            { method: "DELETE" }
        );

        showMessage("offerMessage", result.message || "Offer deleted.", true);
        await loadOffers();
    } catch (error) {
        showMessage("offerMessage", error.message);
    }
}


// ---------------- LOGOUT ----------------

async function logout() {
    try {
        await apiRequest("/api/logout", {
            method: "POST"
        });
    } catch (error) {
        console.error("Logout request:", error.message);
    }

    currentAdmin = null;

    dashboardData = {
        appointments: [],
        orders: [],
        customers: [],
        reviews: []
    };

    document.getElementById("dashboardSection").hidden = true;
    document.getElementById("adminAuthSection").hidden = false;

    document.getElementById("adminLoginForm").reset();
    document.getElementById("adminRegisterForm").reset();

    showAdminLoginForm();
}


// ---------------- ICONS ----------------

function refreshIcons() {
    if (window.lucide) {
        lucide.createIcons();
    }
}


// ---------------- INITIALIZE ----------------

document.addEventListener("DOMContentLoaded", function () {

    const measurementSearch = document.getElementById("measurementSearch");

    if (measurementSearch) {
        measurementSearch.addEventListener("input", renderMeasurements);
    }


    document.getElementById("adminLoginForm")
        .addEventListener("submit", handleAdminLogin);

    document.getElementById("adminRegisterForm")
        .addEventListener("submit", handleAdminRegister);

    document.getElementById("tailorForm")
        .addEventListener("submit", handleTailorSubmit);

    document.getElementById("assignmentForm")
        .addEventListener("submit", handleTailorAssignment);

    document.getElementById("tailorSearch")
        .addEventListener("input", renderTailors);

    refreshIcons();
});

/* SUPPORT STAFF MANAGEMENT PANEL */
(() => {
    const panel = document.getElementById("supportStaffPanel");
    const launch = document.getElementById("supportStaffNav");
    if (!panel || !launch) return;

    const rows = document.getElementById("supportStaffRows");
    const message = document.getElementById("supportStaffMessage");
    const form = document.getElementById("supportStaffForm");

    const escapeStaffHTML = value => String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    })[char]);

    async function staffRequest(url, options = {}) {
        const response = await fetch(url, {
            ...options,
            credentials: "include",
            headers: {
                "Content-Type": "application/json",
                ...(options.headers || {})
            }
        });
        const data = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(data.error || data.message || "Request failed.");
        return data;
    }

    async function loadSupportStaff() {
        rows.innerHTML = '<tr><td colspan="5">Loading...</td></tr>';
        try {
            const data = await staffRequest("/api/admin/support-staff");
            if (!data.staff || !data.staff.length) {
                rows.innerHTML = '<tr><td colspan="5">No support staff accounts created yet.</td></tr>';
                return;
            }

            rows.innerHTML = data.staff.map(staff => {
                const active = Number(staff.is_active) === 1 || staff.is_active === true;
                const date = staff.created_at
                    ? new Date(staff.created_at).toLocaleDateString()
                    : "—";
                return `
                    <tr>
                        <td>${escapeStaffHTML(staff.full_name)}</td>
                        <td>${escapeStaffHTML(staff.email)}</td>
                        <td><span class="support-status ${active ? "active" : "inactive"}">
                            ${active ? "Active" : "Inactive"}
                        </span></td>
                        <td>${escapeStaffHTML(date)}</td>
                        <td>
                            <button type="button" class="support-panel-btn secondary"
                                data-support-toggle="${Number(staff.id)}"
                                data-support-active="${active ? "1" : "0"}">
                                ${active ? "Deactivate" : "Activate"}
                            </button>
                        </td>
                    </tr>`;
            }).join("");
        } catch (error) {
            rows.innerHTML = `<tr><td colspan="5">${escapeStaffHTML(error.message)}</td></tr>`;
        }
    }

    launch.addEventListener("click", () => {
        panel.hidden = false;
        loadSupportStaff();
        if (window.lucide) lucide.createIcons();
    });

    document.getElementById("closeSupportStaff").addEventListener("click", () => {
        panel.hidden = true;
    });

    document.getElementById("refreshSupportStaff").addEventListener("click", loadSupportStaff);

    form.addEventListener("submit", async event => {
        event.preventDefault();
        message.textContent = "Creating account...";
        try {
            const payload = {
                name: document.getElementById("supportStaffName").value.trim(),
                email: document.getElementById("supportStaffEmail").value.trim(),
                password: document.getElementById("supportStaffPassword").value
            };
            const result = await staffRequest("/api/admin/support-staff", {
                method: "POST",
                body: JSON.stringify(payload)
            });
            message.textContent = result.message || "Support staff account created.";
            message.style.color = "#23834C";
            form.reset();
            await loadSupportStaff();
        } catch (error) {
            message.textContent = error.message;
            message.style.color = "#B45335";
        }
    });

    rows.addEventListener("click", async event => {
        const button = event.target.closest("[data-support-toggle]");
        if (!button) return;

        const id = button.dataset.supportToggle;
        const currentlyActive = button.dataset.supportActive === "1";
        button.disabled = true;

        try {
            await staffRequest(`/api/admin/support-staff/${id}`, {
                method: "PATCH",
                body: JSON.stringify({is_active: !currentlyActive})
            });
            await loadSupportStaff();
        } catch (error) {
            alert(error.message);
            button.disabled = false;
        }
    });
})();

// ===== FABRIC INVENTORY FIX =====
let fabricRecords = [];

async function loadFabrics() {
    const body = document.querySelector("#fabrics tbody");
    const count = document.getElementById("fabricCount");
    if (!body) return;
    body.innerHTML = '<tr><td colspan="7">Loading fabrics...</td></tr>';
    try {
        const data = await apiRequest("/api/admin/fabrics");
        fabricRecords = data.fabrics || [];
        renderFabrics();
    } catch (error) {
        body.innerHTML = `<tr><td colspan="7">${escapeHTML(error.message)}</td></tr>`;
        if (count) count.textContent = "Unable to load fabrics";
    }
}

function renderFabrics() {
    const body = document.querySelector("#fabrics tbody");
    const count = document.getElementById("fabricCount");
    if (!body) return;
    const search = (document.getElementById("fabricSearch")?.value || "").toLowerCase();
    const rows = fabricRecords.filter(f =>
        `${f.name} ${f.fabric_type}`.toLowerCase().includes(search)
    );
    if (count) count.textContent = `${rows.length} fabrics`;
    body.innerHTML = rows.length ? rows.map(f => `
        <tr>
            <td>${Number(f.id)}</td>
            <td>${escapeHTML(f.name)}</td>
            <td>${escapeHTML(f.fabric_type)}</td>
            <td>${Number(f.quantity)}</td>
            <td>${Number(f.low_stock_threshold)}</td>
            <td>${escapeHTML(f.stock_status || "Available")}</td>
            <td>
                <button type="button" onclick="editFabric(${Number(f.id)})">Edit</button>
                <button type="button" onclick="deleteFabric(${Number(f.id)})">Delete</button>
            </td>
        </tr>`).join("") :
        '<tr><td colspan="7">No fabrics found. Add your first fabric above.</td></tr>';
}

function resetFabricForm() {
    document.getElementById("fabricForm")?.reset();
    document.getElementById("fabricId").value = "";
    document.getElementById("fabricFormTitle").textContent = "Add New Fabric";
    document.getElementById("fabricSubmitButton").innerHTML = "Add Fabric";
    document.getElementById("fabricCancelButton").hidden = true;
}

function editFabric(id) {
    const f = fabricRecords.find(item => Number(item.id) === Number(id));
    if (!f) return;
    document.getElementById("fabricId").value = f.id;
    document.getElementById("fabricName").value = f.name;
    document.getElementById("fabricType").value = f.fabric_type;
    document.getElementById("fabricQuantity").value = f.quantity;
    document.getElementById("fabricLowStock").value = f.low_stock_threshold;
    document.getElementById("fabricFormTitle").textContent = "Edit Fabric";
    document.getElementById("fabricSubmitButton").textContent = "Update Fabric";
    document.getElementById("fabricCancelButton").hidden = false;
    document.getElementById("fabrics").scrollIntoView({behavior:"smooth"});
}

async function deleteFabric(id) {
    if (!confirm("Delete this fabric from inventory?")) return;
    try {
        await apiRequest(`/api/admin/fabrics/${id}`, {method:"DELETE"});
        await loadFabrics();
    } catch (error) {
        alert(error.message);
    }
}

document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("fabricForm");
    if (!form || form.dataset.fabricConnected) return;
    form.dataset.fabricConnected = "1";
    form.addEventListener("submit", async event => {
        event.preventDefault();
        const id = document.getElementById("fabricId").value;
        const payload = {
            name: document.getElementById("fabricName").value.trim(),
            fabric_type: document.getElementById("fabricType").value,
            quantity: document.getElementById("fabricQuantity").value,
            low_stock_threshold: document.getElementById("fabricLowStock").value
        };
        const message = document.getElementById("fabricMessage");
        try {
            await apiRequest(id ? `/api/admin/fabrics/${id}` : "/api/admin/fabrics", {
                method: id ? "PATCH" : "POST",
                body: JSON.stringify(payload)
            });
            message.textContent = id ? "Fabric updated successfully." : "Fabric added successfully.";
            message.style.color = "green";
            resetFabricForm();
            await loadFabrics();
        } catch (error) {
            message.textContent = error.message;
            message.style.color = "red";
        }
    });
    document.getElementById("fabricSearch")?.addEventListener("input", renderFabrics);
    document.getElementById("fabricCancelButton")?.addEventListener("click", resetFabricForm);
    loadFabrics();
});

const originalShowPageForFabrics = window.showPage;


// fabric-purchase-action-injected
(function () {
    async function addFabricPurchaseControls() {
        document.querySelectorAll("table").forEach(table => {
            const headers = Array.from(table.querySelectorAll("thead th"));
            const fabricIndex = headers.findIndex(th => th.textContent.trim().toLowerCase() === "fabric");
            if (fabricIndex < 0) return;

            if (!headers.some(th => th.textContent.trim() === "FABRIC PURCHASE")) {
                const th = document.createElement("th");
                th.textContent = "FABRIC PURCHASE";
                headers[fabricIndex].after(th);
            }

            table.querySelectorAll("tbody tr").forEach(row => {
                const cells = Array.from(row.children);
                if (row.dataset.fabricPurchaseAdded === "1" || !cells[fabricIndex]) return;
                const first = cells[0]?.textContent || "";
                const match = first.match(/\d+/);
                if (!match) return;
                const orderId = Number(match[0]);
                const td = document.createElement("td");
                const btn = document.createElement("button");
                btn.type = "button";
                btn.textContent = "Mark as Purchased";
                btn.addEventListener("click", async () => {
                    btn.disabled = true;
                    btn.textContent = "Saving...";
                    try {
                        const response = await fetch(`/api/admin/orders/${orderId}/fabric-purchased`, {
                            method: "PATCH",
                            credentials: "same-origin",
                            headers: {"Content-Type": "application/json"}
                        });
                        const result = await response.json();
                        if (!response.ok) throw new Error(result.error || "Could not save purchase status");
                        btn.textContent = "Fabric Purchased ✓";
                        btn.disabled = true;
                    } catch (error) {
                        alert(error.message);
                        btn.disabled = false;
                        btn.textContent = "Mark as Purchased";
                    }
                });
                td.appendChild(btn);
                cells[fabricIndex].after(td);
                row.dataset.fabricPurchaseAdded = "1";
            });
        });
    }
    document.addEventListener("DOMContentLoaded", addFabricPurchaseControls);
    new MutationObserver(addFabricPurchaseControls).observe(document.documentElement, {childList:true, subtree:true});
    setTimeout(addFabricPurchaseControls, 1000);
})();


// fabric-purchase-control-v2
(() => {
    async function addFabricPurchaseButtons() {
        document.querySelectorAll("table").forEach(table => {
            const headers = [...table.querySelectorAll("thead th")];
            const fi = headers.findIndex(h => h.textContent.trim().toLowerCase() === "fabric");
            if (fi < 0 || !headers.some(h => h.textContent.toLowerCase().includes("delivery status"))) return;
            if (!headers.some(h => h.textContent.trim().toLowerCase() === "fabric purchase")) {
                const th = document.createElement("th");
                th.textContent = "FABRIC PURCHASE";
                headers[fi].after(th);
            }
            table.querySelectorAll("tbody tr").forEach(row => {
                if (row.dataset.fabricPurchaseV2) return;
                const cells = [...row.children];
                const idMatch = (cells[0]?.textContent || "").match(/\d+/);
                if (!idMatch || !cells[fi]) return;
                const id = Number(idMatch[0]);
                const td = document.createElement("td");
                const btn = document.createElement("button");
                btn.type = "button";
                btn.textContent = "Mark as Purchased";
                btn.addEventListener("click", async () => {
                    btn.disabled = true;
                    btn.textContent = "Saving...";
                    try {
                        const r = await fetch(`/api/admin/orders/${id}/fabric-purchased`, {
                            method: "PATCH", credentials: "same-origin"
                        });
                        const d = await r.json();
                        if (!r.ok) throw new Error(d.error || "Could not save");
                        btn.textContent = "Fabric Purchased ✓";
                    } catch (e) {
                        btn.disabled = false;
                        btn.textContent = "Mark as Purchased";
                        alert(e.message);
                    }
                });
                td.appendChild(btn);
                cells[fi].after(td);
                row.dataset.fabricPurchaseV2 = "1";
            });
        });
    }
    document.addEventListener("DOMContentLoaded", addFabricPurchaseButtons);
    new MutationObserver(addFabricPurchaseButtons).observe(document.documentElement, {childList:true,subtree:true});
    setTimeout(addFabricPurchaseButtons, 1200);
})();
