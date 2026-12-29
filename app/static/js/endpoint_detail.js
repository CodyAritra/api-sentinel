(() => {
  let detailChart = null;
  let currentEndpoint = null;

  function getEndpointId() {
    return Number(document.getElementById("detail-root").dataset.endpointId);
  }

  function renderSummary(ep) {
    currentEndpoint = ep;
    const toggleBtn = document.getElementById("detail-toggle-active-btn");
    toggleBtn.textContent = ep.is_active ? "Pause Monitoring" : "Enable Monitoring";

    const card = document.getElementById("detail-summary-card");
    card.innerHTML = `
      <div class="card-header">
        <div>
          <h2 class="card-title">${SentinelAPI.escapeHtml(ep.name)}</h2>
          <div class="mono" style="color:var(--text-secondary); margin-top:4px;">${SentinelAPI.escapeHtml(ep.url)}</div>
        </div>
        <div style="display:flex; gap:8px; align-items:center;">
          ${SentinelAPI.statusBadge(ep.status)}
          ${ep.is_active ? '<span class="badge badge-info">Active</span>' : '<span class="badge badge-paused">Paused</span>'}
        </div>
      </div>
      <p style="color:var(--text-secondary); margin-bottom:12px;">${SentinelAPI.escapeHtml(ep.description || "No description provided.")}</p>
      <div class="grid-kpi">
        <div><div class="kpi-label">Check Interval</div><div>${ep.check_interval}s</div></div>
        <div><div class="kpi-label">Timeout</div><div>${ep.timeout_seconds}s</div></div>
        <div><div class="kpi-label">Consecutive Failures</div><div>${ep.consecutive_failures}</div></div>
        <div><div class="kpi-label">Last Checked</div><div>${SentinelAPI.formatTime(ep.last_checked_at)}</div></div>
      </div>`;
  }

  function renderChart(points) {
    const emptyEl = document.getElementById("detail-chart-empty");
    const wrapEl = document.getElementById("detail-chart-wrap");

    if (!points.length) {
      emptyEl.style.display = "block";
      wrapEl.style.display = "none";
      return;
    }

    emptyEl.style.display = "none";
    wrapEl.style.display = "block";

    const ctx = document.getElementById("detailLatencyChart").getContext("2d");
    if (detailChart) detailChart.destroy();

    detailChart = new Chart(ctx, {
      type: "line",
      data: {
        labels: points.map((p) => new Date(p.timestamp).toLocaleTimeString()),
        datasets: [
          {
            label: "Response Time (ms)",
            data: points.map((p) => p.response_time_ms ?? 0),
            borderColor: "#10b981",
            backgroundColor: "rgba(16, 185, 129, 0.14)",
            fill: true,
            tension: 0.25,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { labels: { color: "#94a3b8" } } },
        scales: {
          x: { ticks: { color: "#64748b", maxTicksLimit: 8 }, grid: { color: "#1e293b" } },
          y: { ticks: { color: "#64748b" }, grid: { color: "#1e293b" }, beginAtZero: true },
        },
      },
    });
  }

  function renderChecks(items) {
    const container = document.getElementById("detail-checks-container");
    if (!items.length) {
      container.className = "empty-state";
      container.textContent = "No check results recorded yet.";
      return;
    }
    container.className = "table-wrap";
    container.innerHTML = `
      <table>
        <thead><tr><th>Result</th><th>Code</th><th>Latency</th><th>Checked At</th></tr></thead>
        <tbody>
          ${items
            .map(
              (c) => `
            <tr>
              <td>${c.is_success ? '<span class="badge badge-success">OK</span>' : `<span class="badge badge-danger">${SentinelAPI.escapeHtml(c.error_type || "Failed")}</span>`}</td>
              <td>${c.status_code ?? "—"}</td>
              <td>${c.response_time_ms !== null ? `${c.response_time_ms} ms` : "—"}</td>
              <td>${SentinelAPI.formatTime(c.checked_at)}</td>
            </tr>`
            )
            .join("")}
        </tbody>
      </table>`;
  }

  function renderIncidents(items) {
    const container = document.getElementById("detail-incidents-container");
    if (!items.length) {
      container.className = "empty-state";
      container.textContent = "No incidents recorded for this endpoint.";
      return;
    }
    container.className = "table-wrap";
    container.innerHTML = `
      <table>
        <thead><tr><th>Status</th><th>Failures</th><th>Started</th><th>Duration</th></tr></thead>
        <tbody>
          ${items
            .map(
              (inc) => `
            <tr>
              <td>${SentinelAPI.statusBadge(inc.status)}</td>
              <td>${inc.failure_count}</td>
              <td>${SentinelAPI.formatTime(inc.started_at)}</td>
              <td>${SentinelAPI.formatDuration(inc.duration_seconds)}</td>
            </tr>`
            )
            .join("")}
        </tbody>
      </table>`;
  }

  async function loadAll() {
    const id = getEndpointId();
    const windowHours = Number(document.getElementById("detail-window").value);

    try {
      const [ep, rt, checks, incidents] = await Promise.all([
        SentinelAPI.request(`/api/v1/endpoints/${id}`),
        SentinelAPI.request(`/api/v1/analytics/response-times?window_hours=${windowHours}&endpoint_id=${id}`),
        SentinelAPI.request(`/api/v1/endpoints/${id}/checks?limit=25`),
        SentinelAPI.request(`/api/v1/incidents?endpoint_id=${id}&limit=20`),
      ]);
      renderSummary(ep);
      renderChart(rt.points);
      renderChecks(checks.items);
      renderIncidents(incidents.items);
    } catch (err) {
      document.getElementById("detail-summary-card").innerHTML =
        `<div class="error-state">${SentinelAPI.escapeHtml(err.message)}</div>`;
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    document.getElementById("detail-window")?.addEventListener("change", loadAll);
    document.getElementById("detail-run-check-btn")?.addEventListener("click", async () => {
      const id = getEndpointId();
      try {
        const res = await SentinelAPI.request(`/api/v1/endpoints/${id}/check`, { method: "POST" });
        SentinelAPI.showToast(
          res.is_success ? `Check OK (${res.status_code})` : `Check failed: ${res.error_message || res.error_type}`,
          res.is_success ? "success" : "error"
        );
        await loadAll();
      } catch (err) {
        SentinelAPI.showToast(err.message, "error");
      }
    });
    document.getElementById("detail-toggle-active-btn")?.addEventListener("click", async () => {
      if (!currentEndpoint) return;
      try {
        await SentinelAPI.request(`/api/v1/endpoints/${currentEndpoint.id}`, {
          method: "PATCH",
          body: JSON.stringify({ is_active: !currentEndpoint.is_active }),
        });
        SentinelAPI.showToast(currentEndpoint.is_active ? "Monitoring paused." : "Monitoring enabled.");
        await loadAll();
      } catch (err) {
        SentinelAPI.showToast(err.message, "error");
      }
    });
    loadAll();
  });
})();
