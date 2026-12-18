/**
 * 5 betonarme yapı elemanı için dinamik form şemaları ve varsayılan mühendislik değerleri.
 */

const CONCRETE_OPTIONS = ["C20", "C25", "C30", "C35", "C40", "C45", "C50"];
const STEEL_OPTIONS = ["B420C", "B500C", "S420"];
const BAR_DIA_OPTIONS = [8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 32];
const STIRRUP_DIA_OPTIONS = [8, 10, 12];

function commonGroups(defaultCode, defaultCover = 30) {
  return [
    {
      title: "Malzeme & Birim",
      fields: [
        { name: "concrete_class", label: "Beton Sınıfı", type: "select", options: CONCRETE_OPTIONS, default: "C30" },
        { name: "steel_class", label: "Donatı Sınıfı", type: "select", options: STEEL_OPTIONS, default: "B420C" },
        { name: "cover_mm", label: "Net Paspayı", unit: "mm", type: "number", min: 5, max: 100, step: 5, default: defaultCover },
        { name: "unit_display", label: "Ölçü Birimi", type: "select", options: ["cm", "mm"], default: "cm" },
      ],
    },
    {
      title: "Pafta & Antet",
      fields: [
        { name: "element_code", label: "Eleman Pozu", type: "text", default: defaultCode },
        { name: "sheet_no", label: "Pafta No", type: "text", default: "S-01" },
        { name: "project_name", label: "Proje Adı", type: "text", full: true, default: "TBDY 2018 Betonarme Uygulama Projesi" },
        { name: "designer", label: "Tasarlayan", type: "text", full: true, default: "İnş. Müh." },
      ],
    },
  ];
}

export const ELEMENT_SCHEMAS = {
  beam: {
    title: "Kiriş Girdileri (TBDY 2018 §7.4)",
    groups: [
      {
        title: "Eleman & Malzeme",
        fields: [
          { name: "element_code", label: "Eleman Adı", type: "text", default: "K101" },
          { name: "concrete_class", label: "Beton Sınıfı", type: "select", options: CONCRETE_OPTIONS, default: "C30" },
          { name: "steel_class", label: "Donatı Sınıfı", type: "select", options: STEEL_OPTIONS, default: "B420C" },
          { name: "cover_mm", label: "Paspayı (c)", unit: "mm", type: "number", min: 5, max: 100, step: 5, default: 30 },
        ],
      },
      {
        title: "Geometri",
        fields: [
          { name: "bw_mm", label: "Kiriş Genişliği (bw)", unit: "mm", type: "number", min: 100, max: 1500, step: 10, default: 300 },
          { name: "h_mm", label: "Kiriş Yüksekliği (h)", unit: "mm", type: "number", min: 150, max: 2500, step: 10, default: 500 },
          { name: "slab_thickness_mm", label: "Döşeme Kalınlığı (hf)", unit: "mm", type: "number", min: 60, max: 400, step: 10, default: 120 },
          { name: "clear_span_mm", label: "Net Açıklık (ln)", unit: "mm", type: "number", min: 1000, max: 20000, step: 100, default: 5000 },
          { name: "left_support_width_mm", label: "Sol Mesnet Genişliği", unit: "mm", type: "number", min: 200, max: 1500, step: 50, default: 400 },
          { name: "right_support_width_mm", label: "Sağ Mesnet Genişliği", unit: "mm", type: "number", min: 200, max: 1500, step: 50, default: 400 },
        ],
      },
      {
        title: "Boyuna & Gövde Donatısı",
        fields: [
          { name: "top_bar_count", label: "Üst Donatı Adedi", unit: "adet", type: "number", min: 2, max: 12, step: 1, default: 3 },
          { name: "top_bar_dia_mm", label: "Üst Donatı Çapı", unit: "mm", type: "select", options: BAR_DIA_OPTIONS, default: 14 },
          { name: "bot_bar_count", label: "Alt Donatı Adedi", unit: "adet", type: "number", min: 2, max: 12, step: 1, default: 4 },
          { name: "bot_bar_dia_mm", label: "Alt Donatı Çapı", unit: "mm", type: "select", options: BAR_DIA_OPTIONS, default: 14 },
          { name: "web_bar_count", label: "Gövde Donatısı (ops.)", unit: "adet", type: "number", min: 0, max: 8, step: 2, default: 0 },
          { name: "web_bar_dia_mm", label: "Gövde Donatı Çapı", unit: "mm", type: "select", options: [8, 10, 12, 14, 16], default: 10 },
        ],
      },
      {
        title: "Enine Donatı (Etriye)",
        fields: [
          { name: "stirrup_dia_mm", label: "Etriye Çapı", unit: "mm", type: "select", options: STIRRUP_DIA_OPTIONS, default: 8 },
          { name: "stirrup_spacing_conf_mm", label: "Sıklaştırma (s_sık)", unit: "mm", type: "number", min: 40, max: 400, step: 10, default: 100 },
          { name: "stirrup_spacing_mid_mm", label: "Orta Bölge (s_orta)", unit: "mm", type: "number", min: 50, max: 500, step: 10, default: 180 },
          { name: "unit_display", label: "Ölçü Birimi", type: "select", options: ["cm", "mm"], default: "cm" },
        ],
      },
      {
        title: "Pafta & Antet",
        fields: [
          { name: "sheet_no", label: "Pafta No", type: "text", default: "S-01" },
          { name: "designer", label: "Tasarlayan", type: "text", default: "İnş. Müh." },
          { name: "project_name", label: "Proje Adı", type: "text", full: true, default: "TBDY 2018 Betonarme Uygulama Projesi" },
        ],
      },
    ],
  },

  column: {
    title: "Kolon Girdileri (TBDY 2018 §7.3)",
    groups: [
      {
        title: "Eleman & Malzeme",
        fields: [
          { name: "element_code", label: "Eleman Adı", type: "text", default: "S101" },
          { name: "concrete_class", label: "Beton Sınıfı", type: "select", options: CONCRETE_OPTIONS, default: "C30" },
          { name: "steel_class", label: "Donatı Sınıfı", type: "select", options: STEEL_OPTIONS, default: "S420" },
          { name: "cover_mm", label: "Paspayı (c)", unit: "mm", type: "number", min: 5, max: 100, step: 5, default: 35 },
        ],
      },
      {
        title: "Geometri & Eksenel Yük",
        fields: [
          { name: "bx_mm", label: "X Genişliği (bx)", unit: "mm", type: "number", min: 150, max: 2500, step: 10, default: 400 },
          { name: "by_mm", label: "Y Yüksekliği (by)", unit: "mm", type: "number", min: 150, max: 2500, step: 10, default: 600 },
          { name: "clear_height_mm", label: "Serbest Kat Yük. (ln)", unit: "mm", type: "number", min: 1500, max: 12000, step: 100, default: 3000 },
          { name: "ndm_kn", label: "Eksenel Yük (Ndm)", unit: "kN", type: "number", min: 0, max: 50000, step: 50, default: 1800 },
        ],
      },
      {
        title: "Boyuna & Enine Donatı",
        fields: [
          { name: "bar_count", label: "Boyuna Donatı Adedi", unit: "adet", type: "number", min: 4, max: 32, step: 2, default: 12 },
          { name: "bar_dia_mm", label: "Boyuna Donatı Çapı", unit: "mm", type: "select", options: BAR_DIA_OPTIONS, default: 16 },
          { name: "stirrup_dia_mm", label: "Etriye/Çiroz Çapı", unit: "mm", type: "select", options: STIRRUP_DIA_OPTIONS, default: 8 },
          { name: "stirrup_spacing_conf_mm", label: "Sarılma Aralığı (sc)", unit: "mm", type: "number", min: 40, max: 300, step: 10, default: 90 },
          { name: "stirrup_spacing_mid_mm", label: "Orta Bölge (so)", unit: "mm", type: "number", min: 50, max: 400, step: 10, default: 180 },
          { name: "unit_display", label: "Ölçü Birimi", type: "select", options: ["cm", "mm"], default: "cm" },
        ],
      },
      {
        title: "Pafta & Antet",
        fields: [
          { name: "sheet_no", label: "Pafta No", type: "text", default: "S-02" },
          { name: "designer", label: "Tasarlayan", type: "text", default: "İnş. Müh." },
          { name: "project_name", label: "Proje Adı", type: "text", full: true, default: "TBDY 2018 Betonarme Uygulama Projesi" },
        ],
      },
    ],
  },

  slab: {
    title: "Döşeme Girdileri (TS 500 & TBDY §7.11)",
    groups: [
      {
        title: "Eleman & Malzeme",
        fields: [
          { name: "element_code", label: "Eleman Adı", type: "text", default: "D101" },
          { name: "concrete_class", label: "Beton Sınıfı", type: "select", options: CONCRETE_OPTIONS, default: "C30" },
          { name: "steel_class", label: "Donatı Sınıfı", type: "select", options: STEEL_OPTIONS, default: "S420" },
          { name: "cover_mm", label: "Paspayı (c)", unit: "mm", type: "number", min: 5, max: 80, step: 5, default: 20 },
        ],
      },
      {
        title: "Geometri & Mesnet",
        fields: [
          { name: "lsn_mm", label: "Kısa Net Açıklık (lsn)", unit: "mm", type: "number", min: 800, max: 15000, step: 100, default: 4200 },
          { name: "lln_mm", label: "Uzun Net Açıklık (lln)", unit: "mm", type: "number", min: 800, max: 18000, step: 100, default: 5400 },
          { name: "support_bw_mm", label: "Mesnet Kiriş Gen. (bw)", unit: "mm", type: "number", min: 150, max: 1200, step: 50, default: 300 },
          { name: "alpha_s", label: "Sürekli Kenar (αs)", unit: "0–1", type: "number", min: 0, max: 1, step: 0.05, default: 0.50 },
          { name: "thickness_mm", label: "Döşeme Kalınlığı (hf)", unit: "mm", type: "number", min: 50, max: 500, step: 10, default: 130 },
          { name: "unit_display", label: "Ölçü Birimi", type: "select", options: ["cm", "mm"], default: "cm" },
        ],
      },
      {
        title: "Kısa & Uzun Yön Donatısı",
        fields: [
          { name: "main_bar_dia_mm", label: "Kısa Yön Çapı", unit: "mm", type: "select", options: [8, 10, 12, 14, 16], default: 10 },
          { name: "main_bar_spacing_mm", label: "Kısa Yön Aralığı (sx)", unit: "mm", type: "number", min: 50, max: 400, step: 10, default: 150 },
          { name: "dist_bar_dia_mm", label: "Uzun Yön Çapı", unit: "mm", type: "select", options: [8, 10, 12, 14, 16], default: 10 },
          { name: "dist_bar_spacing_mm", label: "Uzun Yön Aralığı (sy)", unit: "mm", type: "number", min: 50, max: 450, step: 10, default: 180 },
        ],
      },
      {
        title: "Düşük Döşeme (Kot Farkı)",
        fields: [
          { name: "is_sunken_slab", label: "Düşük Döşeme (Kot Farkı)", type: "checkbox", full: true, default: false },
          { name: "drop_height_mm", label: "Kot Farkı (Δh)", unit: "mm", type: "number", min: 20, max: 800, step: 10, default: 200, showWhen: "is_sunken_slab" },
          { name: "fill_unit_weight_kn_m3", label: "Dolgu Birim Ağırlığı (γ)", unit: "kN/m³", type: "number", min: 4, max: 24, step: 0.5, default: 14, showWhen: "is_sunken_slab" },
          { name: "coating_load_kn_m2", label: "Kaplama Ölü Yükü (g)", unit: "kN/m²", type: "number", min: 0, max: 10, step: 0.1, default: 1.5, showWhen: "is_sunken_slab" },
          { name: "live_load_kn_m2", label: "Hareketli Yük (q)", unit: "kN/m²", type: "number", min: 0, max: 20, step: 0.5, default: 2.0, showWhen: "is_sunken_slab" },
        ],
      },
      {
        title: "Pafta & Antet",
        fields: [
          { name: "sheet_no", label: "Pafta No", type: "text", default: "S-03" },
          { name: "designer", label: "Tasarlayan", type: "text", default: "İnş. Müh." },
          { name: "project_name", label: "Proje Adı", type: "text", full: true, default: "TBDY 2018 Betonarme Uygulama Projesi" },
        ],
      },
    ],
  },

  shear_wall: {
    title: "Perde Girdileri (TBDY 2018 §7.6)",
    groups: [
      {
        title: "Eleman & Malzeme",
        fields: [
          { name: "element_code", label: "Eleman Adı", type: "text", default: "P101" },
          { name: "concrete_class", label: "Beton Sınıfı", type: "select", options: CONCRETE_OPTIONS, default: "C30" },
          { name: "steel_class", label: "Donatı Sınıfı", type: "select", options: STEEL_OPTIONS, default: "S420" },
          { name: "cover_mm", label: "Paspayı (c)", unit: "mm", type: "number", min: 5, max: 80, step: 5, default: 30 },
        ],
      },
      {
        title: "Geometri, Yük & Bölge",
        fields: [
          { name: "bw_mm", label: "Perde Kalınlığı (bw)", unit: "mm", type: "number", min: 150, max: 1200, step: 10, default: 300 },
          { name: "lw_mm", label: "Perde Uzunluğu (lw)", unit: "mm", type: "number", min: 800, max: 15000, step: 100, default: 3000 },
          { name: "story_height_mm", label: "Kat Yüksekliği (hk)", unit: "mm", type: "number", min: 2000, max: 8000, step: 100, default: 3000 },
          { name: "total_height_mm", label: "Toplam Yükseklik (Hw)", unit: "mm", type: "number", min: 2500, max: 150000, step: 500, default: 18000 },
          { name: "ndm_kn", label: "Eksenel Yük (Ndm)", unit: "kN", type: "number", min: 0, max: 100000, step: 100, default: 3200 },
          { name: "unit_display", label: "Ölçü Birimi", type: "select", options: ["cm", "mm"], default: "cm" },
          {
            name: "wall_zone",
            label: "Bölge Durumu",
            type: "select",
            full: true,
            options: [
              { value: "critical", label: "Kritik Perde Yüksekliği İçi (z ≤ Hcr)" },
              { value: "non_critical", label: "Kritik Yükseklik Dışı (z > Hcr)" },
            ],
            default: "critical",
          },
        ],
      },
      {
        title: "Uç Bölgesi Donatısı",
        fields: [
          { name: "boundary_length_mm", label: "Uç Bölgesi Uzunluğu (lu)", unit: "mm", type: "number", min: 200, max: 4000, step: 50, default: 600 },
          { name: "boundary_bar_count", label: "Uç Boyuna Adet", unit: "adet", type: "number", min: 4, max: 32, step: 2, default: 10 },
          { name: "boundary_bar_dia_mm", label: "Uç Boyuna Çapı", unit: "mm", type: "select", options: BAR_DIA_OPTIONS, default: 16 },
          { name: "boundary_stirrup_dia_mm", label: "Uç Etriye/Çiroz Çapı", unit: "mm", type: "select", options: STIRRUP_DIA_OPTIONS, default: 10 },
          { name: "boundary_stirrup_spacing_mm", label: "Uç Etriye Aralığı (su)", unit: "mm", type: "number", min: 40, max: 300, step: 10, default: 90 },
        ],
      },
      {
        title: "Gövde Donatısı (Çift Sıra) & Çiroz",
        fields: [
          { name: "web_vert_dia_mm", label: "Gövde Düşey Çapı", unit: "mm", type: "select", options: [8, 10, 12, 14, 16], default: 10 },
          { name: "web_vert_spacing_mm", label: "Gövde Düşey Aralığı (sv)", unit: "mm", type: "number", min: 75, max: 400, step: 10, default: 200 },
          { name: "web_horiz_dia_mm", label: "Gövde Yatay Çapı", unit: "mm", type: "select", options: [8, 10, 12, 14, 16], default: 10 },
          { name: "web_horiz_spacing_mm", label: "Gövde Yatay Aralığı (sh)", unit: "mm", type: "number", min: 75, max: 400, step: 10, default: 200 },
          { name: "web_crosstie_density", label: "Gövde Çiroz Yoğunluğu", unit: "adet/m²", type: "number", min: 0, max: 30, step: 1, default: 10, full: true },
        ],
      },
      {
        title: "Pafta & Antet",
        fields: [
          { name: "sheet_no", label: "Pafta No", type: "text", default: "S-04" },
          { name: "designer", label: "Tasarlayan", type: "text", default: "İnş. Müh." },
          { name: "project_name", label: "Proje Adı", type: "text", full: true, default: "TBDY 2018 Betonarme Uygulama Projesi" },
        ],
      },
    ],
  },

  stair: {
    title: "Merdiven Girdileri (TS 500)",
    groups: [
      {
        title: "Eleman & Malzeme",
        fields: [
          { name: "element_code", label: "Eleman Adı", type: "text", default: "M101" },
          { name: "concrete_class", label: "Beton Sınıfı", type: "select", options: CONCRETE_OPTIONS, default: "C30" },
          { name: "steel_class", label: "Donatı Sınıfı", type: "select", options: STEEL_OPTIONS, default: "S420" },
          { name: "cover_mm", label: "Paspayı (c)", unit: "mm", type: "number", min: 5, max: 80, step: 5, default: 20 },
        ],
      },
      {
        title: "Geometri & Sahanlıklar",
        fields: [
          { name: "flight_rise_mm", label: "Kol Yükselmesi (Hkol)", unit: "mm", type: "number", min: 500, max: 5000, step: 50, default: 1500 },
          { name: "riser_count", label: "Rıht Sayısı (nr)", unit: "adet", type: "number", min: 3, max: 24, step: 1, default: 9 },
          { name: "tread_mm", label: "Basamak Genişliği (b)", unit: "mm", type: "number", min: 200, max: 400, step: 5, default: 290 },
          { name: "waist_thickness_mm", label: "Plak Kalınlığı (hp)", unit: "mm", type: "number", min: 80, max: 400, step: 10, default: 160 },
          { name: "bottom_landing_mm", label: "Alt Sahanlık (Ls1)", unit: "mm", type: "number", min: 600, max: 4000, step: 50, default: 1200 },
          { name: "top_landing_mm", label: "Üst Sahanlık (Ls2)", unit: "mm", type: "number", min: 600, max: 4000, step: 50, default: 1200 },
          { name: "flight_width_mm", label: "Kol Genişliği (B)", unit: "mm", type: "number", min: 800, max: 3500, step: 50, default: 1200 },
          { name: "unit_display", label: "Ölçü Birimi", type: "select", options: ["cm", "mm"], default: "cm" },
        ],
      },
      {
        title: "Asal & Dağıtma Donatısı",
        fields: [
          { name: "main_bar_dia_mm", label: "Asal Donatı Çapı", unit: "mm", type: "select", options: [10, 12, 14, 16], default: 12 },
          { name: "main_bar_spacing_mm", label: "Asal Aralık (s_asal)", unit: "mm", type: "number", min: 60, max: 350, step: 10, default: 150 },
          { name: "dist_bar_dia_mm", label: "Dağıtma Çapı", unit: "mm", type: "select", options: [8, 10, 12], default: 8 },
          { name: "dist_bar_spacing_mm", label: "Dağıtma Aralık (s_dag)", unit: "mm", type: "number", min: 60, max: 400, step: 10, default: 200 },
        ],
      },
      {
        title: "Pafta & Antet",
        fields: [
          { name: "sheet_no", label: "Pafta No", type: "text", default: "S-05" },
          { name: "designer", label: "Tasarlayan", type: "text", default: "İnş. Müh." },
          { name: "project_name", label: "Proje Adı", type: "text", full: true, default: "TBDY 2018 Betonarme Uygulama Projesi" },
        ],
      },
    ],
  },
};

export function getDefaultValues(elementType) {
  const schema = ELEMENT_SCHEMAS[elementType];
  const values = {};
  for (const group of schema.groups) {
    for (const f of group.fields) {
      values[f.name] = f.default;
    }
  }
  return values;
}

export function renderElementForm(formEl, elementType, currentValues, onChange) {
  const schema = ELEMENT_SCHEMAS[elementType];
  formEl.innerHTML = "";

  for (const group of schema.groups) {
    const block = document.createElement("div");
    block.className = "form-group-block";

    const title = document.createElement("div");
    title.className = "group-title";
    title.textContent = group.title;
    block.appendChild(title);

    const grid = document.createElement("div");
    grid.className = "field-grid";

    for (const f of group.fields) {
      const wrap = document.createElement("div");
      wrap.className = f.type === "checkbox" ? "field field-checkbox" : "field";
      if (f.full) {
        wrap.style.gridColumn = "1 / -1";
      }
      if (f.showWhen) {
        wrap.dataset.showWhen = f.showWhen;
        wrap.dataset.fieldName = f.name;
        if (!currentValues[f.showWhen]) {
          wrap.classList.add("hidden");
        }
      }

      const label = document.createElement("label");
      label.setAttribute("for", `inp-${f.name}`);
      label.innerHTML = `<span>${f.label}</span>${f.unit ? `<span class="unit">${f.unit}</span>` : ""}`;
      wrap.appendChild(label);

      let control;
      if (f.type === "select") {
        control = document.createElement("select");
        for (const opt of f.options) {
          const optionEl = document.createElement("option");
          if (typeof opt === "object") {
            optionEl.value = String(opt.value);
            optionEl.textContent = opt.label;
          } else {
            optionEl.value = String(opt);
            optionEl.textContent = f.unit === "mm" ? `Ø${opt}` : String(opt);
          }
          control.appendChild(optionEl);
        }
        control.value = String(currentValues[f.name] ?? f.default);
      } else if (f.type === "checkbox") {
        control = document.createElement("input");
        control.type = "checkbox";
        control.checked = Boolean(currentValues[f.name] ?? f.default);
      } else {
        control = document.createElement("input");
        control.type = f.type;
        if (f.min !== undefined) control.min = String(f.min);
        if (f.max !== undefined) control.max = String(f.max);
        if (f.step !== undefined) control.step = String(f.step);
        control.value = String(currentValues[f.name] ?? f.default);
      }

      control.id = `inp-${f.name}`;
      control.name = f.name;
      const handleUpdate = (isCommit = false) => {
        const raw = control.value;
        if (f.type === "number" || (f.type === "select" && typeof f.default === "number")) {
          if (raw.trim() === "") {
            control.classList.add("input-invalid");
            onChange(f.name, null, { valid: false, reason: `${f.label} boş bırakılamaz` });
            return;
          }
          let parsed = Number(raw);
          if (!Number.isFinite(parsed)) {
            control.classList.add("input-invalid");
            onChange(f.name, null, { valid: false, reason: `${f.label} geçerli bir sayı olmalıdır` });
            return;
          }
          // Adet alanları (step=1 veya step=2, birim 'adet') tam sayı olmalıdır
          const isIntField = f.unit === "adet" || (typeof f.default === "number" && f.type === "select");
          if (isIntField && !Number.isInteger(parsed)) {
            if (isCommit) {
              parsed = Math.round(parsed);
              control.value = String(parsed);
            } else {
              control.classList.add("input-invalid");
              onChange(f.name, null, { valid: false, reason: `${f.label} tam sayı olmalıdır` });
              return;
            }
          }
          if (f.min !== undefined && parsed < f.min) {
            control.classList.add("input-invalid");
            onChange(f.name, null, { valid: false, reason: `${f.label} en az ${f.min} olmalıdır` });
            return;
          }
          if (f.max !== undefined && parsed > f.max) {
            control.classList.add("input-invalid");
            onChange(f.name, null, { valid: false, reason: `${f.label} en fazla ${f.max} olmalıdır` });
            return;
          }
          control.classList.remove("input-invalid");
          onChange(f.name, parsed, { valid: true, immediate: isCommit });
        } else {
          control.classList.remove("input-invalid");
          onChange(f.name, raw, { valid: true, immediate: isCommit });
        }
      };

      if (f.type === "checkbox") {
        control.addEventListener("change", () => {
          const checked = control.checked;
          // Bağımlı alanları göster/gizle; gizlenenlerin geçersiz durumunu temizle
          formEl.querySelectorAll(`[data-show-when="${f.name}"]`).forEach((depWrap) => {
            depWrap.classList.toggle("hidden", !checked);
            if (!checked) {
              const depName = depWrap.dataset.fieldName;
              const depInput = depWrap.querySelector("input, select");
              const lastValue = currentValues[depName];
              if (depInput && lastValue !== undefined) {
                depInput.value = String(lastValue);
                depInput.classList.remove("input-invalid");
              }
              onChange(depName, lastValue, { valid: true });
            }
          });
          onChange(f.name, checked, { valid: true, immediate: true });
        });
      } else {
        control.addEventListener("input", () => handleUpdate(false));
        control.addEventListener("change", () => handleUpdate(true));
      }

      if (f.type === "checkbox") {
        wrap.insertBefore(control, label);
      } else {
        wrap.appendChild(control);
      }
      grid.appendChild(wrap);
    }

    block.appendChild(grid);
    formEl.appendChild(block);
  }
}
