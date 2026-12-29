(() => {
  let trendChart = null;
  let uptimeChart = null;

  function renderTrendChart(points) {
    const emptyEl = document.getElementById("an-trend-empty");
    const wrapEl = document.getElementById("an-trend-wrap");

    if (!points.length) {
      emptyEl.style.display = "block";
      wrapEl.style.display = "none";
      return;
    }

    emptyEl.style.display = "none";
    wrapEl.style.display = "block";

    const ctx = document.getElementById("analyticsTrendChart").getContext("2d");
    if (trendChart) trendChart.destroy();

    trendChart = new Chart(ctx, {
      type: "line",
      data: {
        labels: points.map((p) => new Date(p.timestamp).toLocaleString()),
        datasets: [
          {
            label: "Response Time (ms)",
            data: points.map((p) => p.response_time_ms ?? 0),
            borderColor: "#3b82f6",
            backgroundColor: "rgba(59, 130, 246, 0.15)",
            fill: true,
            tension: 0.25,
            pointRadius: 2,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { labels: { color: "#94a3b8" } } },
        scales: {
          x: { ticks: { color: "#64748b", maxTicksLimit: 6 }, grid: { color: "#1e293b" } },
          y: { ticks: { color: "#64748b" }, grid: { color: "#1e293b" }, beginAtZero: true },
        },
      },
    });
  }

  function renderUptimeChart(endpoints) {
    const withChecks = endpoints.filter((ep) => ep.uptime_pct !== null);
    const emptyEl = document.getElementById("an-uptime-empty");
    const wrapEl = document.getElementById("an-uptime-wrap");

    if (!withChecks.length) {
      emptyEl.style.display = "block";
      wrapEl.style.display = "none";
      return;
    }

    emptyEl.style.display = "none";
    wrapEl.style.display = "block";

    const ctx = document.getElementById("analyticsUptimeChart").getContext("2d");
    if (uptimeChart) uptimeChart.destroy();

    uptimeChart = new Chart(ctx, {
      type: "bar",
      data: {
        labels: withChecks.map((ep) => ep.endpoint_name),
        datasets: [
          {
            label: "Uptime %",
            data: withChecks.map((ep) => ep.uptime_pct),
            backgroundColor: "#10b981",
            borderRadius: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { labels: { color: "#94a3b8" } } },
        scales: {
          x: { ticks: { color: "#64748b" }, grid: { color: "#1e293b" } },
          y: { ticks: { color: "#64748b" }, grid: { color: "#1e293b" }, min: 0, max: 100 },
        },
      },
    });
  }

  function renderTable(endpoints) {
    const container = document.getElementById("an-table-container");
    if (!endpoints.length) {
      container.className = "empty-state";
      container.textContent = "No endpoints registered yet.";
      return;
    }
    container.className = "table-wrap";
    container.innerHTML = `
      <table>
        <thead>
          <tr>
            <th>Endpoint</th>
            <th>Status</th>
            <th>Uptime</th>
            <th>Avg Latency</th>
            <th>Checks / Failures</th>
            <th>Incidents</th>
            <th>Avg Recovery</th>
          </tr>
        </thead>
        <tbody>
          ${endpoints
            .map(
              (ep) => `
            <tr>
              <td><a href="/endpoints/${ep.endpoint_id}">${SentinelAPI.escapeHtml(ep.endpoint_name)}</a></td>
              <td>${SentinelAPI.statusBadge(ep.status)}</td>
              <td>${ep.uptime_pct !== null ? `${ep.uptime_pct}%` : "N/A"}</td>
              <td>${ep.avg_response_time_ms !== null ? `${ep.avg_response_time_ms} ms` : "N/A"}</td>
              <td>${ep.total_checks} / ${ep.failed_checks}</td>
              <td>${ep.incident_count}</td>
              <td>${SentinelAPI.formatDuration(ep.avg_recovery_seconds)}</td>
            </tr>`
            )
            .join("")}
        </tbody>
      </table>`;
  }

  async function loadAnalytics() {
    const windowHours = Number(document.getElementById("analytics-window").value);
    try {
      const [uptimeData, rtData] = await Promise.all([
        SentinelAPI.request(`/api/v1/analytics/uptime?window_hours=${windowHours}`),
        SentinelAPI.request(`/api/v1/analytics/response-times?window_hours=${windowHours}&limit=250`),
      ]);

      document.getElementById("an-uptime").textContent =
        uptimeData.overall_uptime_pct !== null ? `${uptimeData.overall_uptime_pct}%` : "N/A";
      document.getElementById("an-total-checks").textContent = uptimeData.total_checks;
      document.getElementById("an-total-failures").textContent = `Failures: ${uptimeData.total_failures}`;
      document.getElementById("an-avg-latency").textContent =
        rtData.avg_response_time_ms !== null ? `${rtData.avg_response_time_ms} ms` : "N/A";

      renderTrendChart(rtData.points);
      renderUptimeChart(uptimeData.endpoints);
      renderTable(uptimeData.endpoints);
    } catch (err) {
      const container = document.getElementById("an-table-container");
      container.className = "error-state";
      container.textContent = `Failed to load analytics: ${err.message}`;
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    document.getElementById("analytics-window")?.addEventListener("change", loadAnalytics);
    document.getElementById("refresh-analytics-btn")?.addEventListener("click", loadAnalytics);
    loadAnalytics();
  });
})();
