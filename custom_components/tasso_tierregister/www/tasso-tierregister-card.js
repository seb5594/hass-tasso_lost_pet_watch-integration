/* TASSO Tierregister dashboard card. Public notices are loaded over HA's authenticated socket. */
const REPORT_FIELDS = [
  ["species", "Tierart"], ["breed", "Rasse"], ["sex", "Geschlecht"],
  ["color", "Farbe"], ["birth_date_text", "Geburt"],
  ["loss_date", "Vermisst seit"], ["loss_location", "Letzter bekannter Ort"],
  ["distance_km", "Entfernung (km)"], ["special_features", "Besonderheiten"],
  ["marking_hint", "Kennzeichnung"], ["description", "Beschreibung"],
  ["poster_url", "Suchplakat"],
];

class TassoTierregisterCard extends HTMLElement {
  setConfig(config) {
    this.config = {
      title: "Vermisste Tiere", layout: "horizontal", species: [],
      max_age_days: 0, max_distance_km: 0, ...config,
    };
    if (!Array.isArray(this.config.species)) {
      this.config.species = String(this.config.species || "").split(",").map(x => x.trim()).filter(Boolean);
    }
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    this.shadowRoot.innerHTML = `<style>
      :host { display:block; font-family:var(--primary-font-family, sans-serif); }
      ha-card { padding:18px; }
      h2 { margin:0 0 16px; font-size:1.25rem; }
      .grid { display:grid; gap:12px; }
      .horizontal { grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); }
      .vertical { grid-template-columns:1fr; }
      .triangle { grid-template-columns:repeat(2,minmax(0,1fr)); }
      .triangle .pet:first-child { grid-column:1 / -1; max-width:65%; justify-self:center; width:100%; }
      .square { grid-template-columns:repeat(2,minmax(0,1fr)); }
      .pet { border:0; border-radius:14px; padding:0; text-align:left; overflow:hidden;
        background:var(--secondary-background-color); color:var(--primary-text-color);
        cursor:pointer; box-shadow:0 2px 8px #0002; }
      .pet:first-child { outline:2px solid var(--primary-color); }
      .pet img { width:100%; aspect-ratio:4/3; object-fit:cover; display:block; }
      .pet .caption { padding:10px; }
      .pet strong { display:block; }
      .pet small { color:var(--secondary-text-color); }
      .empty { color:var(--secondary-text-color); }
      .overlay { position:fixed; inset:0; z-index:9999; background:#0009; display:flex;
        align-items:center; justify-content:center; padding:12px; box-sizing:border-box; }
      .sheet { background:var(--card-background-color,#fff); color:var(--primary-text-color);
        width:min(660px,100%); max-height:90vh; overflow:auto; border-radius:18px; padding:18px;
        box-sizing:border-box; position:relative; }
      .sheet h2 { padding-right:34px; }
      .sheet img { width:100%; max-height:48vh; object-fit:contain; background:#111; border-radius:10px; }
      .close { position:absolute; right:14px; top:12px; background:none; border:0;
        color:inherit; font-size:2rem; cursor:pointer; }
      .gallery { display:flex; align-items:center; gap:8px; }
      .gallery button { border:0; background:var(--primary-color); color:white; border-radius:8px; padding:10px; }
      dl { display:grid; grid-template-columns:minmax(110px,35%) 1fr; gap:6px 12px; }
      dt { color:var(--secondary-text-color); } dd { margin:0; overflow-wrap:anywhere; }
      .actions { display:flex; flex-wrap:wrap; gap:8px; margin-top:16px; }
      .actions a { background:var(--primary-color); color:white; padding:10px; border-radius:8px; text-decoration:none; }
      .new { padding:12px; margin-bottom:12px; border-radius:12px; background:var(--primary-color); color:white; }
    </style><ha-card><h2></h2><div class="new" hidden></div><div class="grid"></div></ha-card>`;
  }

  set hass(hass) {
    this._hass = hass;
    if (!this.config || this._loading || (this._fetched && Date.now() - this._fetched < 30000)) return;
    this._loading = true;
    hass.callWS({ type: "tasso_tierregister/reports" }).then(reports => {
      this.reports = reports;
      this._fetched = Date.now();
      this.render();
    }).catch(() => {
      this.reports = [];
      this.render();
    }).finally(() => { this._loading = false; });
    if (!this._subscribed) {
      this._subscribed = true;
      hass.connection.subscribeEvents(event => {
        this.newReport = event.data;
        this._fetched = 0;
        this.render();
      }, "tasso_tierregister_new_report").catch(() => { this._subscribed = false; });
    }
  }

  getCardSize() { return Math.max(3, Math.ceil((this.reports?.length || 0) / 2) * 2); }

  filtered() {
    const species = this.config.species.map(x => x.toLocaleLowerCase());
    const limit = Number(this.config.max_distance_km) || 0;
    const age = Number(this.config.max_age_days) || 0;
    const today = Date.now();
    return (this.reports || []).filter(pet =>
      (!species.length || species.includes(String(pet.species || "").toLocaleLowerCase())) &&
      (!limit || (pet.distance_km != null && Number(pet.distance_km) <= limit)) &&
      (!age || (pet.loss_date && (today - new Date(pet.loss_date).getTime()) / 86400000 <= age))
    ).sort((a, b) => (a.distance_km ?? Infinity) - (b.distance_km ?? Infinity));
  }

  render() {
    const root = this.shadowRoot;
    root.querySelector("h2").textContent = this.config.title;
    const banner = root.querySelector(".new");
    banner.hidden = !this.newReport;
    if (this.newReport) {
      banner.replaceChildren();
      if (this.newReport.primary_image_url) {
        const photo = document.createElement("img");
        photo.src = this.newReport.primary_image_url;
        photo.alt = this.newReport.name || "Neu vermisstes Tier";
        photo.style.cssText = "width:100%;max-height:300px;object-fit:cover;border-radius:8px";
        banner.append(photo);
      }
      const summary = document.createElement("strong");
      summary.textContent = `Neu vermisst: ${this.newReport.name || "Tier"} · ${this.newReport.loss_location || "Ort unbekannt"}`;
      banner.append(summary);
    }
    const grid = root.querySelector(".grid");
    grid.className = `grid ${["horizontal", "vertical", "triangle", "square"].includes(this.config.layout) ? this.config.layout : "horizontal"}`;
    grid.replaceChildren();
    const pets = this.filtered();
    if (!pets.length) {
      const empty = document.createElement("p"); empty.className = "empty";
      empty.textContent = this.reports ? "Keine passenden Suchmeldungen." : "Suchmeldungen werden geladen …";
      grid.append(empty);
    }
    for (const pet of pets) {
      const button = document.createElement("button"); button.className = "pet";
      const image = document.createElement("img");
      image.src = pet.primary_image_url || (pet.image_urls || [])[0] || "";
      image.alt = pet.name || "Vermisstes Tier"; image.loading = "lazy";
      const caption = document.createElement("div"); caption.className = "caption";
      const title = document.createElement("strong"); title.textContent = pet.name || pet.species || "Tier";
      const distance = document.createElement("small");
      distance.textContent = pet.distance_km == null ? "Entfernung unbekannt" : `${Number(pet.distance_km).toFixed(1)} km`;
      caption.append(title, distance); button.append(image, caption);
      button.onclick = () => this.openDetail(pet); grid.append(button);
    }
  }

  async openDetail(pet) {
    try {
      pet = await this._hass.callWS({ type: "tasso_tierregister/detail", snr: pet.snr });
    } catch { /* The cached public summary still links to the official notice. */ }
    const overlay = document.createElement("div"); overlay.className = "overlay";
    const sheet = document.createElement("div"); sheet.className = "sheet";
    const close = document.createElement("button"); close.className = "close"; close.textContent = "×";
    close.onclick = () => overlay.remove();
    overlay.onclick = event => { if (event.target === overlay) overlay.remove(); };
    const title = document.createElement("h2"); title.textContent = `${pet.name || "Vermisstes Tier"} · ${pet.snr}`;
    sheet.append(close, title);
    const images = pet.image_urls?.length ? pet.image_urls : [pet.primary_image_url].filter(Boolean);
    if (images.length) {
      let index = 0; const gallery = document.createElement("div"); gallery.className = "gallery";
      const img = document.createElement("img"); img.alt = pet.name || "Tierfoto";
      const show = () => { img.src = images[index]; };
      const prev = document.createElement("button"); prev.textContent = "‹";
      const next = document.createElement("button"); next.textContent = "›";
      prev.onclick = () => { index = (index - 1 + images.length) % images.length; show(); };
      next.onclick = () => { index = (index + 1) % images.length; show(); };
      show(); gallery.append(prev, img, next); sheet.append(gallery);
    }
    const details = document.createElement("dl");
    for (const [field, label] of REPORT_FIELDS) {
      if (pet[field] == null || pet[field] === "") continue;
      const key = document.createElement("dt"); key.textContent = label;
      const value = document.createElement("dd"); value.textContent = String(pet[field]);
      details.append(key, value);
    }
    sheet.append(details);
    const actions = document.createElement("div"); actions.className = "actions";
    for (const [label, url] of [
      ["Tier bei TASSO melden", pet.reporting_links?.found_animal || pet.detail_url],
      ["Offizielle Suchmeldung", pet.detail_url],
      ["TASSO anrufen · +49 6190 937300", pet.reporting_links?.hotline || "tel:+496190937300"],
    ]) {
      if (!url) continue;
      const link = document.createElement("a"); link.href = url; link.textContent = label;
      link.target = url.startsWith("tel:") ? "_self" : "_blank"; link.rel = "noopener noreferrer";
      actions.append(link);
    }
    sheet.append(actions); overlay.append(sheet); this.shadowRoot.append(overlay);
  }
}
if (!customElements.get("tasso-tierregister-card")) {
  customElements.define("tasso-tierregister-card", TassoTierregisterCard);
}
window.customCards = window.customCards || [];
if (!window.customCards.some(card => card.type === "tasso-tierregister-card")) {
  window.customCards.push({ type: "tasso-tierregister-card", name: "TASSO Tierregister", description: "Vermisste Tiere in der Nähe" });
}

class TassoTierregisterCardEditor extends HTMLElement {
  setConfig(config) {
    this.config = config;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    this.render();
  }
  render() {
    const form = document.createElement("form");
    form.style.cssText = "display:grid;gap:12px;padding:12px";
    const fields = [
      ["title", "Titel", "text"],
      ["species", "Tierarten (durch Kommas getrennt)", "text"],
      ["max_age_days", "Maximales Alter der Verlustmeldung (Tage)", "number"],
      ["max_distance_km", "Maximale Entfernung (km)", "number"],
    ];
    for (const [key, label, type] of fields) {
      const wrapper = document.createElement("label"); wrapper.textContent = label;
      const input = document.createElement("input"); input.name = key; input.type = type;
      input.value = Array.isArray(this.config[key]) ? this.config[key].join(", ") : (this.config[key] ?? "");
      input.style.cssText = "display:block;width:100%;padding:8px;box-sizing:border-box";
      wrapper.append(input); form.append(wrapper);
    }
    const wrapper = document.createElement("label"); wrapper.textContent = "Anordnung";
    const select = document.createElement("select"); select.name = "layout";
    for (const layout of ["horizontal", "vertical", "triangle", "square"]) {
      const option = document.createElement("option"); option.value = layout;
      option.textContent = {horizontal:"Nebeneinander", vertical:"Untereinander", triangle:"Dreieck", square:"Viereck"}[layout];
      select.append(option);
    }
    select.value = this.config.layout || "horizontal"; wrapper.append(select); form.append(wrapper);
    form.onchange = event => {
      const input = event.target;
      const value = input.name === "species" ? input.value.split(",").map(x => x.trim()).filter(Boolean)
        : input.type === "number" ? Number(input.value) : input.value;
      this.config = {...this.config, [input.name]: value};
      this.dispatchEvent(new CustomEvent("config-changed", {detail:{config:this.config}, bubbles:true, composed:true}));
    };
    this.shadowRoot.replaceChildren(form);
  }
}
if (!customElements.get("tasso-tierregister-card-editor")) {
  customElements.define("tasso-tierregister-card-editor", TassoTierregisterCardEditor);
}
const registeredCard = customElements.get("tasso-tierregister-card");
registeredCard.getConfigElement = () => document.createElement("tasso-tierregister-card-editor");
registeredCard.getStubConfig = () => ({layout:"horizontal"});
