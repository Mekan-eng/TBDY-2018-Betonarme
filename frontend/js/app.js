/**
 * Ana ön yüz denetleyicisi: 5 sekme, debounced canlı önizleme, PDF/DXF/DWG dışa aktarım.
 */

import { ELEMENT_SCHEMAS, getDefaultValues, renderElementForm } from "./forms.js?v=7";
import { renderCompliance } from "./compliance.js?v=7";
import { SvgViewer } from "./viewer.js?v=7";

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
const btnPdf = document.getElementById("btn-export-pdf");
const btnDxf = document.getElementById("btn-export-dxf");
const btnDwg = document.getElementById("btn-export-dwg");
const btnTheme = document.getElementById("btn-theme-toggle");
const toastEl = document.getElementById("toast");

const viewer = new SvgViewer(
  document.getElementById("svg-viewport"),
  document.getElementById("svg-stage"),
  document.getElementById("zoom-readout"),
);

let previewTimer = null;
let toastTimer = null;
let previewAbortController = null;
let previewSeq = 0;
const invalidFields = new Map();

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
      const err = await res.json().catch(() => ({}));
      throw new Error(formatApiError(err, res.status));
    }
    const data = await res.json();
    if (reqId !== previewSeq) return;
    viewer.setSvg(data.svg);
    renderCompliance(data.compliance);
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
  const btnMap = { pdf: btnPdf, dxf: btnDxf, dwg: btnDwg };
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

btnPdf.addEventListener("click", () => exportFile("pdf"));
btnDxf.addEventListener("click", () => exportFile("dxf"));
btnDwg.addEventListener("click", () => exportFile("dwg"));

// Mobil görünüm geçişi (Canlı Çizim <-> Girdiler & TBDY)
const workspaceEl = document.getElementById("workspace");
const btnMobileDrawing = document.getElementById("btn-mobile-drawing");
const btnMobileInputs = document.getElementById("btn-mobile-inputs");

function setMobileView(view) {
  if (!workspaceEl) return;
  const showDrawing = view === "drawing";
  workspaceEl.classList.toggle("mobile-show-drawing", showDrawing);
  workspaceEl.classList.toggle("mobile-show-inputs", !showDrawing);
  if (btnMobileDrawing) btnMobileDrawing.classList.toggle("active", showDrawing);
  if (btnMobileInputs) btnMobileInputs.classList.toggle("active", !showDrawing);
}

if (btnMobileDrawing) btnMobileDrawing.addEventListener("click", () => setMobileView("drawing"));
if (btnMobileInputs) btnMobileInputs.addEventListener("click", () => setMobileView("inputs"));

// Başlangıç yüklemesi
fetchCapabilities();
switchElement("beam");

