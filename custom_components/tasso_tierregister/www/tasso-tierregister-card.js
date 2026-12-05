/* TASSO e.V. Tierregister dashboard card. Public notices use HA's authenticated socket. */
const REPORT_FIELDS = [
  ["species", "Tierart", "Species"], ["breed", "Rasse", "Breed"],
  ["sex", "Geschlecht", "Sex"], ["color", "Farbe", "Color"],
  ["birth_date_text", "Geburt", "Birth date"], ["loss_date", "Vermisst seit", "Missing since"],
  ["loss_location", "Letzter öffentlicher Ort", "Last public location"],
  ["distance_km", "Entfernung zum Suchgebiet", "Distance from search area"],
  ["direction", "Richtung vom Suchgebiet", "Direction from search area"],
  ["special_features", "Besondere Kennzeichen", "Special features"],
  ["marking_hint", "Kennzeichnung", "Identification"],
  ["description", "Beschreibung", "Description"], ["poster_url", "Suchplakat", "Poster"],
];

const LAYOUTS = ["horizontal", "vertical", "featured"];

function cardLanguage(hass) {
  return String(hass?.locale?.language || hass?.language || "de").toLowerCase().startsWith("de") ? "de" : "en";
}

function compassDirection(pet, language = "de") {
  const center = pet.search_center;
  if (!center || pet.latitude == null || pet.longitude == null) return "";
  const lat1 = Number(center.latitude) * Math.PI / 180;
  const lat2 = Number(pet.latitude) * Math.PI / 180;
  const deltaLon = (Number(pet.longitude) - Number(center.longitude)) * Math.PI / 180;
  if (![lat1, lat2, deltaLon].every(Number.isFinite)) return "";
  const y = Math.sin(deltaLon) * Math.cos(lat2);
  const x = Math.cos(lat1) * Math.sin(lat2) - Math.sin(lat1) * Math.cos(lat2) * Math.cos(deltaLon);
  if (Math.abs(x) < 1e-12 && Math.abs(y) < 1e-12) return "";
  const bearing = (Math.atan2(y, x) * 180 / Math.PI + 360) % 360;
  const index = Math.round(bearing / 45) % 8;
  const names = language === "de"
    ? ["Norden", "Nordosten", "Osten", "Südosten", "Süden", "Südwesten", "Westen", "Nordwesten"]
    : ["north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"];
  const arrows = ["↑", "↗", "→", "↘", "↓", "↙", "←", "↖"];
  return { name: names[index], arrow: arrows[index] };
}

function displayDate(value, language) {
  if (!value) return "";
  const date = new Date(`${value}T00:00:00`);
  return Number.isNaN(date.getTime()) ? String(value) : new Intl.DateTimeFormat(language, { dateStyle: "medium" }).format(date);
}

class TassoTierregisterCard extends HTMLElement {
  setConfig(config) {
    const layout = config.layout === "triangle" ? "featured" : config.layout;
    this.config = {
      title: "Vermisste Tiere", layout: "horizontal", species: [],
      max_age_days: 0, max_distance_km: 0, show_direction: true, show_location: true,
      ...config, layout: LAYOUTS.includes(layout) ? layout : "horizontal",
    };
    if (!Array.isArray(this.config.species)) {
      this.config.species = String(this.config.species || "").split(",").map(x => x.trim()).filter(Boolean);
    }
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    this.shadowRoot.innerHTML = `<style>
      :host { display:block; font-family:var(--primary-font-family, sans-serif); color:var(--primary-text-color); }
      ha-card { padding:clamp(16px,3vw,24px); overflow:hidden; }
      .heading { display:flex; align-items:center; justify-content:space-between; gap:12px; margin:0 0 18px; font-size:1.2rem; }
      .count { display:inline-flex; align-items:center; justify-content:center; min-width:28px; height:28px;
        border-radius:999px; padding:0 8px; background:var(--secondary-background-color); color:var(--secondary-text-color); font-size:.8rem; }
      .grid { display:grid; gap:14px; grid-template-columns:repeat(auto-fit,minmax(min(100%,190px),1fr)); }
      .vertical { grid-template-columns:1fr; }
      .featured .pet:first-child { grid-column:1/-1; width:min(100%,420px); justify-self:center; }
      .pet { display:flex; flex-direction:column; min-width:0; border:1px solid var(--divider-color,#0001); border-radius:18px;
        padding:0; text-align:left; overflow:hidden; background:var(--secondary-background-color); color:inherit;
        cursor:pointer; box-shadow:0 3px 12px #0002; transition:transform .18s ease, box-shadow .18s ease, border-color .18s ease; }
      .pet:hover, .pet:focus-visible { transform:translateY(-2px); box-shadow:0 8px 22px #0003; border-color:var(--primary-color); outline:none; }
      .pet:first-child { border-color:var(--primary-color); box-shadow:0 0 0 1px var(--primary-color),0 5px 16px #0002; }
      .photo { width:100%; aspect-ratio:4/3; object-fit:cover; display:block; background:var(--primary-background-color); }
      .photo-placeholder { display:grid; place-items:center; aspect-ratio:4/3; color:var(--secondary-text-color); font-size:2.5rem; }
      .caption { display:grid; gap:7px; padding:12px 13px 14px; }
      .pet-title { display:flex; align-items:baseline; justify-content:space-between; gap:8px; }
      .pet-title strong { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
      .species { color:var(--secondary-text-color); font-size:.82rem; flex:none; }
      .distance { color:var(--primary-color); font-weight:600; font-size:.92rem; }
      .place { color:var(--secondary-text-color); font-size:.84rem; line-height:1.3; overflow-wrap:anywhere; }
      .facts { color:var(--secondary-text-color); font-size:.78rem; }
      .empty { color:var(--secondary-text-color); text-align:center; padding:18px 8px; }
      .new { padding:14px; margin-bottom:16px; border-radius:16px; background:var(--primary-color); color:var(--text-primary-color,#fff); }
      .new[hidden] { display:none; }
      .new img { width:100%; max-height:320px; object-fit:cover; border-radius:12px; display:block; margin-bottom:12px; }
      .overlay { position:fixed; inset:0; z-index:9999; background:#000a; display:flex; align-items:center; justify-content:center; padding:12px; box-sizing:border-box; }
      .sheet { background:var(--card-background-color,var(--primary-background-color,#fff)); color:var(--primary-text-color);
        width:min(720px,100%); max-height:92vh; overflow:auto; border-radius:22px; padding:clamp(16px,4vw,26px);
        box-sizing:border-box; position:relative; box-shadow:0 18px 50px #0006; }
      .sheet h2 { padding-right:42px; margin:0 0 8px; }
      .sheet-subtitle { color:var(--secondary-text-color); margin:0 0 16px; }
      .sheet img { width:100%; max-height:50vh; object-fit:contain; background:#111; border-radius:14px; }
      .close { position:absolute; right:14px; top:12px; width:42px; height:42px; background:var(--secondary-background-color); border:0;
        color:inherit; border-radius:50%; font-size:1.7rem; cursor:pointer; }
      .gallery { display:grid; grid-template-columns:44px minmax(0,1fr) 44px; align-items:center; gap:8px; }
      .gallery button { border:0; background:var(--secondary-background-color); color:var(--primary-text-color); border-radius:50%; width:42px; height:42px; font-size:1.4rem; cursor:pointer; }
      .gallery-count { grid-column:1/-1; text-align:center; color:var(--secondary-text-color); font-size:.82rem; }
      dl { display:grid; grid-template-columns:minmax(135px,36%) 1fr; gap:10px 14px; margin:20px 0 0; }
      dt { color:var(--secondary-text-color); } dd { margin:0; overflow-wrap:anywhere; }
      .actions { display:flex; flex-wrap:wrap; gap:10px; margin-top:20px; }
      .actions a { display:inline-flex; align-items:center; justify-content:center; min-height:42px; background:var(--primary-color); color:var(--text-primary-color,#fff);
        padding:0 15px; border-radius:12px; text-decoration:none; font-weight:600; }
      @media(max-width:480px) { .grid { grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px; }
        .caption { padding:10px; } .featured .pet:first-child { width:min(100%,360px); } dl { grid-template-columns:1fr; gap:3px; }
        dd { margin-bottom:8px; } }
      @media(prefers-reduced-motion:reduce) { .pet { transition:none; } }
    </style><ha-card><h2 class="heading"><span class="title"></span><span class="count"></span></h2><div class="new" hidden></div><div class="grid"></div></ha-card>`;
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

  distanceLabel(pet, language) {
    if (pet.distance_km == null) return language === "de" ? "Entfernung unbekannt" : "Distance unknown";
    const bearing = this.config.show_direction === false ? "" : compassDirection(pet, language);
    return `${Number(pet.distance_km).toFixed(1)} km${bearing ? ` ${bearing.arrow} ${bearing.name}` : ""}`;
  }

  render() {
    const root = this.shadowRoot;
    const language = cardLanguage(this._hass);
    const text = language === "de" ? {
      new: "Neu vermisst", noPlace: "Verlustort nicht angegeben", loading: "Suchmeldungen werden geladen …",
      empty: "Keine passenden Suchmeldungen.", unknown: "Tier", direction: "Richtung vom Suchgebiet",
      close: "Schließen", report: "Tier bei TASSO e.V. melden", notice: "Offizielle Suchmeldung", hotline: "TASSO e.V. anrufen · +49 6190 937300",
    } : {
      new: "New missing notice", noPlace: "Loss location not provided", loading: "Loading missing notices …",
      empty: "No matching notices.", unknown: "Pet", direction: "Direction from search area",
      close: "Close", report: "Report a found animal to TASSO e.V.", notice: "Official missing notice", hotline: "Call TASSO e.V. · +49 6190 937300",
    };
    root.querySelector(".title").textContent = this.config.title;
    const banner = root.querySelector(".new");
    banner.hidden = !this.newReport;
    if (this.newReport) {
      banner.replaceChildren();
      if (this.newReport.primary_image_url) {
        const photo = document.createElement("img");
        photo.src = this.newReport.primary_image_url;
        photo.alt = this.newReport.name || text.unknown;
        banner.append(photo);
      }
      const summary = document.createElement("strong");
      summary.textContent = `${text.new}: ${this.newReport.name || text.unknown} · ${this.newReport.loss_location || text.noPlace}`;
      banner.append(summary);
    }
    const grid = root.querySelector(".grid");
    const requestedLayout = this.config.layout === "triangle" ? "featured" : this.config.layout;
    grid.className = `grid ${LAYOUTS.includes(requestedLayout) ? requestedLayout : "horizontal"}`;
    grid.replaceChildren();
    const pets = this.filtered();
    root.querySelector(".count").textContent = String(pets.length);
    if (!pets.length) {
      const empty = document.createElement("p"); empty.className = "empty";
      empty.textContent = this.reports ? text.empty : text.loading;
      grid.append(empty);
    }
    for (const pet of pets) {
      const button = document.createElement("button"); button.className = "pet";
      button.type = "button";
      button.setAttribute("aria-label", `${pet.name || pet.species || text.unknown}, ${this.distanceLabel(pet, language)}`);
      if (pet.primary_image_url || pet.image_urls?.[0]) {
        const image = document.createElement("img");
        image.className = "photo";
        image.src = pet.primary_image_url || pet.image_urls[0];
        image.alt = pet.name || text.unknown; image.loading = "lazy";
        button.append(image);
      } else {
        const placeholder = document.createElement("span"); placeholder.className = "photo-placeholder";
        placeholder.textContent = "🐾"; placeholder.setAttribute("aria-hidden", "true"); button.append(placeholder);
      }
      const caption = document.createElement("div"); caption.className = "caption";
      const heading = document.createElement("div"); heading.className = "pet-title";
      const title = document.createElement("strong"); title.textContent = pet.name || text.unknown;
      heading.append(title);
      if (pet.species) { const species = document.createElement("span"); species.className = "species"; species.textContent = pet.species; heading.append(species); }
      const distance = document.createElement("span"); distance.className = "distance";
      distance.textContent = this.distanceLabel(pet, language);
      caption.append(heading, distance);
      if (this.config.show_location && pet.loss_location) {
        const place = document.createElement("span"); place.className = "place"; place.textContent = `⌖ ${pet.loss_location}`; caption.append(place);
      }
      if (pet.loss_date) {
        const facts = document.createElement("span"); facts.className = "facts";
        facts.textContent = `${language === "de" ? "Vermisst seit" : "Missing since"} ${displayDate(pet.loss_date, language)}`;
        caption.append(facts);
      }
      button.append(caption);
      button.onclick = () => this.openDetail(pet);
      grid.append(button);
    }
  }

  async openDetail(pet) {
    try { pet = await this._hass.callWS({ type: "tasso_tierregister/detail", snr: pet.snr }); }
    catch { /* The cached public summary still links to the official notice. */ }
    const language = cardLanguage(this._hass);
    const labels = new Map(REPORT_FIELDS.map(([key, de, en]) => [key, language === "de" ? de : en]));
    const text = language === "de" ? { close: "Schließen", report: "Tier bei TASSO e.V. melden", notice: "Offizielle Suchmeldung", call: "TASSO e.V. anrufen · +49 6190 937300" }
      : { close: "Close", report: "Report a found animal to TASSO e.V.", notice: "Official missing notice", call: "Call TASSO e.V. · +49 6190 937300" };
    const bearing = compassDirection(pet, language);
    if (bearing) pet.direction = `${bearing.arrow} ${bearing.name}`;
    if (pet.distance_km != null) pet.distance_km = `${Number(pet.distance_km).toFixed(1)} km`;
    if (pet.loss_date) pet.loss_date = displayDate(pet.loss_date, language);
    const overlay = document.createElement("div"); overlay.className = "overlay";
    const sheet = document.createElement("div"); sheet.className = "sheet";
    const close = document.createElement("button"); close.className = "close"; close.textContent = "×"; close.setAttribute("aria-label", text.close);
    close.onclick = () => overlay.remove();
    overlay.onclick = event => { if (event.target === overlay) overlay.remove(); };
    const title = document.createElement("h2"); title.textContent = `${pet.name || (language === "de" ? "Vermisstes Tier" : "Missing pet")} · ${pet.snr}`;
    sheet.append(close, title);
    if (pet.species || pet.breed) {
      const subtitle = document.createElement("p"); subtitle.className = "sheet-subtitle";
      subtitle.textContent = [pet.species, pet.breed].filter(Boolean).join(" · "); sheet.append(subtitle);
    }
    const images = pet.image_urls?.length ? pet.image_urls : [pet.primary_image_url].filter(Boolean);
    if (images.length) {
      let index = 0; const gallery = document.createElement("div"); gallery.className = "gallery";
      const img = document.createElement("img"); img.alt = pet.name || (language === "de" ? "Tierfoto" : "Pet photo");
      const count = document.createElement("span"); count.className = "gallery-count";
      const show = () => { img.src = images[index]; count.textContent = `${index + 1} / ${images.length}`; };
      const prev = document.createElement("button"); prev.textContent = "‹"; prev.setAttribute("aria-label", language === "de" ? "Vorheriges Foto" : "Previous photo");
      const next = document.createElement("button"); next.textContent = "›"; next.setAttribute("aria-label", language === "de" ? "Nächstes Foto" : "Next photo");
      prev.onclick = () => { index = (index - 1 + images.length) % images.length; show(); };
      next.onclick = () => { index = (index + 1) % images.length; show(); };
      show(); gallery.append(prev, img, next, count); sheet.append(gallery);
    }
    const details = document.createElement("dl");
    for (const [field] of REPORT_FIELDS) {
      if (pet[field] == null || pet[field] === "") continue;
      const key = document.createElement("dt"); key.textContent = labels.get(field);
      const value = document.createElement("dd");
      if (field === "poster_url") {
        const link = document.createElement("a"); link.href = pet[field]; link.target = "_blank"; link.rel = "noopener noreferrer";
        link.textContent = language === "de" ? "Suchplakat öffnen" : "Open poster"; value.append(link);
      } else value.textContent = String(pet[field]);
      details.append(key, value);
    }
    sheet.append(details);
    const actions = document.createElement("div"); actions.className = "actions";
    for (const [label, url] of [
      [text.report, pet.reporting_links?.found_animal || pet.detail_url],
      [text.notice, pet.detail_url], [text.call, pet.reporting_links?.hotline || "tel:+496190937300"],
    ]) {
      if (!url) continue;
      const link = document.createElement("a"); link.href = url; link.textContent = label;
      link.target = url.startsWith("tel:") ? "_self" : "_blank"; link.rel = "noopener noreferrer"; actions.append(link);
    }
    sheet.append(actions); overlay.append(sheet); this.shadowRoot.append(overlay);
    close.focus();
  }
}

if (!customElements.get("tasso-tierregister-card")) customElements.define("tasso-tierregister-card", TassoTierregisterCard);
window.customCards = window.customCards || [];
if (!window.customCards.some(card => card.type === "tasso-tierregister-card")) {
  window.customCards.push({ type: "tasso-tierregister-card", name: "TASSO e.V. Tierregister", description: "Vermisste Tiere in der Nähe" });
}

class TassoTierregisterCardEditor extends HTMLElement {
  setConfig(config) {
    const current = config.layout === "triangle" ? "featured" : config.layout;
    this.config = {
      title: "Vermisste Tiere", layout: "horizontal", species: [], max_age_days: 0, max_distance_km: 0,
      show_direction: true, show_location: true, ...config,
      layout: LAYOUTS.includes(current) ? current : "horizontal",
    };
    if (!Array.isArray(this.config.species)) this.config.species = String(this.config.species || "").split(",").map(x => x.trim()).filter(Boolean);
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    this.render();
  }

  render() {
    const language = cardLanguage(this.hass);
    const de = language === "de";
    const t = de ? {
      title: "Kartenansicht anpassen", intro: "Stelle ein, welche Suchmeldungen du auf einen Blick sehen möchtest.",
      appearance: "Darstellung", filters: "Treffer filtern", titleLabel: "Überschrift", species: "Tierarten",
      speciesHelp: "Mehrere Tierart-Bezeichnungen von TASSO e.V. mit Komma trennen, zum Beispiel Katze, Hund.",
      age: "Maximales Alter der Verlustmeldung", ageHelp: "Tage seit dem Verlustdatum. 0 zeigt alle Meldungen.",
      distance: "Maximale Entfernung", distanceHelp: "Kilometer vom jeweiligen Suchgebiet. 0 zeigt alle Entfernungen.",
      layout: "Anordnung", horizontal: "Nebeneinander", vertical: "Untereinander", featured: "Fokuskarte + Raster",
      extra: "Zusatzinfos", direction: "Himmelsrichtung ab Suchgebiet anzeigen", location: "Öffentlichen Verlustort anzeigen",
      preview: "Die nächstgelegene Meldung wird hervorgehoben. Entfernung und Richtung erscheinen, wenn TASSO e.V. Koordinaten bereitstellt.",
    } : {
      title: "Customize card", intro: "Choose which missing notices you want to see at a glance.",
      appearance: "Display", filters: "Filter results", titleLabel: "Heading", species: "Species",
      speciesHelp: "Separate animal labels published by TASSO e.V. with commas, for example Cat, Dog.",
      age: "Maximum age of loss notice", ageHelp: "Days since the loss date. 0 shows all notices.",
      distance: "Maximum distance", distanceHelp: "Kilometres from each search area. 0 shows all distances.",
      layout: "Arrangement", horizontal: "Side by side", vertical: "Stacked", featured: "Featured + grid",
      extra: "Extra details", direction: "Show compass direction from search area", location: "Show public loss location",
      preview: "The nearest notice is highlighted. Distance and direction appear when TASSO e.V. provides coordinates.",
    };
    this.shadowRoot.innerHTML = `<style>
      :host { display:block; color:var(--primary-text-color); font-family:var(--primary-font-family,sans-serif); }
      ha-card { padding:clamp(16px,3vw,24px); }
      header { display:flex; align-items:flex-start; gap:14px; margin-bottom:22px; }
      .icon { display:grid; place-items:center; flex:none; width:42px; height:42px; border-radius:14px; background:var(--primary-color); color:var(--text-primary-color,#fff); font-size:1.35rem; }
      h2 { font-size:1.15rem; margin:0 0 5px; }
      header p, .help, .preview { margin:0; color:var(--secondary-text-color); font-size:.88rem; line-height:1.45; }
      section + section { margin-top:22px; }
      h3 { margin:0 0 12px; font-size:.95rem; }
      .field-grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px; }
      .field { display:grid; gap:6px; min-width:0; }
      .field.full { grid-column:1/-1; }
      label { font-size:.88rem; font-weight:500; }
      input, select { box-sizing:border-box; width:100%; min-height:46px; padding:10px 12px; border:1px solid var(--input-idle-line-color,var(--divider-color,#8886));
        border-radius:12px; background:var(--input-fill-color,var(--secondary-background-color)); color:var(--primary-text-color); font:inherit; }
      input:focus, select:focus { outline:2px solid var(--primary-color); outline-offset:1px; border-color:transparent; }
      .toggle-list { display:grid; gap:12px; }
      .toggle { display:flex; align-items:center; gap:11px; font-weight:400; cursor:pointer; }
      .toggle input { width:20px; min-height:20px; height:20px; accent-color:var(--primary-color); }
      .preview { margin-top:16px; padding:12px 14px; border-radius:12px; background:var(--secondary-background-color); }
      @media(max-width:520px) { .field-grid { grid-template-columns:1fr; } .field.full { grid-column:auto; } }
    </style><ha-card>
      <header><span class="icon" aria-hidden="true">🐾</span><div><h2>${t.title}</h2><p>${t.intro}</p></div></header>
      <section><h3>${t.appearance}</h3><div class="field-grid">
        <div class="field full"><label for="title">${t.titleLabel}</label><input id="title" name="title" type="text" maxlength="80"></div>
        <div class="field full"><label for="layout">${t.layout}</label><select id="layout" name="layout">
          <option value="horizontal">${t.horizontal}</option><option value="vertical">${t.vertical}</option><option value="featured">${t.featured}</option>
        </select></div>
      </div></section>
      <section><h3>${t.filters}</h3><div class="field-grid">
        <div class="field full"><label for="species">${t.species}</label><input id="species" name="species" type="text" placeholder="${de ? "Katze, Hund" : "Cat, Dog"}"><p class="help">${t.speciesHelp}</p></div>
        <div class="field"><label for="max_age_days">${t.age}</label><input id="max_age_days" name="max_age_days" type="number" min="0" step="1"><p class="help">${t.ageHelp}</p></div>
        <div class="field"><label for="max_distance_km">${t.distance}</label><input id="max_distance_km" name="max_distance_km" type="number" min="0" step="1"><p class="help">${t.distanceHelp}</p></div>
      </div></section>
      <section><h3>${t.extra}</h3><div class="toggle-list">
        <label class="toggle"><input type="checkbox" name="show_direction">${t.direction}</label>
        <label class="toggle"><input type="checkbox" name="show_location">${t.location}</label>
      </div><p class="preview">${t.preview}</p></section>
    </ha-card>`;
    const root = this.shadowRoot;
    root.querySelector('[name="title"]').value = this.config.title || "";
    root.querySelector('[name="species"]').value = this.config.species.join(", ");
    root.querySelector('[name="max_age_days"]').value = Number(this.config.max_age_days) || 0;
    root.querySelector('[name="max_distance_km"]').value = Number(this.config.max_distance_km) || 0;
    root.querySelector('[name="layout"]').value = this.config.layout;
    root.querySelector('[name="show_direction"]').checked = this.config.show_direction !== false;
    root.querySelector('[name="show_location"]').checked = this.config.show_location !== false;
    root.querySelectorAll("input,select").forEach(input => {
      input.addEventListener("change", () => {
        const value = input.name === "species" ? input.value.split(",").map(x => x.trim()).filter(Boolean)
          : input.type === "checkbox" ? input.checked
          : input.type === "number" ? Math.max(0, Number(input.value) || 0)
          : input.value;
        this.config = { ...this.config, [input.name]: value };
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: this.config }, bubbles: true, composed: true }));
      });
    });
  }
}

if (!customElements.get("tasso-tierregister-card-editor")) customElements.define("tasso-tierregister-card-editor", TassoTierregisterCardEditor);
const registeredCard = customElements.get("tasso-tierregister-card");
registeredCard.getConfigElement = () => document.createElement("tasso-tierregister-card-editor");
registeredCard.getStubConfig = () => ({ title: "Vermisste Tiere", layout: "horizontal", species: [], max_age_days: 0, max_distance_km: 0 });
