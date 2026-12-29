window.SentinelAPI = (() => {
  async function request(path, options = {}) {
    const config = {
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      ...options,
    };
    const response = await fetch(path, config);
    if (response.status === 204) {
      return null;
    }
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      const msg = data.detail || `Request failed (${response.status})`;
      throw new Error(msg);
    }
    return data;
  }

  function showToast(message, variant = "success") {
    const el = document.getElementById("toast");
    if (!el) return;
    el.textContent = message;
    el.className = `toast show ${variant}`;
    window.clearTimeout(el._timer);
    el._timer = window.setTimeout(() => {
      el.className = "toast";
    }, 3600);
  }

  function formatTime(isoString) {
    if (!isoString) return "Never";
    const dt = new Date(isoString);
    if (Number.isNaN(dt.getTime())) return isoString;
    return dt.toLocaleString();
  }

  function formatDuration(seconds) {
    if (seconds === null || seconds === undefined) return "—";
    if (seconds < 60) return `${Math.round(seconds)}s`;
    if (seconds < 3600) return `${Math.round(seconds / 60)}m`;
    return `${(seconds / 3600).toFixed(1)}h`;
  }

  function statusBadge(status) {
    const safe = String(status || "unknown").toLowerCase();
    return `<span class="badge badge-${safe}">${safe}</span>`;
  }

  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text ?? "";
    return div.innerHTML;
  }

  async function refreshUnreadBadge() {
    const badge = document.getElementById("unread-nav-badge");
    if (!badge) return;
    try {
      const data = await request("/api/v1/notifications?is_read=false&limit=1");
      if (data.total > 0) {
        badge.textContent = data.total;
        badge.classList.remove("hidden");
      } else {
        badge.classList.add("hidden");
      }
    } catch {
      badge.classList.add("hidden");
    }
  }

  document.addEventListener("DOMContentLoaded", refreshUnreadBadge);

  return {
    request,
    showToast,
    formatTime,
    formatDuration,
    statusBadge,
    escapeHtml,
    refreshUnreadBadge,
  };
})();
