/**
 * Sol panel TBDY 2018 & TS 500 Uygunluk Kontrol Kutusu (açılır çözüm adımlı)
 * ve Sağ panel "Adım Adım Hesap (Öğrenci Modu)" görünümü.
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

    if (item.formula || (Array.isArray(item.steps) && item.steps.length > 0)) {
      const details = document.createElement("details");
      details.className = "compliance-details";

      const summary = document.createElement("summary");
      summary.textContent = "Formül & Çözüm Adımları";
      details.appendChild(summary);

      const body = document.createElement("div");
      body.className = "compliance-details-body";

      if (item.formula) {
        const fEl = document.createElement("div");
        fEl.className = "inline-formula";
        fEl.textContent = item.formula;
        body.appendChild(fEl);
      }

      if (Array.isArray(item.steps) && item.steps.length > 0) {
        const ol = document.createElement("ol");
        ol.className = "inline-steps";
        for (const s of item.steps) {
          const li = document.createElement("li");
          li.textContent = s;
          ol.appendChild(li);
        }
        body.appendChild(ol);
      }

      if (item.tip) {
        const tipEl = document.createElement("div");
        tipEl.className = "inline-tip";
        tipEl.textContent = `Not: ${item.tip}`;
        body.appendChild(tipEl);
      }

      details.appendChild(body);
      card.appendChild(details);
    }

    listEl.appendChild(card);
  }
}

export function renderCalculationSteps(containerEl, report, sectionSummary, elementTitle) {
  if (!containerEl || !report) return;

  containerEl.innerHTML = "";

  const header = document.createElement("div");
  header.className = "calc-header-card";

  const statusCls =
    report.overall_status === "FAIL"
      ? "status-fail"
      : report.overall_status === "WARN"
      ? "status-warn"
      : "status-pass";

  header.innerHTML = `
    <div>
      <div class="calc-kicker">TBDY 2018 &amp; TS 500 — ÖĞRENCİ ÇÖZÜM REHBERİ</div>
      <h2 class="calc-title"></h2>
      <div class="calc-subtitle"></div>
    </div>
    <div class="calc-header-right">
      <span class="status-pill ${statusCls}">${report.summary_tr}</span>
      <span class="calc-count-note">${report.items.length} hesap adımı</span>
    </div>
  `;
  header.querySelector(".calc-title").textContent = elementTitle || "Adım Adım Hesap";
  header.querySelector(".calc-subtitle").textContent = sectionSummary || "";
  containerEl.appendChild(header);

  const grid = document.createElement("div");
  grid.className = "calc-steps-grid";

  report.items.forEach((item, idx) => {
    const card = document.createElement("article");
    card.className = `step-card ${item.status}`;

    const badgeText = item.status === "FAIL" ? "İHLAL" : item.status === "WARN" ? "UYARI" : "UYGUN";
    const badgeCls =
      item.status === "FAIL" ? "status-fail" : item.status === "WARN" ? "status-warn" : "status-pass";

    const top = document.createElement("div");
    top.className = "step-card-head";
    top.innerHTML = `
      <div class="step-card-title-wrap">
        <span class="step-num">ADIM ${idx + 1}</span>
        <h3 class="step-card-title"></h3>
      </div>
      <div class="step-card-meta">
        <span class="compliance-ref"></span>
        <span class="status-pill ${badgeCls}">${badgeText}</span>
      </div>
    `;
    top.querySelector(".step-card-title").textContent = item.title;
    top.querySelector(".compliance-ref").textContent = item.regulation_ref;
    card.appendChild(top);

    if (item.formula) {
      const fBox = document.createElement("div");
      fBox.className = "step-formula";
      fBox.innerHTML = `<span class="step-label">FORMÜL</span><code class="step-formula-code"></code>`;
      fBox.querySelector(".step-formula-code").textContent = item.formula;
      card.appendChild(fBox);
    }

    if (Array.isArray(item.steps) && item.steps.length > 0) {
      const ol = document.createElement("ol");
      ol.className = "step-list";
      for (const s of item.steps) {
        const li = document.createElement("li");
        li.textContent = s;
        ol.appendChild(li);
      }
      card.appendChild(ol);
    }

    const compare = document.createElement("div");
    compare.className = "step-compare";
    compare.innerHTML = `
      <div><span class="step-label">HESAPLANAN</span><strong class="cmp-actual"></strong></div>
      <div><span class="step-label">YÖNETMELİK SINIRI</span><strong class="cmp-limit"></strong></div>
    `;
    compare.querySelector(".cmp-actual").textContent = item.actual;
    compare.querySelector(".cmp-limit").textContent = item.limit;
    card.appendChild(compare);

    if (item.tip) {
      const tip = document.createElement("div");
      tip.className = "step-tip";
      tip.textContent = `Neden Önemli? ${item.tip}`;
      card.appendChild(tip);
    }

    grid.appendChild(card);
  });

  containerEl.appendChild(grid);
}
