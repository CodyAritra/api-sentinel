(() => {
  async function loadNotifications() {
    const container = document.getElementById("notifications-container");
    const filter = document.getElementById("notifications-filter").value;
    const query = filter !== "" ? `?is_read=${filter}&limit=100` : "?limit=100";

    container.className = "loading-state";
    container.textContent = "Loading notifications...";

    try {
      const data = await SentinelAPI.request(`/api/v1/notifications${query}`);
      document.getElementById("notifications-total-badge").textContent = data.total;

      if (!data.items.length) {
        container.className = "empty-state";
        container.textContent = "No notifications match the current filter.";
        return;
      }

      container.className = "table-wrap";
      container.innerHTML = `
        <table>
          <thead>
            <tr><th>Event</th><th>Title</th><th>Message</th><th>Created</th><th>Action</th></tr>
          </thead>
          <tbody>
            ${data.items
              .map(
                (n) => `
              <tr>
                <td><span class="badge ${
                  n.event_type === "incident_resolved" ? "badge-resolved" : "badge-active"
                }">${SentinelAPI.escapeHtml(n.event_type.replace("_", " "))}</span></td>
                <td><strong>${SentinelAPI.escapeHtml(n.title)}</strong></td>
                <td>${SentinelAPI.escapeHtml(n.message)}</td>
                <td>${SentinelAPI.formatTime(n.created_at)}</td>
                <td>
                  <button class="btn btn-sm" data-id="${n.id}" data-read="${n.is_read}">
                    ${n.is_read ? "Mark Unread" : "Mark Read"}
                  </button>
                </td>
              </tr>`
              )
              .join("")}
          </tbody>
        </table>`;
    } catch (err) {
      container.className = "error-state";
      container.textContent = `Failed to load notifications: ${err.message}`;
    }
  }

  async function handleToggleRead(event) {
    const btn = event.target.closest("button[data-id]");
    if (!btn) return;
    const id = Number(btn.dataset.id);
    const currentlyRead = btn.dataset.read === "true";

    try {
      await SentinelAPI.request(`/api/v1/notifications/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ is_read: !currentlyRead }),
      });
      await loadNotifications();
      await SentinelAPI.refreshUnreadBadge();
    } catch (err) {
      SentinelAPI.showToast(err.message, "error");
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    document.getElementById("notifications-filter")?.addEventListener("change", loadNotifications);
    document.getElementById("refresh-notifications-btn")?.addEventListener("click", loadNotifications);
    document.getElementById("notifications-container")?.addEventListener("click", handleToggleRead);
    loadNotifications();
  });
})();
