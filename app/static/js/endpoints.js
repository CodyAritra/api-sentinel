(() => {
  let cachedEndpoints = [];

  function openModal(endpoint = null) {
    const backdrop = document.getElementById("endpoint-modal-backdrop");
    const title = document.getElementById("endpoint-modal-title");
    const errorEl = document.getElementById("endpoint-form-error");
    errorEl.style.display = "none";

    if (endpoint) {
      title.textContent = "Edit Endpoint";
      document.getElementById("endpoint-id-input").value = endpoint.id;
      document.getElementById("endpoint-name").value = endpoint.name;
      document.getElementById("endpoint-url").value = endpoint.url;
      document.getElementById("endpoint-description").value = endpoint.description || "";
      document.getElementById("endpoint-interval").value = endpoint.check_interval;
      document.getElementById("endpoint-timeout").value = endpoint.timeout_seconds;
      document.getElementById("endpoint-active").checked = endpoint.is_active;
    } else {
      title.textContent = "Register Endpoint";
      document.getElementById("endpoint-form").reset();
      document.getElementById("endpoint-id-input").value = "";
      document.getElementById("endpoint-interval").value = 60;
      document.getElementById("endpoint-timeout").value = 10;
      document.getElementById("endpoint-active").checked = true;
    }
    backdrop.classList.add("open");
  }

  function closeModal() {
    document.getElementById("endpoint-modal-backdrop").classList.remove("open");
  }

  async function loadEndpoints() {
    const container = document.getElementById("endpoints-table-container");
    const statusFilter = document.getElementById("filter-endpoint-status").value;
    const query = statusFilter ? `?limit=100&status=${encodeURIComponent(statusFilter)}` : "?limit=100";

    container.className = "loading-state";
    container.textContent = "Loading endpoints...";

    try {
      const data = await SentinelAPI.request(`/api/v1/endpoints${query}`);
      cachedEndpoints = data.items;

      if (!data.items.length) {
        container.className = "empty-state";
        container.textContent = "No endpoints found. Click '+ Register Endpoint' to add one.";
        return;
      }

      container.className = "table-wrap";
      container.innerHTML = `
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>URL</th>
              <th>Status</th>
              <th>Monitoring</th>
              <th>Interval</th>
              <th>Last Checked</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            ${data.items
              .map(
                (ep) => `
              <tr>
                <td><a href="/endpoints/${ep.id}"><strong>${SentinelAPI.escapeHtml(ep.name)}</strong></a></td>
                <td class="mono">${SentinelAPI.escapeHtml(ep.url)}</td>
                <td>${SentinelAPI.statusBadge(ep.status)}</td>
                <td>${ep.is_active ? '<span class="badge badge-info">Active</span>' : '<span class="badge badge-paused">Paused</span>'}</td>
                <td>${ep.check_interval}s / ${ep.timeout_seconds}s</td>
                <td>${SentinelAPI.formatTime(ep.last_checked_at)}</td>
                <td style="display:flex; gap:6px; flex-wrap:wrap;">
                  <button class="btn btn-sm btn-success" data-action="check" data-id="${ep.id}">Check</button>
                  <button class="btn btn-sm" data-action="toggle" data-id="${ep.id}">${ep.is_active ? "Pause" : "Enable"}</button>
                  <button class="btn btn-sm" data-action="edit" data-id="${ep.id}">Edit</button>
                  <button class="btn btn-sm btn-danger" data-action="delete" data-id="${ep.id}">Delete</button>
                </td>
              </tr>`
              )
              .join("")}
          </tbody>
        </table>`;
    } catch (err) {
      container.className = "error-state";
      container.textContent = `Failed to load endpoints: ${err.message}`;
    }
  }

  async function handleTableClick(event) {
    const btn = event.target.closest("button[data-action]");
    if (!btn) return;
    const id = Number(btn.dataset.id);
    const action = btn.dataset.action;
    const ep = cachedEndpoints.find((item) => item.id === id);
    if (!ep) return;

    try {
      if (action === "check") {
        btn.disabled = true;
        btn.textContent = "Checking...";
        const res = await SentinelAPI.request(`/api/v1/endpoints/${id}/check`, { method: "POST" });
        SentinelAPI.showToast(
          res.is_success
            ? `Check OK (${res.status_code}) in ${res.response_time_ms} ms`
            : `Check failed: ${res.error_message || res.error_type}`,
          res.is_success ? "success" : "error"
        );
        await loadEndpoints();
      } else if (action === "toggle") {
        await SentinelAPI.request(`/api/v1/endpoints/${id}`, {
          method: "PATCH",
          body: JSON.stringify({ is_active: !ep.is_active }),
        });
        SentinelAPI.showToast(ep.is_active ? "Monitoring paused." : "Monitoring enabled.");
        await loadEndpoints();
      } else if (action === "edit") {
        openModal(ep);
      } else if (action === "delete") {
        if (!window.confirm(`Delete endpoint "${ep.name}" and all its history?`)) return;
        await SentinelAPI.request(`/api/v1/endpoints/${id}`, { method: "DELETE" });
        SentinelAPI.showToast("Endpoint deleted.");
        await loadEndpoints();
      }
    } catch (err) {
      SentinelAPI.showToast(err.message, "error");
      await loadEndpoints();
    }
  }

  async function handleFormSubmit(event) {
    event.preventDefault();
    const errorEl = document.getElementById("endpoint-form-error");
    errorEl.style.display = "none";

    const id = document.getElementById("endpoint-id-input").value;
    const payload = {
      name: document.getElementById("endpoint-name").value.trim(),
      url: document.getElementById("endpoint-url").value.trim(),
      description: document.getElementById("endpoint-description").value.trim() || null,
      check_interval: Number(document.getElementById("endpoint-interval").value),
      timeout_seconds: Number(document.getElementById("endpoint-timeout").value),
      is_active: document.getElementById("endpoint-active").checked,
    };

    try {
      if (id) {
        await SentinelAPI.request(`/api/v1/endpoints/${id}`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        });
        SentinelAPI.showToast("Endpoint updated.");
      } else {
        await SentinelAPI.request("/api/v1/endpoints", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        SentinelAPI.showToast("Endpoint registered.");
      }
      closeModal();
      await loadEndpoints();
    } catch (err) {
      errorEl.textContent = err.message;
      errorEl.style.display = "block";
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    document.getElementById("open-create-modal-btn")?.addEventListener("click", () => openModal());
    document.getElementById("close-endpoint-modal-btn")?.addEventListener("click", closeModal);
    document.getElementById("cancel-endpoint-modal-btn")?.addEventListener("click", closeModal);
    document.getElementById("endpoint-form")?.addEventListener("submit", handleFormSubmit);
    document.getElementById("filter-endpoint-status")?.addEventListener("change", loadEndpoints);
    document.getElementById("reload-endpoints-btn")?.addEventListener("click", loadEndpoints);
    document.getElementById("endpoints-table-container")?.addEventListener("click", handleTableClick);
    loadEndpoints();
  });
})();
