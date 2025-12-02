// support/static/support/admin.js
// Admin-side websocket client (works with admin_chat.py above)

let ws = null;
let selectedSession = null;

function getWSUrl() {
    const proto = (location.protocol === "https:") ? "wss://" : "ws://";
    return proto + location.host + "/ws/support/admin/";
}

function connectWS() {
    ws = new WebSocket(getWSUrl());

    ws.onopen = () => {
        console.log("Admin WS connected");
        // fetch user list
        ws.send(JSON.stringify({ action: "get_users" }));
    };

    ws.onmessage = (e) => {
        const data = JSON.parse(e.data);
        console.log("ADMIN WS:", data);

        if (data.type === "user_list") {
            renderUserRows(data.users || []);
            return;
        }

        if (data.type === "history") {
            // messages for a session
            if (data.session_id) renderHistory(data.session_id, data.messages || []);
            return;
        }

        if (data.type === "ring") {
            showRingPopup(data.session_id, data.username);
            highlightRow(data.session_id);
            return;
        }

        if (data.type === "message") {
            // message from user/admin forwarded to admin UI
            const sid = data.session_id || selectedSession;
            if (sid && sid === selectedSession) {
                appendMessage("user", data.message);
            } else {
                // optionally highlight rows for other session messages
                highlightRow(sid);
            }
            return;
        }

        if (data.type === "admin_system") {
            console.log("SYS:", data.message);
            return;
        }

        if (data.type === "admin_ack") {
            console.log("ack:", data);
            return;
        }
    };

    ws.onclose = () => {
        console.warn("Admin WS closed, reconnecting...");
        setTimeout(connectWS, 1500);
    };
}
connectWS();


// UI helpers — render users
function renderUserRows(users) {
    const rows = document.getElementById("customer-rows");
    if (!rows) return;
    rows.innerHTML = "";
    users.forEach(u => {
        const el = document.createElement("div");
        el.className = "customer-item";
        el.dataset.session = u.session_id;
        el.innerHTML = `<div><strong>${u.username || "Guest"}</strong>
            <div class="meta">${u.last_active ? new Date(u.last_active).toLocaleString() : ""}</div></div>`;
        el.onclick = () => {
            selectUser(u.session_id, u.username || "Guest");
        };
        rows.appendChild(el);
    });
}

function selectUser(sessionID, username) {
    selectedSession = sessionID;
    document.querySelectorAll(".customer-item").forEach(x => x.classList.remove("active"));
    const el = document.querySelector(`.customer-item[data-session="${sessionID}"]`);
    if (el) el.classList.add("active");

    // update header (if present)
    const header = document.getElementById("chatWith");
    if (header) header.innerText = `Chat with: ${username}`;

    // request history
    ws.send(JSON.stringify({ action: "load_messages", session_id: sessionID }));
}

function renderHistory(session_id, messages) {
    const box = document.getElementById("messages");
    if (!box) return;
    box.innerHTML = "";
    messages.forEach(m => {
        appendMessage(m.sender === "admin" ? "admin" : "user", m.message);
    });
}

function appendMessage(role, text) {
    const box = document.getElementById("messages") || document.getElementById("messagesArea");
    if (!box) return;
    const d = document.createElement("div");
    d.className = "msg " + (role === "admin" ? "admin" : "user");
    d.innerText = text;
    box.appendChild(d);
    box.scrollTop = box.scrollHeight;
}

function showRingPopup(session_id, username) {
    const popup = document.getElementById("ring-popup");
    const text = document.getElementById("ring-text");
    if (text) text.innerText = `${username || "Guest"} wants support`;
    if (popup) popup.style.display = "block";

    // play ringtone if present
    const audio = document.getElementById("ringtone");
    if (audio && audio.play) {
        audio.loop = true;
        audio.play().catch(()=>{});
    }

    // wire allow/decline
    document.getElementById("allowBtn").onclick = () => {
        ws.send(JSON.stringify({ action: "allow", session_id }));
        if (audio) { audio.pause(); audio.currentTime = 0; }
        if (popup) popup.style.display = "none";
        selectUser(session_id, username);
    };
    document.getElementById("declineBtn").onclick = () => {
        ws.send(JSON.stringify({ action: "decline", session_id }));
        if (audio) { audio.pause(); audio.currentTime = 0; }
        if (popup) popup.style.display = "none";
    };
}

function highlightRow(session_id) {
    if (!session_id) return;
    const el = document.querySelector(`.customer-item[data-session="${session_id}"]`);
    if (!el) return;
    el.classList.add("blinking");
    setTimeout(() => el.classList.remove("blinking"), 30000);
}

// send admin message button
document.getElementById("sendMessage")?.addEventListener("click", () => {
    const box = document.getElementById("adminMessage");
    const text = box?.value?.trim();
    if (!text || !selectedSession) return alert("Select user first");
    ws.send(JSON.stringify({ action: "message", session_id: selectedSession, message: text }));
    appendMessage("admin", text);
    if (box) box.value = "";
});

// allow Enter key
document.getElementById("adminMessage")?.addEventListener("keydown", (e) => {
    if (e.key === "Enter") document.getElementById("sendMessage")?.click();
});
