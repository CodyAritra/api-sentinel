(() => {
  let latencyChart = null;
  let availabilityChart = null;

  function getWindowHours() {
    const sel = document.getElementById("dashboard-window");
    return sel ? Number(sel.value) : 24;
  }

  function renderLatencyChart(points) {
    const emptyEl = document.getElementById("latency-chart-empty");
    const wrapEl = document.getElementById("latency-chart-wrap");
    const subEl = document.getElementById("latency-chart-subtitle");

    if (!points.length) {
      emptyEl.style.display = "block";
      wrapEl.style.display = "none";
      subEl.textContent = "No checks yet";
      return;
    }

    emptyEl.style.display = "none";
    wrapEl.style.display = "block";
    subEl.textContent = `${points.length} data points`;

    const labels = points.map((p) => new Date(p.timestamp).toLocaleTimeString());
    const values = points.map((p) => p.response_time_ms ?? 0);

    const ctx = document.getElementById("latencyChart").getContext("2d");
    if (latencyChart) latencyChart.destroy();

    latencyChart = new Chart(ctx, {
      type: "line",
      data: {
        labels,
        datasets: [
          {
            label: "Response Time (ms)",
            data: values,
            borderColor: "#3b82f6",
            backgroundColor: "rgba(59, 130, 246, 0.16)",
            fill: true,
            tension: 0.25,
            pointRadius: 2.5,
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

  function renderAvailabilityChart(endpoints) {
    const emptyEl = document.getElementById("availability-chart-empty");
    const wrapEl = document.getElementById("availability-chart-wrap");

    if (!endpoints.length) {
      emptyEl.style.display = "block";
      wrapEl.style.display = "none";
      return;
    }

    emptyEl.style.display = "none";
    wrapEl.style.display = "block";

    const counts = { operational: 0, degraded: 0, unavailable: 0, unknown: 0 };
    for (const ep of endpoints) {
      const key = ep.status in counts ? ep.status : "unknown";
      counts[key] += 1;
    }

    const ctx = document.getElementById("availabilityChart").getContext("2d");
    if (availabilityChart) availabilityChart.destroy();

    availabilityChart = new Chart(ctx, {
      type: "doughnut",
      data: {
        labels: ["Operational", "Degraded", "Unavailable", "Unknown"],
        datasets: [
          {
            data: [counts.operational, counts.degraded, counts.unavailable, counts.unknown],
            backgroundColor: ["#10b981", "#f59e0b", "#ef4444", "#64748b"],
            borderColor: "#111827",
            borderWidth: 2,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { position: "bottom", labels: { color: "#94a3b8" } } },
      },
    });
  }

  function renderRecentIncidents(incidents) {
    const container = document.getElementById("recent-incidents-body");
    if (!incidents.length) {
      container.className = "empty-state";
      container.textContent = "No incidents recorded. All monitored services are healthy.";
      return;
    }
    container.className = "table-wrap";
    container.innerHTML = `
      <table>
        <thead>
          <tr><th>Endpoint</th><th>Status</th><th>Failures</th><th>Started</th></tr>
        </thead>
        <tbody>
          ${incidents
            .map(
              (inc) => `
            <tr>
              <td><a href="/endpoints/${inc.endpoint_id}">${SentinelAPI.escapeHtml(
                inc.endpoint_name || `#${inc.endpoint_id}`
              )}</a></td>
              <td>${SentinelAPI.statusBadge(inc.status)}</td>
              <td>${inc.failure_count}</td>
              <td>${SentinelAPI.formatTime(inc.started_at)}</td>
            </tr>`
            )
            .join("")}
        </tbody>
      </table>`;
  }

  function renderRecentActivity(endpoints) {
    const container = document.getElementById("recent-activity-body");
    if (!endpoints.length) {
      container.className = "empty-state";
      container.textContent = "No endpoints registered yet.";
      return;
    }
    container.className = "table-wrap";
    container.innerHTML = `
      <table>
        <thead>
          <tr><th>Endpoint</th><th>Status</th><th>State</th><th>Last Checked</th></tr>
        </thead>
        <tbody>
          ${endpoints
            .slice(0, 6)
            .map(
              (ep) => `
            <tr>
              <td><a href="/endpoints/${ep.id}">${SentinelAPI.escapeHtml(ep.name)}</a></td>
              <td>${SentinelAPI.statusBadge(ep.status)}</td>
              <td>${ep.is_active ? "Active" : "Paused"}</td>
              <td>${SentinelAPI.formatTime(ep.last_checked_at)}</td>
            </tr>`
            )
            .join("")}
        </tbody>
      </table>`;
  }

  async function loadDashboard() {
    const errorEl = document.getElementById("dashboard-error");
    errorEl.style.display = "none";
    const windowHours = getWindowHours();

    try {
      const [overview, responseTimes, endpointsData, incidentsData] = await Promise.all([
        SentinelAPI.request(`/api/v1/analytics/overview?window_hours=${windowHours}`),
        SentinelAPI.request(`/api/v1/analytics/response-times?window_hours=${windowHours}&limit=120`),
        SentinelAPI.request("/api/v1/endpoints?limit=100"),
        SentinelAPI.request("/api/v1/incidents?limit=6"),
      ]);

      document.getElementById("kpi-total-endpoints").textContent = overview.total_endpoints;
      document.getElementById("kpi-active-endpoints").textContent =
        `Active: ${overview.active_endpoints} | Paused: ${overview.paused_endpoints}`;
      document.getElementById("kpi-operational").textContent = overview.operational_endpoints;
      document.getElementById("kpi-unavailable").textContent =
        `Unavailable: ${overview.unavailable_endpoints}`;
      document.getElementById("kpi-uptime").textContent =
        overview.overall_uptime_pct !== null ? `${overview.overall_uptime_pct}%` : "N/A";
      document.getElementById("kpi-checks-count").textContent =
        `Checks (${windowHours}h): ${overview.total_checks_in_window}`;
      document.getElementById("kpi-latency").textContent =
        overview.avg_response_time_ms !== null ? `${overview.avg_response_time_ms} ms` : "N/A";
      document.getElementById("kpi-active-incidents").textContent = overview.active_incidents;
      document.getElementById("kpi-resolved-incidents").textContent =
        `Resolved: ${overview.resolved_incidents}`;

      renderLatencyChart(responseTimes.points);
      renderAvailabilityChart(endpointsData.items);
      renderRecentIncidents(incidentsData.items);
      renderRecentActivity(endpointsData.items);
      SentinelAPI.refreshUnreadBadge();
    } catch (err) {
      errorEl.textContent = `Failed to load dashboard: ${err.message}`;
      errorEl.style.display = "block";
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    document.getElementById("dashboard-window")?.addEventListener("change", loadDashboard);
    document.getElementById("refresh-dashboard-btn")?.addEventListener("click", loadDashboard);
    loadDashboard();
  });
})();
