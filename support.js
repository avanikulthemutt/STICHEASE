let currentStaff = null;
let tickets = [];

async function supportAPI(url, options = {}) {
    const response = await fetch(url, {
        ...options,
        credentials: "include",
        headers: {
            "Content-Type": "application/json",
            ...(options.headers || {})
        }
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        throw new Error(data.error || data.message || "Request failed.");
    }

    return data;
}

function showMessage(id, message, success = false) {
    const element = document.getElementById(id);
    if (!element) return;
    element.textContent = message;
    element.style.color = success ? "#477653" : "#A84E43";
}

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;",
        '"': "&quot;", "'": "&#39;"
    })[char]);
}

function statusClass(status) {
    return String(status || "Open").toLowerCase().replace(/\s+/g, "-");
}

function showDashboard(staff) {
    currentStaff = staff;
    document.getElementById("loginScreen").hidden = true;
    document.getElementById("dashboard").hidden = false;
    document.getElementById("staffName").textContent =
        staff.name || staff.full_name || "Support Staff";
    loadTickets();
}

function showLogin() {
    document.getElementById("dashboard").hidden = true;
    document.getElementById("loginScreen").hidden = false;
    currentStaff = null;
}

async function login(event) {
    event.preventDefault();
    showMessage("loginMessage", "Signing in...");

    try {
        const result = await supportAPI("/api/support/login", {
            method: "POST",
            body: JSON.stringify({
                email: document.getElementById("email").value.trim(),
                password: document.getElementById("password").value
            })
        });

        showDashboard(result.staff);
    } catch (error) {
        showMessage("loginMessage", error.message);
    }
}

async function loadSession() {
    try {
        const result = await supportAPI("/api/support/me");
        showDashboard(result.staff);
    } catch {
        showLogin();
    }
}

async function loadTickets() {
    try {
        const result = await supportAPI("/api/support/tickets");
        tickets = result.tickets || [];
        renderDashboard();
        renderTickets();
    } catch (error) {
        document.getElementById("recentTickets").textContent = error.message;
        document.getElementById("ticketRows").innerHTML =
            `<tr><td colspan="6">${escapeHTML(error.message)}</td></tr>`;
    }
}

function renderDashboard() {
    const count = status => tickets.filter(
        ticket => (ticket.status || "Open") === status
    ).length;

    document.getElementById("totalCount").textContent = tickets.length;
    document.getElementById("openCount").textContent = count("Open");
    document.getElementById("progressCount").textContent = count("In Progress");
    document.getElementById("resolvedCount").textContent = count("Resolved");

    const recent = tickets.slice(0, 5);

    document.getElementById("recentTickets").innerHTML = recent.length
        ? `<div class="table-wrap"><table>
            <thead><tr><th>Ticket</th><th>Customer</th><th>Subject</th><th>Status</th></tr></thead>
            <tbody>${recent.map(ticket => `
                <tr>
                    <td>#${escapeHTML(ticket.id)}</td>
                    <td>${escapeHTML(ticket.customer_name)}</td>
                    <td>${escapeHTML(ticket.subject)}</td>
                    <td><span class="status ${statusClass(ticket.status)}">${escapeHTML(ticket.status)}</span></td>
                </tr>`).join("")}</tbody></table></div>`
        : '<div class="empty">No support tickets yet.</div>';
}

function renderTickets() {
    const search = document.getElementById("ticketSearch").value.toLowerCase();
    const status = document.getElementById("statusFilter").value;

    const filtered = tickets.filter(ticket => {
        const text = `${ticket.id} ${ticket.customer_name || ""} ${ticket.subject || ""}`.toLowerCase();
        return text.includes(search) && (!status || ticket.status === status);
    });

    document.getElementById("ticketRows").innerHTML = filtered.length
        ? filtered.map(ticket => `
            <tr>
                <td>#${escapeHTML(ticket.id)}</td>
                <td>${escapeHTML(ticket.customer_name)}</td>
                <td>${escapeHTML(ticket.subject)}</td>
                <td>${escapeHTML(ticket.created_at || "")}</td>
                <td><span class="status ${statusClass(ticket.status)}">${escapeHTML(ticket.status)}</span></td>
                <td><button class="action" data-ticket-id="${Number(ticket.id)}">View</button></td>
            </tr>`).join("")
        : '<tr><td colspan="6" class="empty">No matching tickets found.</td></tr>';
}

function openTicket(id) {
    const ticket = tickets.find(item => Number(item.id) === Number(id));
    if (!ticket) return;

    document.getElementById("ticketDetail").hidden = false;
    document.getElementById("ticketInfo").innerHTML = `
        <div class="detail-grid">
            <div class="detail-box"><small>Ticket ID</small>#${escapeHTML(ticket.id)}</div>
            <div class="detail-box"><small>Customer</small>${escapeHTML(ticket.customer_name)}</div>
            <div class="detail-box"><small>Email</small>${escapeHTML(ticket.customer_email)}</div>
            <div class="detail-box"><small>Subject</small>${escapeHTML(ticket.subject)}</div>
        </div>
        <div class="detail-box" style="margin-top:12px">
            <small>Customer message</small>${escapeHTML(ticket.message)}
        </div>
        <div class="detail-box" style="margin-top:12px">
            <small>Previous support reply</small>${escapeHTML(ticket.reply || "No reply yet")}
        </div>`;

    document.getElementById("ticketReply").value = ticket.reply || "";
    document.getElementById("ticketStatus").value = ticket.status || "Open";
    document.getElementById("saveTicket").dataset.ticketId = ticket.id;
    document.getElementById("ticketMessage").textContent = "";
    document.getElementById("ticketDetail").scrollIntoView({ behavior: "smooth" });
}

async function saveTicket() {
    const id = document.getElementById("saveTicket").dataset.ticketId;
    if (!id) return;

    try {
        const result = await supportAPI(`/api/support/tickets/${id}`, {
            method: "PATCH",
            body: JSON.stringify({
                reply: document.getElementById("ticketReply").value.trim(),
                status: document.getElementById("ticketStatus").value
            })
        });

        showMessage("ticketMessage", result.message || "Ticket updated.", true);
        await loadTickets();
        openTicket(id);
    } catch (error) {
        showMessage("ticketMessage", error.message);
    }
}

async function logout() {
    try {
        await supportAPI("/api/support/logout", { method: "POST" });
    } finally {
        showLogin();
    }
}

document.getElementById("loginForm").addEventListener("submit", login);
document.getElementById("logoutBtn").addEventListener("click", logout);
document.getElementById("refreshBtn").addEventListener("click", loadTickets);
document.getElementById("ticketSearch").addEventListener("input", renderTickets);
document.getElementById("statusFilter").addEventListener("change", renderTickets);
document.getElementById("saveTicket").addEventListener("click", saveTicket);
document.getElementById("closeDetail").addEventListener("click", () => {
    document.getElementById("ticketDetail").hidden = true;
});

document.addEventListener("click", event => {
    const ticketButton = event.target.closest("[data-ticket-id]");
    if (ticketButton && ticketButton.id !== "saveTicket") {
        openTicket(ticketButton.dataset.ticketId);
    }

    const navButton = event.target.closest("[data-view]");
    if (navButton) {
        const view = navButton.dataset.view;
        document.getElementById("overviewView").hidden = view !== "overview";
        document.getElementById("ticketsView").hidden = view !== "tickets";
        document.getElementById("pageTitle").textContent =
            view === "overview" ? "Support Overview" : "Support Tickets";

        document.querySelectorAll(".nav button").forEach(button => {
            button.classList.toggle("active", button.dataset.view === view);
        });

        if (window.lucide) lucide.createIcons();
    }
});

loadSession();
