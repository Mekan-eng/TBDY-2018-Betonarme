/**
 * Sol paneldeki TBDY 2018 & TS 500 Uygunluk Kontrol Kutusu bileşeni.
 */

export function renderCompliance(report) {
  const badgeEl = document.getElementById("compliance-overall-badge");
  const countersEl = document.getElementById("compliance-summary-bar");
  const listEl = document.getElementById("compliance-list");

  if (!report) return;

  badgeEl.textContent = report.summary_tr;
  badgeEl.className = "status-pill";
  if (report.overall_status === "FAIL") {
    badgeEl.classList.add("status-fail");
  } else if (report.overall_status === "WARN") {
    badgeEl.classList.add("status-warn");
  } else {
    badgeEl.classList.add("status-pass");
  }

  countersEl.innerHTML = `
    <span class="counter-chip" style="color: var(--pass-fg)">✓ Uygun: ${report.pass_count}</span>
    <span class="counter-chip" style="color: var(--warn-fg)">! Uyarı: ${report.warn_count}</span>
    <span class="counter-chip" style="color: var(--fail-fg)">✕ İhlal: ${report.fail_count}</span>
  `;

  listEl.innerHTML = "";
  for (const item of report.items) {
    const card = document.createElement("div");
    card.className = `compliance-card ${item.status}`;

    const head = document.createElement("div");
    head.className = "compliance-card-head";

    const title = document.createElement("span");
    title.className = "compliance-title";
    title.textContent = item.title;

    const ref = document.createElement("span");
    ref.className = "compliance-ref";
    ref.textContent = item.regulation_ref;

    head.appendChild(title);
    head.appendChild(ref);

    const metrics = document.createElement("div");
    metrics.className = "compliance-metrics";
    metrics.textContent = `Hesap: ${item.actual}  |  Sınır: ${item.limit}`;

    const msg = document.createElement("div");
    msg.className = "compliance-msg";
    msg.textContent = item.message;

    card.appendChild(head);
    card.appendChild(metrics);
    card.appendChild(msg);
    listEl.appendChild(card);
  }
}
