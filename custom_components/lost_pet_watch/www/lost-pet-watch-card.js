/* TASSO Lost Pet Watch dashboard card. Public notices use HA's authenticated socket. */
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

function normalizedSpecies(value) {
  const species = String(value || "").trim();
  const key = species.toLocaleLowerCase();
  if (["cat", "cats", "katze", "katzen"].includes(key)) return "cats";
  if (["dog", "dogs", "hund", "hunde"].includes(key)) return "dogs";
  if (["other", "others", "andere", "sonstige", "sonstiges"].includes(key)) return "other";
  return species;
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, character => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&#39;" })[character]);
}

function speciesCategory(value) {
  const species = String(value || "").trim().toLocaleLowerCase();
  if (["cat", "cats", "katze", "katzen"].includes(species) || species.includes("katze")) return "cats";
  if (["dog", "dogs", "hund", "hunde"].includes(species) || species.includes("hund")) return "dogs";
  return "other";
}

function speciesMatches(petSpecies, selected) {
  if (!selected.length) return true;
  const label = String(petSpecies || "").trim().toLocaleLowerCase();
  const category = speciesCategory(label);
  return selected.some(value => {
    if (["cats", "dogs", "other"].includes(value)) return value === category;
    return value.toLocaleLowerCase() === label;
  });
}

function automaticTitle(config, language) {
  const selected = config.species || [];
  if (language === "de") {
    const subjects = { cats: "Vermisste Katzen", dogs: "Vermisste Hunde", other: "Vermisste Sonstige" };
    const subject = selected.length === 1 && subjects[selected[0]] ? subjects[selected[0]] : "Vermisste Tiere";
    return `TASSO Lost Pet Watch • ${subject}`;
  }
  const subjects = { cats: "Missing cats", dogs: "Missing dogs", other: "Other missing pets" };
  const subject = selected.length === 1 && subjects[selected[0]] ? subjects[selected[0]] : "Missing pets";
  return `TASSO Lost Pet Watch • ${subject}`;
}

function distanceCompare(a, b) {
  const parsedA = Number(a.distance_km);
  const parsedB = Number(b.distance_km);
  const distanceA = a.distance_km == null || !Number.isFinite(parsedA) ? Infinity : parsedA;
  const distanceB = b.distance_km == null || !Number.isFinite(parsedB) ? Infinity : parsedB;
  return distanceA - distanceB;
}

function uniqueImageUrls(pet) {
  return [...new Set([
    pet?.primary_image_url,
    ...(Array.isArray(pet?.image_urls) ? pet.image_urls : []),
  ].filter(url => typeof url === "string" && url.trim()).map(url => url.trim()))];
}

function officialNoticeUrl(pet) {
  return pet.detail_url || `https://www.tasso.net/Tierregister/Suchmeldungen?snr=${encodeURIComponent(pet.snr || "")}`;
}

function mergeReportDetails(summary, details) {
  const profile = { ...summary, ...(details && typeof details === "object" ? details : {}) };
  for (const [field] of REPORT_FIELDS) {
    if (profile[field] == null || profile[field] === "") profile[field] = summary[field];
  }
  profile.image_urls = [...new Set([...uniqueImageUrls(details), ...uniqueImageUrls(summary)])];
  profile.primary_image_url = profile.image_urls[0] || summary.primary_image_url || null;
  profile.reporting_links = { ...summary.reporting_links, ...details?.reporting_links };
  return profile;
}

class LostPetWatchCard extends HTMLElement {
  setConfig(config) {
    config = config || {};
    const layout = config.layout === "triangle" ? "featured" : config.layout;
    this.config = {
      title: "", layout: "horizontal", species: [], sort_by: "distance",
      max_age_days: 0, max_distance_km: 0, show_empty: true, show_direction: true, show_location: true,
      ...config, layout: LAYOUTS.includes(layout) ? layout : "horizontal",
    };
    if (!Array.isArray(this.config.species)) {
      this.config.species = String(this.config.species || "").split(",").map(x => x.trim()).filter(Boolean);
    }
    this.config.species = [...new Set(this.config.species.map(normalizedSpecies))];
    if (typeof this.config.title !== "string") this.config.title = "";
    if (!this.config.title?.trim() || ["Vermisste Tiere", "Missing pets"].includes(this.config.title.trim())) this.config.title = "";
    if (!['distance', 'loss_date'].includes(this.config.sort_by)) this.config.sort_by = "distance";
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    this.shadowRoot.innerHTML = `<style>
      :host { display:block; font-family:var(--primary-font-family, sans-serif); color:var(--primary-text-color); }
      :host([hidden]) { display:none; }
      ha-card { padding:clamp(16px,3vw,24px); overflow:hidden; }
      .heading { display:flex; align-items:center; justify-content:space-between; gap:12px; margin:0 0 18px; font-size:1.2rem; }
      .count { display:inline-flex; align-items:center; justify-content:center; min-width:28px; height:28px;
        border-radius:999px; padding:0 8px; background:var(--secondary-background-color); color:var(--secondary-text-color); font-size:.8rem; }
      .grid { display:grid; gap:14px; grid-template-columns:repeat(auto-fit,minmax(min(100%,190px),1fr)); }
      .vertical { grid-template-columns:1fr; }
      .featured .pet:first-child { grid-column:1/-1; width:min(100%,420px); justify-self:center; }
      .pet { display:flex; flex-direction:column; min-width:0; border:1px solid var(--divider-color,#0001); border-radius:18px;
        padding:0; text-align:left; overflow:hidden; background:var(--secondary-background-color); color:inherit;
        box-shadow:0 3px 12px #0002; transition:transform .18s ease, box-shadow .18s ease, border-color .18s ease; }
      .pet:hover, .pet:focus-within { transform:translateY(-2px); box-shadow:0 8px 22px #0003; border-color:var(--primary-color); }
      .pet:first-child { border-color:var(--primary-color); box-shadow:0 0 0 1px var(--primary-color),0 5px 16px #0002; }
      .photo-button { display:block; position:relative; width:100%; padding:0; border:0; background:transparent; color:inherit; text-align:left; cursor:zoom-in; }
      .photo-button:focus-visible { outline:3px solid var(--primary-color); outline-offset:-3px; }
      .photo { width:100%; aspect-ratio:4/3; object-fit:cover; display:block; background:var(--primary-background-color); }
      .photo-placeholder { display:grid; place-items:center; aspect-ratio:4/3; color:var(--secondary-text-color); font-size:2.5rem; }
      .caption { display:grid; gap:7px; padding:12px 13px 14px; }
      .pet-actions { display:flex; flex-wrap:wrap; justify-content:flex-end; gap:8px; padding:0 10px 10px; }
      .details-button { display:inline-flex; align-items:center; gap:6px; min-height:34px; padding:0 10px; border:0; border-radius:10px;
        background:var(--primary-background-color); color:var(--primary-color); font:inherit; font-size:.82rem; text-decoration:none; cursor:pointer; }
      .details-button:hover, .details-button:focus-visible { outline:2px solid var(--primary-color); outline-offset:1px; }
      .profile-link { font-weight:600; }
      .pet-title { display:flex; align-items:baseline; justify-content:space-between; gap:8px; }
      .pet-name { overflow:hidden; padding:0; border:0; background:transparent; color:inherit; font:inherit; font-weight:600; text-align:left; text-overflow:ellipsis; white-space:nowrap; cursor:zoom-in; }
      .pet-name:focus-visible { outline:2px solid var(--primary-color); outline-offset:2px; }
      .species { color:var(--secondary-text-color); font-size:.82rem; flex:none; }
      .distance { color:var(--primary-color); font-weight:600; font-size:.92rem; }
      .place { color:var(--secondary-text-color); font-size:.84rem; line-height:1.3; overflow-wrap:anywhere; }
      .facts { color:var(--secondary-text-color); font-size:.78rem; }
      .empty { color:var(--secondary-text-color); text-align:center; padding:18px 8px; }
      .new { padding:14px; margin-bottom:16px; border-radius:16px; background:var(--primary-color); color:var(--text-primary-color,#fff); }
      .new[hidden] { display:none; }
      .new img { width:100%; max-height:320px; object-fit:cover; border-radius:12px; display:block; margin-bottom:12px; }
      .image-overlay { position:fixed; inset:0; z-index:10000; display:grid; grid-template-rows:auto minmax(0,1fr); gap:8px;
        padding:max(12px,env(safe-area-inset-top,0px)) max(8px,env(safe-area-inset-right,0px))
          max(16px,env(safe-area-inset-bottom,0px)) max(8px,env(safe-area-inset-left,0px));
        box-sizing:border-box; background:#000e; color:#fff; }
      .image-toolbar { display:grid; grid-template-columns:minmax(0,1fr) auto minmax(0,1fr); align-items:center; gap:10px; min-height:48px; }
      .image-title { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; font-size:.95rem; }
      .image-count { justify-self:center; font-variant-numeric:tabular-nums; font-weight:600; }
      .image-close { justify-self:end; width:42px; height:42px; border:0; border-radius:50%; background:#ffffff22; color:#fff; font-size:1.6rem; cursor:pointer; }
      .image-frame { position:relative; display:grid; place-items:center; min-width:0; min-height:0; }
      .full-image { display:block; max-width:100%; max-height:100%; object-fit:contain; border-radius:8px; }
      .image-empty { color:#fff; text-align:center; }
      .image-load-status { position:absolute; left:50%; bottom:10px; transform:translateX(-50%); max-width:80%;
        margin:0; padding:7px 11px; border-radius:999px; background:#111d; color:#fff; text-align:center; font-size:.82rem; }
      .image-load-status[data-state="error"] { background:#7b2929e8; }
      .full-image[hidden], .image-empty[hidden] { display:none; }
      .image-load-status[hidden], .sheet-status[hidden] { display:none; }
      .image-nav { position:absolute; top:50%; transform:translateY(-50%); display:grid; place-items:center; width:48px; height:58px;
        border:0; border-radius:14px; background:#111c; color:#fff; font-size:2rem; cursor:pointer; }
      .image-nav:hover, .image-nav:focus-visible, .image-close:focus-visible { outline:2px solid #fff; outline-offset:2px; }
      .image-prev { left:8px; } .image-next { right:8px; }
      .image-nav[hidden] { display:none; }
      .overlay { position:fixed; inset:0; z-index:9999; background:#000a; display:flex; align-items:center; justify-content:center; padding:12px; box-sizing:border-box; }
      .sheet { background:var(--card-background-color,var(--primary-background-color,#fff)); color:var(--primary-text-color);
        width:min(720px,100%); max-height:92vh; overflow:auto; border-radius:22px; padding:clamp(16px,4vw,26px);
        box-sizing:border-box; position:relative; box-shadow:0 18px 50px #0006; }
      .sheet h2 { padding-right:42px; margin:0 0 8px; }
      .sheet-subtitle { color:var(--secondary-text-color); margin:0 0 16px; }
      .sheet-status { margin:0 0 14px; padding:10px 12px; border-radius:12px;
        background:var(--secondary-background-color); color:var(--secondary-text-color); font-size:.9rem; }
      .sheet-status[data-state="error"] { background:var(--error-color,#b3261e); color:var(--text-primary-color,#fff); }
      .sheet img { width:100%; max-height:50vh; object-fit:contain; background:#111; border-radius:14px; }
      .close { position:absolute; right:14px; top:12px; width:42px; height:42px; background:var(--secondary-background-color); border:0;
        color:inherit; border-radius:50%; font-size:1.7rem; cursor:pointer; }
      .gallery { display:grid; grid-template-columns:44px minmax(0,1fr) 44px; align-items:center; gap:8px; }
      .gallery button { border:0; background:var(--secondary-background-color); color:var(--primary-text-color); border-radius:50%; width:42px; height:42px; font-size:1.4rem; cursor:pointer; }
      .gallery-count { grid-column:1/-1; grid-row:1; text-align:center; color:var(--secondary-text-color); font-size:.82rem; }
      .gallery button[hidden] { display:none; }
      dl { display:grid; grid-template-columns:minmax(135px,36%) 1fr; gap:10px 14px; margin:20px 0 0; }
      dt { color:var(--secondary-text-color); } dd { margin:0; overflow-wrap:anywhere; }
      .actions { display:flex; flex-wrap:wrap; gap:10px; margin-top:20px; }
      .actions a { display:inline-flex; align-items:center; justify-content:center; min-height:42px; background:var(--primary-color); color:var(--text-primary-color,#fff);
        padding:0 15px; border-radius:12px; text-decoration:none; font-weight:600; }
      @media(max-width:480px) { .grid { grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px; }
        .caption { padding:10px; } .featured .pet:first-child { width:min(100%,360px); } .image-nav { width:40px; height:48px; } dl { grid-template-columns:1fr; gap:3px; }
        dd { margin-bottom:8px; } }
      @media(max-width:600px) {
        .image-overlay { padding-top:max(56px,env(safe-area-inset-top,56px)); padding-bottom:max(64px,env(safe-area-inset-bottom,64px)); }
        .image-toolbar { grid-template-columns:minmax(0,1fr) 42px; grid-template-areas:"title close" "count close";
          min-height:64px; align-items:center; column-gap:10px; row-gap:2px; }
        .image-title { grid-area:title; align-self:end; }
        .image-count { grid-area:count; justify-self:start; align-self:start; padding:3px 9px; border-radius:999px; background:#ffffff20; font-size:.84rem; }
        .image-close { grid-area:close; align-self:center; }
      }
      @media(prefers-reduced-motion:reduce) { .pet { transition:none; } }
    </style><ha-card><h2 class="heading"><span class="title"></span><span class="count"></span></h2><div class="new" hidden></div><div class="grid"></div></ha-card>`;
    this.render();
  }

  // Keep the card receiving state updates while its dashboard wrapper is hidden.
  get connectedWhileHidden() { return this.config?.show_empty === false; }

  set editMode(value) {
    if (this._editMode === Boolean(value)) return;
    this._editMode = Boolean(value);
    if (this.config) this.render();
  }

  set preview(value) { this.editMode = value; }

  set hass(hass) {
    this._hass = hass;
    if (!this.config || this._loading || (this._fetched && Date.now() - this._fetched < 30000)) return;
    this._loading = true;
    hass.callWS({ type: "lost_pet_watch/reports" }).then(reports => {
      if (!Array.isArray(reports)) throw new TypeError("Expected a list of missing notices");
      this.reports = reports;
      this._reportsFailed = false;
      this._fetched = Date.now();
      this.render();
    }).catch(() => {
      this.reports = undefined;
      this._reportsFailed = true;
      this.render();
    }).finally(() => { this._loading = false; });
    if (!this._subscribed) {
      this._subscribed = true;
      hass.connection.subscribeEvents(event => {
        this.newReport = event.data;
        this._fetched = 0;
        this.render();
      }, "lost_pet_watch_new_report").catch(() => { this._subscribed = false; });
    }
  }

  getCardSize() { return this.hidden ? 0 : Math.max(3, Math.ceil((this.reports?.length || 0) / 2) * 2); }

  filtered() {
    const species = this.config.species;
    const limit = Number(this.config.max_distance_km) || 0;
    const age = Number(this.config.max_age_days) || 0;
    const today = Date.now();
    const pets = (this.reports || []).filter(pet =>
      speciesMatches(pet.species, species) &&
      (!limit || (pet.distance_km != null && Number(pet.distance_km) <= limit)) &&
      (!age || (pet.loss_date && (today - new Date(pet.loss_date).getTime()) / 86400000 <= age))
    );
    return pets.sort((a, b) => {
      if (this.config.sort_by === "loss_date") {
        const dateA = a.loss_date ? Date.parse(a.loss_date) : NaN;
        const dateB = b.loss_date ? Date.parse(b.loss_date) : NaN;
        if (Number.isFinite(dateA) && Number.isFinite(dateB) && dateA !== dateB) return dateB - dateA;
        if (Number.isFinite(dateA) !== Number.isFinite(dateB)) return Number.isFinite(dateA) ? -1 : 1;
      }
      return distanceCompare(a, b);
    });
  }

  distanceLabel(pet, language) {
    if (pet.distance_km == null) return language === "de" ? "Entfernung unbekannt" : "Distance unknown";
    const bearing = this.config.show_direction === false ? "" : compassDirection(pet, language);
    return `${Number(pet.distance_km).toFixed(1)} km${bearing ? ` ${bearing.arrow} ${bearing.name}` : ""}`;
  }

  render() {
    const root = this.shadowRoot;
    const pets = this.filtered();
    const hidden = this.config.show_empty === false && !this._editMode
      && Array.isArray(this.reports) && pets.length === 0;
    if (this.hidden !== hidden) {
      this.hidden = hidden;
      this.dispatchEvent(new CustomEvent("card-visibility-changed", {
        detail: { value: !hidden }, bubbles: true, composed: true,
      }));
    }
    const language = cardLanguage(this._hass);
    const text = language === "de" ? {
      new: "Neu vermisst", noPlace: "Verlustort nicht angegeben", loading: "Suchmeldungen werden geladen …",
      empty: "Keine passenden Suchmeldungen.", failed: "Suchmeldungen konnten nicht geladen werden.", unknown: "Tier", direction: "Richtung vom Suchgebiet",
      profile: "Steckbrief öffnen", details: "Weitere Details", openPhoto: "Foto groß anzeigen",
      close: "Schließen", report: "Tier bei TASSO e.V. melden", notice: "Offizielle Suchmeldung", hotline: "TASSO e.V. anrufen · +49 6190 937300",
    } : {
      new: "New missing notice", noPlace: "Loss location not provided", loading: "Loading missing notices …",
      empty: "No matching notices.", failed: "Could not load missing notices.", unknown: "Pet", direction: "Direction from search area",
      profile: "Open TASSO e.V. profile", details: "More details", openPhoto: "View photo full screen",
      close: "Close", report: "Report a found animal to TASSO e.V.", notice: "Official missing notice", hotline: "Call TASSO e.V. · +49 6190 937300",
    };
    root.querySelector(".title").textContent = this.config.title.trim() || automaticTitle(this.config, language);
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
    root.querySelector(".count").textContent = String(pets.length);
    if (!pets.length) {
      const empty = document.createElement("p"); empty.className = "empty";
      empty.textContent = this._reportsFailed ? text.failed : this.reports ? text.empty : text.loading;
      grid.append(empty);
    }
    for (const pet of pets) {
      const card = document.createElement("article"); card.className = "pet";
      const photoButton = document.createElement("button"); photoButton.className = "photo-button";
      photoButton.type = "button";
      photoButton.setAttribute("aria-label", `${text.openPhoto}: ${pet.name || pet.species || text.unknown}`);
      if (pet.primary_image_url || pet.image_urls?.[0]) {
        const image = document.createElement("img");
        image.className = "photo";
        image.src = pet.primary_image_url || pet.image_urls[0];
        image.alt = pet.name || text.unknown; image.loading = "lazy";
        photoButton.append(image);
      } else {
        const placeholder = document.createElement("span"); placeholder.className = "photo-placeholder";
        placeholder.textContent = "🐾"; placeholder.setAttribute("aria-hidden", "true"); photoButton.append(placeholder);
      }
      photoButton.onclick = () => this.openGallery(pet, photoButton);
      const caption = document.createElement("div"); caption.className = "caption";
      const heading = document.createElement("div"); heading.className = "pet-title";
      const title = document.createElement("button"); title.className = "pet-name"; title.type = "button";
      title.textContent = pet.name || text.unknown; title.onclick = () => this.openGallery(pet, title);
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
      const cardActions = document.createElement("div"); cardActions.className = "pet-actions";
      const profileLink = document.createElement("a"); profileLink.className = "details-button profile-link";
      profileLink.href = officialNoticeUrl(pet); profileLink.target = "_blank"; profileLink.rel = "noopener noreferrer";
      profileLink.textContent = `↗ ${text.profile}`;
      profileLink.setAttribute("aria-label", `${text.profile}: ${pet.name || text.unknown}`);
      const detailsButton = document.createElement("button"); detailsButton.className = "details-button";
      detailsButton.type = "button"; detailsButton.textContent = `ⓘ ${text.details}`;
      detailsButton.setAttribute("aria-label", `${text.details}: ${pet.name || text.unknown}`);
      detailsButton.onclick = () => this.openDetail(pet, detailsButton);
      cardActions.append(profileLink, detailsButton);
      card.append(photoButton, caption, cardActions);
      grid.append(card);
    }
  }

  async openGallery(pet, trigger) {
    const language = cardLanguage(this._hass);
    const text = language === "de"
      ? { close: "Schließen", previous: "Vorheriges Foto", next: "Nächstes Foto", noPhoto: "Keine Fotos verfügbar",
        loading: "Weitere Fotos werden geladen …", failed: "Weitere Fotos konnten nicht geladen werden" }
      : { close: "Close", previous: "Previous photo", next: "Next photo", noPhoto: "No photos available",
        loading: "Loading additional photos …", failed: "Additional photos could not be loaded" };
    let images = uniqueImageUrls(pet);
    let index = 0;
    const overlay = document.createElement("div"); overlay.className = "image-overlay";
    overlay.setAttribute("role", "dialog"); overlay.setAttribute("aria-modal", "true");
    overlay.setAttribute("aria-label", pet.name || (language === "de" ? "Tierfotos" : "Pet photos"));
    overlay.tabIndex = -1;
    const toolbar = document.createElement("div"); toolbar.className = "image-toolbar";
    const title = document.createElement("strong"); title.className = "image-title"; title.textContent = pet.name || (language === "de" ? "Vermisstes Tier" : "Missing pet");
    const count = document.createElement("span"); count.className = "image-count";
    count.setAttribute("aria-live", "polite");
    const close = document.createElement("button"); close.type = "button"; close.className = "image-close";
    close.textContent = "×"; close.setAttribute("aria-label", text.close);
    const frame = document.createElement("div"); frame.className = "image-frame";
    const image = document.createElement("img"); image.className = "full-image"; image.alt = pet.name || (language === "de" ? "Tierfoto" : "Pet photo");
    const empty = document.createElement("p"); empty.className = "image-empty"; empty.textContent = text.noPhoto;
    const previous = document.createElement("button"); previous.type = "button"; previous.className = "image-nav image-prev";
    previous.textContent = "‹"; previous.setAttribute("aria-label", text.previous);
    const next = document.createElement("button"); next.type = "button"; next.className = "image-nav image-next";
    next.textContent = "›"; next.setAttribute("aria-label", text.next);
    const loadStatus = document.createElement("p"); loadStatus.className = "image-load-status";
    loadStatus.setAttribute("role", "status"); loadStatus.textContent = text.loading;
    const show = () => {
      const hasImages = images.length > 0;
      image.hidden = !hasImages; empty.hidden = hasImages;
      previous.hidden = images.length < 2; next.hidden = images.length < 2;
      count.textContent = hasImages ? `${index + 1} / ${images.length}` : "0 / 0";
      if (hasImages) image.src = images[index];
    };
    const move = amount => {
      if (images.length < 2) return;
      index = (index + amount + images.length) % images.length;
      show();
    };
    const closeGallery = () => {
      overlay.remove();
      if (trigger?.isConnected) trigger.focus();
    };
    close.onclick = closeGallery;
    previous.onclick = () => move(-1);
    next.onclick = () => move(1);
    overlay.onclick = event => { if (event.target === overlay) closeGallery(); };
    overlay.onkeydown = event => {
      if (event.key === "Escape") { event.preventDefault(); closeGallery(); }
      else if (event.key === "ArrowLeft") { event.preventDefault(); move(-1); }
      else if (event.key === "ArrowRight") { event.preventDefault(); move(1); }
    };
    toolbar.append(title, count, close); frame.append(image, empty, previous, next, loadStatus);
    overlay.append(toolbar, frame); this.shadowRoot.append(overlay);
    show(); close.focus();

    try {
      const details = await this._hass.callWS({ type: "lost_pet_watch/detail", snr: pet.snr });
      if (!overlay.isConnected) return;
      const currentImage = images[index];
      images = [...new Set([...uniqueImageUrls(details), ...images])];
      index = Math.max(0, images.indexOf(currentImage));
      loadStatus.hidden = true;
      show();
    } catch {
      if (overlay.isConnected) {
        loadStatus.textContent = text.failed;
        loadStatus.dataset.state = "error";
      }
    }
  }

  async openDetail(summary, trigger) {
    const language = cardLanguage(this._hass);
    const labels = new Map(REPORT_FIELDS.map(([key, de, en]) => [key, language === "de" ? de : en]));
    const text = language === "de" ? {
      close: "Schließen", report: "Tier bei TASSO e.V. melden", notice: "Offizielle Suchmeldung",
      call: "TASSO e.V. anrufen · +49 6190 937300", loading: "Weitere Angaben und Fotos werden geladen …",
      failed: "Zusatzangaben konnten nicht geladen werden. Angezeigt werden die verfügbaren Suchdaten.",
      poster: "Suchplakat öffnen", unknown: "Vermisstes Tier", previous: "Vorheriges Foto", next: "Nächstes Foto",
    } : {
      close: "Close", report: "Report a found animal to TASSO e.V.", notice: "Official missing notice",
      call: "Call TASSO e.V. · +49 6190 937300", loading: "Loading additional details and photos …",
      failed: "Additional details could not be loaded. Showing the available search information.",
      poster: "Open poster", unknown: "Missing pet", previous: "Previous photo", next: "Next photo",
    };
    const overlay = document.createElement("div"); overlay.className = "overlay";
    overlay.setAttribute("role", "dialog"); overlay.setAttribute("aria-modal", "true"); overlay.tabIndex = -1;
    const sheet = document.createElement("div"); sheet.className = "sheet";
    const close = document.createElement("button"); close.className = "close"; close.textContent = "×"; close.setAttribute("aria-label", text.close);
    const status = document.createElement("p"); status.className = "sheet-status";
    status.setAttribute("role", "status"); status.textContent = text.loading;
    const content = document.createElement("div");
    const closeDetail = () => {
      overlay.remove();
      if (trigger?.isConnected) trigger.focus();
    };
    close.onclick = closeDetail;
    overlay.onclick = event => { if (event.target === overlay) closeDetail(); };
    overlay.onkeydown = event => {
      if (event.key === "Escape") { event.preventDefault(); closeDetail(); }
    };
    const renderProfile = pet => {
      content.replaceChildren();
      const title = document.createElement("h2");
      title.textContent = [pet.name || text.unknown, pet.snr].filter(Boolean).join(" · ");
      content.append(title);
      if (pet.species || pet.breed) {
        const subtitle = document.createElement("p"); subtitle.className = "sheet-subtitle";
        subtitle.textContent = [pet.species, pet.breed].filter(Boolean).join(" · "); content.append(subtitle);
      }
      const images = uniqueImageUrls(pet);
      if (images.length) {
        let index = 0; const gallery = document.createElement("div"); gallery.className = "gallery";
        const img = document.createElement("img"); img.alt = pet.name || (language === "de" ? "Tierfoto" : "Pet photo");
        const count = document.createElement("span"); count.className = "gallery-count";
        count.setAttribute("aria-live", "polite");
        const show = () => { img.src = images[index]; count.textContent = `${index + 1} / ${images.length}`; };
        const prev = document.createElement("button"); prev.textContent = "‹"; prev.setAttribute("aria-label", text.previous);
        const next = document.createElement("button"); next.textContent = "›"; next.setAttribute("aria-label", text.next);
        prev.hidden = images.length < 2; next.hidden = images.length < 2;
        prev.onclick = () => { index = (index - 1 + images.length) % images.length; show(); };
        next.onclick = () => { index = (index + 1) % images.length; show(); };
        show(); gallery.append(count, prev, img, next); content.append(gallery);
      }
      const details = document.createElement("dl");
      for (const [field] of REPORT_FIELDS) {
        let valueText = pet[field];
        if (field === "direction" && !valueText && pet.search_center && pet.latitude != null && pet.longitude != null) {
          const bearing = compassDirection(pet, language);
          if (bearing) valueText = `${bearing.arrow} ${bearing.name}`;
        }
        if (valueText == null || valueText === "") continue;
        if (field === "distance_km" && Number.isFinite(Number(valueText))) valueText = `${Number(valueText).toFixed(1)} km`;
        if (field === "loss_date") valueText = displayDate(valueText, language);
        const key = document.createElement("dt"); key.textContent = labels.get(field);
        const value = document.createElement("dd");
        if (field === "poster_url") {
          const link = document.createElement("a"); link.href = valueText; link.target = "_blank"; link.rel = "noopener noreferrer";
          link.textContent = text.poster; value.append(link);
        } else value.textContent = String(valueText);
        details.append(key, value);
      }
      content.append(details);
      const actions = document.createElement("div"); actions.className = "actions";
      const noticeUrl = pet.detail_url || officialNoticeUrl(pet);
      for (const [label, url] of [
        [text.report, pet.reporting_links?.found_animal || noticeUrl],
        [text.notice, noticeUrl], [text.call, pet.reporting_links?.hotline || "tel:+496190937300"],
      ]) {
        if (!url) continue;
        const link = document.createElement("a"); link.href = url; link.textContent = label;
        link.target = url.startsWith("tel:") ? "_self" : "_blank"; link.rel = "noopener noreferrer"; actions.append(link);
      }
      content.append(actions);
    };
    renderProfile(summary);
    sheet.append(close, status, content); overlay.append(sheet); this.shadowRoot.append(overlay);
    close.focus();
    try {
      const details = await this._hass.callWS({ type: "lost_pet_watch/detail", snr: summary.snr });
      if (!overlay.isConnected) return;
      renderProfile(mergeReportDetails(summary, details));
      status.hidden = true;
    } catch {
      if (!overlay.isConnected) return;
      status.textContent = text.failed;
      status.dataset.state = "error";
    }
  }
}

if (!customElements.get("lost-pet-watch-card")) customElements.define("lost-pet-watch-card", LostPetWatchCard);
if (!customElements.get("tasso-tierregister-card")) {
  customElements.define("tasso-tierregister-card", class TassoTierregisterCard extends LostPetWatchCard {});
}
window.customCards = window.customCards || [];
if (!window.customCards.some(card => card.type === "tasso-tierregister-card")) {
  window.customCards.push({ type: "tasso-tierregister-card", name: "TASSO Lost Pet Watch (compatibility)", description: "Legacy card type; use lost-pet-watch-card for new dashboards" });
}
if (!window.customCards.some(card => card.type === "lost-pet-watch-card")) {
  window.customCards.push({ type: "lost-pet-watch-card", name: "TASSO Lost Pet Watch", description: "Vermisste Tiere in der Nähe" });
}

class LostPetWatchCardEditor extends HTMLElement {
  setConfig(config) {
    config = config || {};
    this._speciesOpen = this._speciesOpen ?? false;
    const current = config.layout === "triangle" ? "featured" : config.layout;
    this.config = {
      title: "", layout: "horizontal", species: [], sort_by: "distance", max_age_days: 0, max_distance_km: 0,
      show_empty: true, show_direction: true, show_location: true, ...config,
      layout: LAYOUTS.includes(current) ? current : "horizontal",
    };
    if (!Array.isArray(this.config.species)) this.config.species = String(this.config.species || "").split(",").map(x => x.trim()).filter(Boolean);
    this.config.species = [...new Set(this.config.species.map(normalizedSpecies))];
    if (typeof this.config.title !== "string") this.config.title = "";
    if (["Vermisste Tiere", "Missing pets"].includes(this.config.title?.trim())) this.config.title = "";
    if (!["distance", "loss_date"].includes(this.config.sort_by)) this.config.sort_by = "distance";
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    this.render();
  }

  render() {
    const language = cardLanguage(this.hass);
    const de = language === "de";
    const t = de ? {
      title: "Kartenansicht anpassen", intro: "Stelle ein, welche Suchmeldungen du auf einen Blick sehen möchtest.",
      appearance: "Darstellung", showEmpty: "Karte ohne passende Suchmeldungen anzeigen", filters: "Treffer filtern", titleLabel: "Überschrift", titleHelp: "Leer lassen für eine passende Überschrift, zum Beispiel „Vermisste Katzen“.", species: "Tierarten",
      speciesAll: "Alle Tierarten", speciesHelp: "Wähle eine oder mehrere Tierarten aus.", cats: "Katzen", dogs: "Hunde", other: "Andere",
      age: "Maximales Alter der Verlustmeldung", ageHelp: "Tage seit dem Verlustdatum. 0 zeigt alle Meldungen.",
      distance: "Maximale Entfernung", distanceHelp: "Kilometer vom jeweiligen Suchgebiet. 0 zeigt alle Entfernungen.",
      sort: "Sortierung", sortDistance: "Reichweite / Distanz (nächste zuerst)", sortDate: "Vermisstendatum (neueste zuerst)",
      layout: "Anordnung", horizontal: "Nebeneinander", vertical: "Untereinander", featured: "Fokuskarte + Raster",
      extra: "Zusatzinfos", direction: "Himmelsrichtung ab Suchgebiet anzeigen", location: "Öffentlichen Verlustort anzeigen",
      preview: "Die nächstgelegene Meldung wird hervorgehoben. Entfernung und Richtung erscheinen, wenn TASSO e.V. Koordinaten bereitstellt.",
    } : {
      title: "Customize card", intro: "Choose which missing notices you want to see at a glance.",
      appearance: "Display", showEmpty: "Show card when no notices match", filters: "Filter results", titleLabel: "Heading", titleHelp: "Leave blank to use a matching heading, such as “Missing cats”.", species: "Species",
      speciesAll: "All species", speciesHelp: "Choose one or more animal types.", cats: "Cats", dogs: "Dogs", other: "Other",
      age: "Maximum age of loss notice", ageHelp: "Days since the loss date. 0 shows all notices.",
      distance: "Maximum distance", distanceHelp: "Kilometres from each search area. 0 shows all distances.",
      sort: "Sort by", sortDistance: "Distance (nearest first)", sortDate: "Loss date (newest first)",
      layout: "Arrangement", horizontal: "Side by side", vertical: "Stacked", featured: "Featured + grid",
      extra: "Extra details", direction: "Show compass direction from search area", location: "Show public loss location",
      preview: "The nearest notice is highlighted. Distance and direction appear when TASSO e.V. provides coordinates.",
    };
    const categoryLabels = { cats: t.cats, dogs: t.dogs, other: t.other };
    const selectedSpecies = this.config.species;
    const legacySpecies = selectedSpecies.filter(value => !categoryLabels[value]);
    const speciesOptions = ["cats", "dogs", "other", ...legacySpecies].map(value => {
      const label = categoryLabels[value] || value;
      const checked = selectedSpecies.includes(value) ? " checked" : "";
      return `<label class="species-choice"><input type="checkbox" name="species-option" value="${escapeHtml(value)}"${checked}><span>${escapeHtml(label)}</span></label>`;
    }).join("");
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
      .species-picker { position:relative; }
      .species-trigger { display:flex; align-items:center; justify-content:space-between; gap:12px; width:100%; min-height:46px; padding:10px 12px;
        border:1px solid var(--input-idle-line-color,var(--divider-color,#8886)); border-radius:12px; background:var(--input-fill-color,var(--secondary-background-color));
        color:var(--primary-text-color); font:inherit; text-align:left; cursor:pointer; }
      .species-trigger:focus-visible { outline:2px solid var(--primary-color); outline-offset:1px; }
      .species-options { position:absolute; z-index:2; top:calc(100% + 6px); left:0; right:0; display:grid; gap:4px; padding:8px;
        border:1px solid var(--divider-color,#8886); border-radius:12px; background:var(--card-background-color,var(--primary-background-color)); box-shadow:0 8px 24px #0004; }
      .species-options[hidden] { display:none; }
      .species-choice { display:flex; align-items:center; gap:10px; min-height:42px; padding:0 9px; border-radius:8px; cursor:pointer; }
      .species-choice:hover { background:var(--secondary-background-color); }
      .species-choice input { width:18px; min-height:18px; height:18px; accent-color:var(--primary-color); }
      .help { margin:0; }
      .toggle-list { display:grid; gap:12px; }
      .toggle { display:flex; align-items:center; gap:11px; font-weight:400; cursor:pointer; }
      .toggle input { width:20px; min-height:20px; height:20px; accent-color:var(--primary-color); }
      .preview { margin-top:16px; padding:12px 14px; border-radius:12px; background:var(--secondary-background-color); }
      @media(max-width:520px) { .field-grid { grid-template-columns:1fr; } .field.full { grid-column:auto; } }
    </style><ha-card>
      <header><span class="icon" aria-hidden="true">🐾</span><div><h2>${t.title}</h2><p>${t.intro}</p></div></header>
      <section><h3>${t.appearance}</h3><div class="field-grid">
        <div class="field full"><label for="title">${t.titleLabel}</label><input id="title" name="title" type="text" maxlength="80"><p class="help">${t.titleHelp}</p></div>
        <div class="field full"><label for="layout">${t.layout}</label><select id="layout" name="layout">
          <option value="horizontal">${t.horizontal}</option><option value="vertical">${t.vertical}</option><option value="featured">${t.featured}</option>
        </select></div>
        <label class="field full toggle"><input type="checkbox" name="show_empty">${t.showEmpty}</label>
      </div></section>
      <section><h3>${t.filters}</h3><div class="field-grid">
        <div class="field full"><label id="species-label">${t.species}</label><div class="species-picker">
          <button class="species-trigger" type="button" aria-haspopup="listbox" aria-expanded="${this._speciesOpen}" aria-controls="species-options"><span class="species-summary"></span><span aria-hidden="true">▾</span></button>
          <div class="species-options" id="species-options" role="group" aria-labelledby="species-label" ${this._speciesOpen ? "" : "hidden"}>${speciesOptions}</div>
        </div><p class="help">${t.speciesHelp}</p></div>
        <div class="field"><label for="sort_by">${t.sort}</label><select id="sort_by" name="sort_by"><option value="distance">${t.sortDistance}</option><option value="loss_date">${t.sortDate}</option></select></div>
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
    const speciesTrigger = root.querySelector(".species-trigger");
    const speciesOptionsElement = root.querySelector(".species-options");
    const updateSpeciesSummary = () => {
      const selected = this.config.species;
      speciesTrigger.querySelector(".species-summary").textContent = selected.length
        ? selected.map(value => categoryLabels[value] || value).join(", ")
        : t.speciesAll;
    };
    updateSpeciesSummary();
    root.querySelector('[name="max_age_days"]').value = Number(this.config.max_age_days) || 0;
    root.querySelector('[name="max_distance_km"]').value = Number(this.config.max_distance_km) || 0;
    root.querySelector('[name="layout"]').value = this.config.layout;
    root.querySelector('[name="sort_by"]').value = this.config.sort_by;
    root.querySelector('[name="show_empty"]').checked = this.config.show_empty !== false;
    root.querySelector('[name="show_direction"]').checked = this.config.show_direction !== false;
    root.querySelector('[name="show_location"]').checked = this.config.show_location !== false;
    speciesTrigger.addEventListener("click", () => {
      this._speciesOpen = !this._speciesOpen;
      speciesTrigger.setAttribute("aria-expanded", String(this._speciesOpen));
      speciesOptionsElement.hidden = !this._speciesOpen;
    });
    root.querySelectorAll('[name="species-option"]').forEach(input => input.addEventListener("change", () => {
      this.config = { ...this.config, species: [...new Set([...root.querySelectorAll('[name="species-option"]:checked')].map(option => normalizedSpecies(option.value)))] };
      updateSpeciesSummary();
      this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: this.config }, bubbles: true, composed: true }));
    }));
    root.querySelectorAll('input:not([name="species-option"]),select').forEach(input => {
      input.addEventListener("change", () => {
        const value = input.type === "checkbox" ? input.checked
          : input.type === "number" ? Math.max(0, Number(input.value) || 0)
          : input.value;
        this.config = { ...this.config, [input.name]: value };
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: this.config }, bubbles: true, composed: true }));
      });
    });
  }
}

if (!customElements.get("lost-pet-watch-card-editor")) customElements.define("lost-pet-watch-card-editor", LostPetWatchCardEditor);
if (!customElements.get("tasso-tierregister-card-editor")) {
  customElements.define("tasso-tierregister-card-editor", class TassoTierregisterCardEditor extends LostPetWatchCardEditor {});
}
const registeredCard = customElements.get("tasso-tierregister-card");
registeredCard.getConfigElement = () => document.createElement("tasso-tierregister-card-editor");
registeredCard.getStubConfig = () => ({ title: "", layout: "horizontal", species: [], sort_by: "distance", max_age_days: 0, max_distance_km: 0 });
const renamedCard = customElements.get("lost-pet-watch-card");
renamedCard.getConfigElement = () => document.createElement("lost-pet-watch-card-editor");
renamedCard.getStubConfig = registeredCard.getStubConfig;
