/**
 * Ana ön yüz denetleyicisi: 5 sekme, debounced canlı önizleme, PDF/DXF/DWG dışa aktarım.
 */

import { ELEMENT_SCHEMAS, getDefaultValues, renderElementForm } from "./forms.js?v=8";
import { renderCalculationSteps, renderCompliance } from "./compliance.js?v=8";
import { SvgViewer } from "./viewer.js?v=8";

const state = {
  activeElement: "beam",
  theme: "dark",
  dwgAvailable: false,
  valuesByElement: {
    beam: getDefaultValues("beam"),
    column: getDefaultValues("column"),
    slab: getDefaultValues("slab"),
    shear_wall: getDefaultValues("shear_wall"),
    stair: getDefaultValues("stair"),
  },
};

const formEl = document.getElementById("element-form");
const formTitleEl = document.getElementById("form-title");
const loadingEl = document.getElementById("viewport-loading");
const statusSummaryEl = document.getElementById("status-summary");
const statusOdaEl = document.getElementById("status-oda");
const btnReportPdf = document.getElementById("btn-export-report-pdf");
const btnPdf = document.getElementById("btn-export-pdf");
const btnDxf = document.getElementById("btn-export-dxf");
const btnDwg = document.getElementById("btn-export-dwg");
const btnTheme = document.getElementById("btn-theme-toggle");
const toastEl = document.getElementById("toast");
const cadToolbarEl = document.getElementById("cad-toolbar");
const svgViewportEl = document.getElementById("svg-viewport");
const calcStepsViewEl = document.getElementById("calc-steps-view");
const btnViewDrawing = document.getElementById("btn-view-drawing");
const btnViewCalc = document.getElementById("btn-view-calc");
const accessBannerEl = document.getElementById("access-banner");
const accessBannerTextEl = document.getElementById("access-banner-text");
const btnOpenAdminPanel = document.getElementById("btn-open-admin-panel");
const btnCreateInvite = document.getElementById("btn-create-invite");
const accessAdminLogoutEl = document.getElementById("access-admin-logout");

const adminModalEl = document.getElementById("admin-panel-modal");
const btnCloseAdminPanel = document.getElementById("btn-close-admin-panel");
const adminInviteHoursEl = document.getElementById("admin-invite-hours");
const btnPanelCreateInvite = document.getElementById("btn-panel-create-invite");
const adminInviteOutputWrapEl = document.getElementById("admin-invite-output-wrap");
const adminInviteOutputEl = document.getElementById("admin-invite-output");
const btnCopyInviteOutput = document.getElementById("btn-copy-invite-output");
const adminInviteMetaEl = document.getElementById("admin-invite-meta");
const adminAddUserFormEl = document.getElementById("admin-add-user-form");
const adminNewLabelEl = document.getElementById("admin-new-label");
const adminNewKeyEl = document.getElementById("admin-new-key");
const adminUnlimitedListEl = document.getElementById("admin-unlimited-list");
const adminEnvOutputEl = document.getElementById("admin-env-output");
const btnCopyEnvValue = document.getElementById("btn-copy-env-value");

const viewer = new SvgViewer(
  document.getElementById("svg-viewport"),
  document.getElementById("svg-stage"),
  document.getElementById("zoom-readout"),
);

let previewTimer = null;
let toastTimer = null;
let previewAbortController = null;
let previewSeq = 0;
let accessCountdownTimer = null;
const invalidFields = new Map();

function formatRemainingTr(totalSeconds) {
  const sec = Math.max(0, Math.floor(totalSeconds));
  const days = Math.floor(sec / 86400);
  const hours = Math.floor((sec % 86400) / 3600);
  const minutes = Math.floor((sec % 3600) / 60);
  const seconds = sec % 60;
  if (days > 0) {
    return `${days} gün ${hours} saat ${minutes} dk`;
  }
  if (hours > 0) {
    return `${hours} saat ${minutes} dk`;
  }
  if (minutes > 0) {
    return `${minutes} dk ${seconds} sn`;
  }
  return `${seconds} sn`;
}

async function fetchAccessStatus() {
  if (!accessBannerEl || !accessBannerTextEl) return;
  try {
    const res = await fetch("/api/system/access-status");
    if (!res.ok) return;
    const data = await res.json();
    if (!data.enabled && !data.is_admin && !data.is_unlimited) {
      accessBannerEl.classList.add("hidden");
      document.body.classList.remove("has-access-banner");
      return;
    }

    accessBannerEl.classList.remove("hidden");
    document.body.classList.add("has-access-banner");

    if (data.is_admin) {
      accessBannerEl.classList.add("access-admin");
      accessBannerEl.classList.remove("access-warning");
      if (btnOpenAdminPanel) btnOpenAdminPanel.classList.remove("hidden");
      if (btnCreateInvite) btnCreateInvite.classList.remove("hidden");
      if (accessAdminLogoutEl) accessAdminLogoutEl.classList.remove("hidden");
      if (data.enabled && data.expires_at_display) {
        const stateText = data.remaining_seconds === 0
          ? "Ana link kilitli (sadece davet/süresiz kodlar açık)"
          : `Genel erişim bitiş: ${data.expires_at_display}`;
        accessBannerTextEl.textContent = `Yönetici Modu Aktif — ${stateText}`;
      } else {
        accessBannerTextEl.textContent = "Yönetici Modu Aktif";
      }
      return;
    }

    if (btnOpenAdminPanel) btnOpenAdminPanel.classList.add("hidden");
    if (btnCreateInvite) btnCreateInvite.classList.add("hidden");

    if (data.is_unlimited) {
      accessBannerEl.classList.add("access-admin");
      accessBannerEl.classList.remove("access-warning");
      if (accessAdminLogoutEl) accessAdminLogoutEl.classList.add("hidden");
      accessBannerTextEl.textContent = "Süresiz Erişim Aktif";
      return;
    }

    if (accessAdminLogoutEl) accessAdminLogoutEl.classList.add("hidden");
    let remaining = Number(data.remaining_seconds ?? 0);
    const updateBanner = () => {
      if (remaining <= 0) {
        clearInterval(accessCountdownTimer);
        window.location.reload();
        return;
      }
      accessBannerEl.classList.toggle("access-warning", remaining <= 7200);
      const endPart = data.expires_at_display ? ` (Bitiş: ${data.expires_at_display})` : "";
      accessBannerTextEl.textContent = `Paylaşım süresi kalan: ${formatRemainingTr(remaining)}${endPart}`;
      remaining -= 1;
    };
    updateBanner();
    clearInterval(accessCountdownTimer);
    accessCountdownTimer = setInterval(updateBanner, 1000);
  } catch {
    // Bağlantı yoksa şeridi sessizce gizle
  }
}

function formatApiError(errBody, fallbackStatus) {
  if (!errBody || !errBody.detail) {
    return `Sunucu hatası (HTTP ${fallbackStatus})`;
  }
  if (typeof errBody.detail === "string") {
    return errBody.detail;
  }
  if (Array.isArray(errBody.detail)) {
    return errBody.detail
      .map((d) => {
        const field = Array.isArray(d.loc) ? d.loc.join(".") : "";
        return field ? `${field}: ${d.msg}` : d.msg;
      })
      .join(" | ");
  }
  return JSON.stringify(errBody.detail);
}

function showToast(msg, durationMs = 2800) {
  toastEl.textContent = msg;
  toastEl.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toastEl.classList.add("hidden"), durationMs);
}

function getActivePayload() {
  return {
    ...state.valuesByElement[state.activeElement],
    theme: state.theme,
  };
}

async function fetchCapabilities() {
  try {
    const res = await fetch("/api/system/capabilities");
    if (!res.ok) return;
    const data = await res.json();
    state.dwgAvailable = Boolean(data.dwg_available);
    btnDwg.disabled = !state.dwgAvailable;
    btnDwg.title = data.message;
    statusOdaEl.textContent = state.dwgAvailable
      ? "ODA File Converter: Etkin (DWG hazır)"
      : "ODA File Converter: Kurulu değil (PDF/DXF etkin)";
  } catch {
    statusOdaEl.textContent = "Sunucu bağlantısı bekleniyor…";
  }
}

async function requestPreview() {
  if (invalidFields.size > 0) {
    const firstMsg = invalidFields.values().next().value;
    statusSummaryEl.textContent = `Geçersiz girdi: ${firstMsg}`;
    return;
  }

  if (previewAbortController) {
    previewAbortController.abort();
  }
  previewAbortController = new AbortController();
  const reqId = ++previewSeq;

  loadingEl.classList.remove("hidden");
  try {
    const res = await fetch(`/api/preview/${state.activeElement}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(getActivePayload()),
      signal: previewAbortController.signal,
    });
    if (!res.ok) {
      if (res.status === 403) {
        window.location.reload();
        return;
      }
      const err = await res.json().catch(() => ({}));
      throw new Error(formatApiError(err, res.status));
    }
    const data = await res.json();
    if (reqId !== previewSeq) return;
    viewer.setSvg(data.svg);
    renderCompliance(data.compliance);
    renderCalculationSteps(
      calcStepsViewEl,
      data.compliance,
      data.section_summary,
      ELEMENT_SCHEMAS[state.activeElement].title,
    );
    statusSummaryEl.textContent = `${ELEMENT_SCHEMAS[state.activeElement].title} | ${data.section_summary} | ${data.compliance.summary_tr}`;
  } catch (err) {
    if (err.name === "AbortError") return;
    if (reqId !== previewSeq) return;
    statusSummaryEl.textContent = `Önizleme hatası: ${err.message}`;
  } finally {
    if (reqId === previewSeq) {
      loadingEl.classList.add("hidden");
    }
  }
}

function schedulePreview() {
  clearTimeout(previewTimer);
  previewTimer = setTimeout(requestPreview, 320);
}

async function exportFile(format) {
  if (invalidFields.size > 0) {
    showToast(`Dışa aktarmadan önce düzeltin: ${invalidFields.values().next().value}`, 3500);
    return;
  }
  const btnMap = { "report-pdf": btnReportPdf, pdf: btnPdf, dxf: btnDxf, dwg: btnDwg };
  const btn = btnMap[format];
  const prevText = btn.textContent;
  btn.disabled = true;
  btn.textContent = "Hazırlanıyor…";

  try {
    const res = await fetch(`/api/export/${state.activeElement}/${format}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(getActivePayload()),
    });
    if (!res.ok) {
      if (res.status === 403) {
        window.location.reload();
        return;
      }
      const err = await res.json().catch(() => ({}));
      throw new Error(formatApiError(err, res.status));
    }
    const blob = await res.blob();
    const disp = res.headers.get("Content-Disposition") || "";
    const match = disp.match(/filename="([^"]+)"/);
    const filename = match ? match[1] : `${state.activeElement}.${format}`;

    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    showToast(`${filename} indirildi.`);
  } catch (err) {
    showToast(err.message, 4000);
  } finally {
    btn.textContent = prevText;
    btn.disabled = format === "dwg" ? !state.dwgAvailable : false;
  }
}

function switchElement(elementType) {
  state.activeElement = elementType;
  invalidFields.clear();
  formTitleEl.textContent = ELEMENT_SCHEMAS[elementType].title;

  document.querySelectorAll(".tab-btn").forEach((btn) => {
    const isActive = btn.dataset.element === elementType;
    btn.classList.toggle("active", isActive);
    btn.setAttribute("aria-selected", String(isActive));
  });

  renderElementForm(
    formEl,
    elementType,
    state.valuesByElement[elementType],
    (fieldName, value, meta = { valid: true }) => {
      if (!meta.valid) {
        invalidFields.set(fieldName, meta.reason);
        statusSummaryEl.textContent = `Geçersiz girdi: ${meta.reason}`;
        return;
      }
      invalidFields.delete(fieldName);
      state.valuesByElement[elementType][fieldName] = value;
      if (meta.immediate) {
        clearTimeout(previewTimer);
        requestPreview();
      } else {
        schedulePreview();
      }
    },
  );

  viewer.reset();
  requestPreview();
}

// Olay bağlantıları
document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => switchElement(btn.dataset.element));
});

document.getElementById("btn-reset-defaults").addEventListener("click", () => {
  state.valuesByElement[state.activeElement] = getDefaultValues(state.activeElement);
  switchElement(state.activeElement);
  showToast("Varsayılan değerler yüklendi.");
});

document.querySelectorAll(".layer-chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    const nextActive = !chip.classList.contains("active");
    chip.classList.toggle("active", nextActive);
    viewer.setLayerVisible(chip.dataset.layer, nextActive);
  });
});

document.getElementById("btn-zoom-in").addEventListener("click", () => viewer.zoomBy(1.2));
document.getElementById("btn-zoom-out").addEventListener("click", () => viewer.zoomBy(1 / 1.2));
document.getElementById("btn-zoom-fit").addEventListener("click", () => viewer.reset());

btnTheme.addEventListener("click", () => {
  state.theme = state.theme === "dark" ? "light" : "dark";
  btnTheme.textContent = state.theme === "dark" ? "CAD Koyu" : "PDF Açık";
  requestPreview();
});

if (btnReportPdf) btnReportPdf.addEventListener("click", () => exportFile("report-pdf"));
btnPdf.addEventListener("click", () => exportFile("pdf"));
btnDxf.addEventListener("click", () => exportFile("dxf"));
btnDwg.addEventListener("click", () => exportFile("dwg"));

// Sağ panel görünüm geçişi (Canlı Çizim <-> Adım Adım Hesap)
function setRightMode(mode) {
  const showCalc = mode === "calc";
  if (cadToolbarEl) cadToolbarEl.classList.toggle("hidden", showCalc);
  if (svgViewportEl) svgViewportEl.classList.toggle("hidden", showCalc);
  if (calcStepsViewEl) calcStepsViewEl.classList.toggle("hidden", !showCalc);
  if (btnViewDrawing) {
    btnViewDrawing.classList.toggle("active", !showCalc);
    btnViewDrawing.setAttribute("aria-selected", String(!showCalc));
  }
  if (btnViewCalc) {
    btnViewCalc.classList.toggle("active", showCalc);
    btnViewCalc.setAttribute("aria-selected", String(showCalc));
  }
}

if (btnViewDrawing) btnViewDrawing.addEventListener("click", () => setRightMode("drawing"));
if (btnViewCalc) btnViewCalc.addEventListener("click", () => setRightMode("calc"));

// Mobil görünüm geçişi (Çizim <-> Hesap Adımları <-> Girdiler)
const workspaceEl = document.getElementById("workspace");
const btnMobileDrawing = document.getElementById("btn-mobile-drawing");
const btnMobileCalc = document.getElementById("btn-mobile-calc");
const btnMobileInputs = document.getElementById("btn-mobile-inputs");

function setMobileView(view) {
  if (!workspaceEl) return;
  const showInputs = view === "inputs";
  workspaceEl.classList.toggle("mobile-show-drawing", !showInputs);
  workspaceEl.classList.toggle("mobile-show-inputs", showInputs);
  if (!showInputs) {
    setRightMode(view === "calc" ? "calc" : "drawing");
  }
  if (btnMobileDrawing) btnMobileDrawing.classList.toggle("active", view === "drawing");
  if (btnMobileCalc) btnMobileCalc.classList.toggle("active", view === "calc");
  if (btnMobileInputs) btnMobileInputs.classList.toggle("active", view === "inputs");
}

if (btnMobileDrawing) btnMobileDrawing.addEventListener("click", () => setMobileView("drawing"));
if (btnMobileCalc) btnMobileCalc.addEventListener("click", () => setMobileView("calc"));
if (btnMobileInputs) btnMobileInputs.addEventListener("click", () => setMobileView("inputs"));

async function copyTextToClipboard(text, successMsg) {
  if (!text) return false;
  if (navigator.clipboard && navigator.clipboard.writeText) {
    try {
      await navigator.clipboard.writeText(text);
      if (successMsg) showToast(successMsg, 3600);
      return true;
    } catch {
      // Yedek yöntem
    }
  }
  window.prompt("Kopyalamak için Ctrl+C yapın:", text);
  return false;
}

async function generateInviteLink(hours) {
  const res = await fetch("/api/system/create-invite", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ hours }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(formatApiError(err, res.status));
  }
  return res.json();
}

function renderUnlimitedList(entries, envValue) {
  if (adminEnvOutputEl) {
    adminEnvOutputEl.value = envValue || "";
  }
  if (!adminUnlimitedListEl) return;
  adminUnlimitedListEl.innerHTML = "";
  if (!entries || entries.length === 0) {
    const empty = document.createElement("div");
    empty.className = "admin-member-empty";
    empty.textContent = "Henüz süresiz erişim tanımlı kişi yok. Yukarıdan yeni kişi ekleyebilirsiniz.";
    adminUnlimitedListEl.appendChild(empty);
    return;
  }
  entries.forEach((entry) => {
    const row = document.createElement("div");
    row.className = "admin-member-row";

    const info = document.createElement("div");
    info.className = "admin-member-info";

    const nameEl = document.createElement("span");
    nameEl.className = "admin-member-name";
    nameEl.textContent = entry.label;

    const codeEl = document.createElement("span");
    codeEl.className = "admin-member-code";
    codeEl.textContent = `Kod: ${entry.key}`;

    info.appendChild(nameEl);
    info.appendChild(codeEl);

    const actions = document.createElement("div");
    actions.className = "admin-member-actions";

    const copyBtn = document.createElement("button");
    copyBtn.type = "button";
    copyBtn.className = "btn-ghost";
    copyBtn.textContent = "Linki Kopyala";
    copyBtn.addEventListener("click", () => {
      copyTextToClipboard(entry.url, `${entry.label} için süresiz link kopyalandı!`);
    });

    const delBtn = document.createElement("button");
    delBtn.type = "button";
    delBtn.className = "btn-danger-ghost";
    delBtn.textContent = "Çıkar";
    delBtn.addEventListener("click", async () => {
      delBtn.disabled = true;
      try {
        const res = await fetch(`/api/system/admin/unlimited/${encodeURIComponent(entry.key)}`, {
          method: "DELETE",
        });
        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          throw new Error(formatApiError(err, res.status));
        }
        const data = await res.json();
        renderUnlimitedList(data.entries, data.env_value);
        showToast(`${entry.label} süresiz listeden çıkarıldı.`);
      } catch (err) {
        showToast(err.message, 4000);
        delBtn.disabled = false;
      }
    });

    actions.appendChild(copyBtn);
    actions.appendChild(delBtn);

    row.appendChild(info);
    row.appendChild(actions);
    adminUnlimitedListEl.appendChild(row);
  });
}

async function loadUnlimitedList() {
  try {
    const res = await fetch("/api/system/admin/unlimited");
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(formatApiError(err, res.status));
    }
    const data = await res.json();
    renderUnlimitedList(data.entries, data.env_value);
  } catch (err) {
    showToast(err.message, 4000);
  }
}

if (btnOpenAdminPanel && adminModalEl) {
  btnOpenAdminPanel.addEventListener("click", () => {
    adminModalEl.classList.remove("hidden");
    loadUnlimitedList();
  });
}

if (btnCloseAdminPanel && adminModalEl) {
  btnCloseAdminPanel.addEventListener("click", () => adminModalEl.classList.add("hidden"));
  adminModalEl.addEventListener("click", (e) => {
    if (e.target === adminModalEl) adminModalEl.classList.add("hidden");
  });
}

if (btnPanelCreateInvite) {
  btnPanelCreateInvite.addEventListener("click", async () => {
    const hours = Number(adminInviteHoursEl ? adminInviteHoursEl.value : 48) || 48;
    const prev = btnPanelCreateInvite.textContent;
    btnPanelCreateInvite.disabled = true;
    btnPanelCreateInvite.textContent = "Üretiliyor…";
    try {
      const data = await generateInviteLink(hours);
      if (adminInviteOutputEl) adminInviteOutputEl.value = data.url;
      if (adminInviteOutputWrapEl) adminInviteOutputWrapEl.classList.remove("hidden");
      if (adminInviteMetaEl) {
        adminInviteMetaEl.textContent = `Geçerlilik bitişi: ${data.expires_at_display} (TSİ)`;
      }
      await copyTextToClipboard(data.url, `Davet linki kopyalandı! (Bitiş: ${data.expires_at_display})`);
    } catch (err) {
      showToast(err.message, 4000);
    } finally {
      btnPanelCreateInvite.textContent = prev;
      btnPanelCreateInvite.disabled = false;
    }
  });
}

if (btnCopyInviteOutput && adminInviteOutputEl) {
  btnCopyInviteOutput.addEventListener("click", () => {
    copyTextToClipboard(adminInviteOutputEl.value, "Davet linki kopyalandı!");
  });
}

if (btnCopyEnvValue && adminEnvOutputEl) {
  btnCopyEnvValue.addEventListener("click", () => {
    if (!adminEnvOutputEl.value) {
      showToast("Liste boş — Render'daki UNLIMITED_ACCESS_KEYS alanını boş bırakabilirsiniz.");
      return;
    }
    copyTextToClipboard(adminEnvOutputEl.value, "UNLIMITED_ACCESS_KEYS satırı kopyalandı!");
  });
}

if (adminAddUserFormEl) {
  adminAddUserFormEl.addEventListener("submit", async (e) => {
    e.preventDefault();
    const label = adminNewLabelEl ? adminNewLabelEl.value.trim() : "";
    const key = adminNewKeyEl ? adminNewKeyEl.value.trim() : "";
    if (!label && !key) return;
    try {
      const res = await fetch("/api/system/admin/unlimited", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ label, key }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(formatApiError(err, res.status));
      }
      const data = await res.json();
      renderUnlimitedList(data.entries, data.env_value);
      if (adminNewLabelEl) adminNewLabelEl.value = "";
      if (adminNewKeyEl) adminNewKeyEl.value = "";
      await copyTextToClipboard(data.added.url, `${data.added.label} eklendi ve kişisel linki kopyalandı!`);
    } catch (err) {
      showToast(err.message, 4000);
    }
  });
}

if (btnCreateInvite) {
  btnCreateInvite.addEventListener("click", async () => {
    const prev = btnCreateInvite.textContent;
    btnCreateInvite.disabled = true;
    btnCreateInvite.textContent = "Üretiliyor…";
    try {
      const data = await generateInviteLink(48);
      await copyTextToClipboard(data.url, `2 günlük davet linki kopyalandı! (Bitiş: ${data.expires_at_display})`);
    } catch (err) {
      showToast(err.message, 4000);
    } finally {
      btnCreateInvite.textContent = prev;
      btnCreateInvite.disabled = false;
    }
  });
}

// Başlangıç yüklemesi
fetchAccessStatus();
fetchCapabilities();
switchElement("beam");

