(() => {
  function renderTable(container, items, emptyMessage, isResolved) {
    if (!items.length) {
      container.className = "empty-state";
      container.textContent = emptyMessage;
      return;
    }

    container.className = "table-wrap";
    container.innerHTML = `
      <table>
        <thead>
          <tr>
            <th>Endpoint</th>
            <th>Summary</th>
            <th>Failures</th>
            <th>Started At</th>
            ${isResolved ? "<th>Resolved At</th><th>Duration</th>" : ""}
          </tr>
        </thead>
        <tbody>
          ${items
            .map(
              (inc) => `
            <tr>
              <td><a href="/endpoints/${inc.endpoint_id}"><strong>${SentinelAPI.escapeHtml(
                inc.endpoint_name || `#${inc.endpoint_id}`
              )}</strong></a></td>
              <td>${SentinelAPI.escapeHtml(inc.summary)}</td>
              <td>${inc.failure_count}</td>
              <td>${SentinelAPI.formatTime(inc.started_at)}</td>
              ${
                isResolved
                  ? `<td>${SentinelAPI.formatTime(inc.resolved_at)}</td><td>${SentinelAPI.formatDuration(
                      inc.duration_seconds
                    )}</td>`
                  : ""
              }
            </tr>`
            )
            .join("")}
        </tbody>
      </table>`;
  }

  async function loadIncidents() {
    try {
      const [activeData, resolvedData] = await Promise.all([
        SentinelAPI.request("/api/v1/incidents?status=active&limit=100"),
        SentinelAPI.request("/api/v1/incidents?status=resolved&limit=100"),
      ]);

      document.getElementById("active-incidents-count").textContent = activeData.total;
      document.getElementById("resolved-incidents-count").textContent = resolvedData.total;

      renderTable(
        document.getElementById("active-incidents-container"),
        activeData.items,
        "No active incidents. All services are currently healthy.",
        false
      );
      renderTable(
        document.getElementById("resolved-incidents-container"),
        resolvedData.items,
        "No resolved incidents yet.",
        true
      );
    } catch (err) {
      const activeEl = document.getElementById("active-incidents-container");
      activeEl.className = "error-state";
      activeEl.textContent = `Failed to load incidents: ${err.message}`;
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    document.getElementById("reload-incidents-btn")?.addEventListener("click", loadIncidents);
    loadIncidents();
  });
})();
