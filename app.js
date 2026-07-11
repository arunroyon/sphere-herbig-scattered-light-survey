const STORAGE_KEY = "sphere_herbig_morphology_responses_v1";
const PROFILE_KEY = "sphere_herbig_morphology_reviewer_v1";

const HERO_ALIASES = [
  "Photon Falcon",
  "Nebula Knight",
  "Spiral Sentinel",
  "Ring Ranger",
  "Qphi Phantom",
  "Cosmic Comet",
  "Nova Guardian",
  "Atlas Arrow",
  "Polar Star",
  "Disk Defender",
  "Shadow Sparrow",
  "Rim Rider",
  "Orbit Owl",
  "Vega Vortex",
  "Infrared Ivy",
];

const state = {
  manifest: null,
  schema: null,
  records: [],
  current: null,
  responses: {},
  profile: null,
  started: false,
  step: "morphology",
};

const $ = (id) => document.getElementById(id);

function loadResponses() {
  state.responses = {};
  clearPersistedState();
}

function loadProfile() {
  state.profile = null;
  clearPersistedState();
}

function saveResponses() {
  // Keep the active classification run in memory only. A page reload starts fresh.
}

function saveProfile(profile) {
  state.profile = profile;
  renderProfile();
}

function clearPersistedState() {
  try {
    localStorage.removeItem(STORAGE_KEY);
    localStorage.removeItem(PROFILE_KEY);
    sessionStorage.removeItem(STORAGE_KEY);
    sessionStorage.removeItem(PROFILE_KEY);
  } catch {
    // Ignore storage access failures; the app still works with in-memory state.
  }
}

function showError(message) {
  const box = $("loadError");
  box.textContent = message;
  box.classList.remove("hidden");
}

async function loadJson(path) {
  const response = await fetch(path, { cache: "no-store" });
  if (!response.ok) {
    throw new Error(`${path}: HTTP ${response.status}`);
  }
  return response.json();
}

async function init() {
  loadResponses();
  loadProfile();
  try {
    const [manifest, schema] = await Promise.all([
      loadJson("data/manifest.json"),
      loadJson("schema/classification_schema.json"),
    ]);
    state.manifest = manifest;
    state.schema = schema;
    state.records = manifest.records || [];
    renderOptionGroups();
    renderSchemaDefinitions();
    renderProfile();
    updateProgress();
    showWelcome();
  } catch (error) {
    showError(
      `Could not load data/manifest.json. Build the assets first and serve this folder with python3 -m http.server. Details: ${error.message}`,
    );
    updateProgress();
  }
}

function profileReady() {
  return Boolean(state.profile?.reviewer_id && state.profile?.reviewer_name);
}

function makeReviewerId(name, type) {
  const slug = slugify(name).slice(0, 40) || "classifier";
  const random = randomToken(6);
  return `${type}_${slug}_${random}`;
}

function randomToken(length = 6) {
  const alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
  const bytes = new Uint8Array(length);
  if (window.crypto?.getRandomValues) {
    window.crypto.getRandomValues(bytes);
  } else {
    for (let i = 0; i < bytes.length; i += 1) bytes[i] = Math.floor(Math.random() * 256);
  }
  return Array.from(bytes, (value) => alphabet[value % alphabet.length]).join("");
}

function randomAlias() {
  return HERO_ALIASES[Math.floor(Math.random() * HERO_ALIASES.length)];
}

function setReviewer(name, type) {
  const cleaned = name.trim().replace(/\s+/g, " ");
  if (!cleaned) {
    alert("Please enter a name, or choose a superhero alias.");
    return null;
  }
  const now = new Date().toISOString();
  const profile = {
    reviewer_id: makeReviewerId(cleaned, type),
    reviewer_name: cleaned,
    reviewer_type: type,
    created_at: now,
    updated_at: now,
  };
  saveProfile(profile);
  return profile;
}

function startFreshSession(name, type) {
  const profile = setReviewer(name, type);
  if (!profile) return;
  state.responses = {};
  state.current = null;
  state.started = true;
  state.step = "morphology";
  $("welcomeScreen").classList.add("hidden");
  $("surveyApp").classList.remove("hidden");
  updateProgress();
  chooseRandom(false);
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function showWelcome() {
  state.started = false;
  state.current = null;
  state.responses = {};
  $("welcomeScreen").classList.remove("hidden");
  $("surveyApp").classList.add("hidden");
  updateProgress();
}

function renderProfile() {
  const ready = profileReady();
  const status = $("reviewerStatus");
  const badge = $("reviewerBadge");
  if (ready) {
    $("reviewerNameInput").value = state.profile.reviewer_name;
    status.textContent = `Saved as ${state.profile.reviewer_name} (${state.profile.reviewer_type}).`;
    status.classList.add("ready");
    badge.textContent = `Reviewer: ${state.profile.reviewer_name}`;
  } else {
    status.textContent = "No classifier ID saved yet.";
    status.classList.remove("ready");
    badge.textContent = "Reviewer: not set";
  }
}

function requireProfile() {
  if (profileReady() && state.started) return true;
  alert("Please enter your name or choose a superhero alias before saving/exporting classifications.");
  $("reviewerNameInput").focus();
  $("welcomeScreen").classList.remove("hidden");
  $("surveyApp").classList.add("hidden");
  $("welcomeScreen").scrollIntoView({ behavior: "smooth", block: "center" });
  return false;
}

function responseForCurrent() {
  if (!state.current) return {};
  return state.responses[state.current.id] || {};
}

function setCurrentResponse(patch) {
  if (!state.current) return;
  state.responses[state.current.id] = {
    ...responseForCurrent(),
    ...patch,
    ...profileFields(),
    id: state.current.id,
    source: state.current.source,
    source_title: state.current.source_title,
    date: state.current.date,
    filter: state.current.filter,
    visit_id: state.current.visit_id,
    observation_id: state.current.observation_id,
    member_observation_ids: state.current.member_observation_ids,
    centering_method: state.current.centering_method,
    updated_at: new Date().toISOString(),
  };
  saveResponses();
  updateProgress();
}

function profileFields() {
  return {
    reviewer_id: state.profile?.reviewer_id || "",
    reviewer_name: state.profile?.reviewer_name || "",
    reviewer_type: state.profile?.reviewer_type || "",
  };
}

function updateProgress() {
  const total = state.records.length;
  const done = Object.values(state.responses).filter((r) => r.saved === true).length;
  $("progressText").textContent = total
    ? state.started
      ? `${done}/${total} saved`
      : `${total} sources ready`
    : "No manifest loaded";
  $("progressBar").style.width = total ? `${Math.round((done / total) * 100)}%` : "0%";
}

function chooseRandom(allowAnswered) {
  if (!state.started) return;
  if (!state.records.length) return;
  const pool = allowAnswered
    ? state.records
    : state.records.filter((record) => !state.responses[record.id]?.saved);
  const source = pool.length ? pool : state.records;
  state.current = source[Math.floor(Math.random() * source.length)];
  state.step = "morphology";
  renderCurrent();
}

function renderCurrent() {
  if (!state.current) return;
  $("metadataPanel").classList.remove("hidden");
  $("morphologyStep").classList.toggle("hidden", state.step !== "morphology");
  $("companionStep").classList.toggle("hidden", state.step !== "companion");
  renderMetadata();
  renderImages("morphologyImages", state.current.images.morphology, "Central crop");
  renderImages("fullImages", state.current.images.full, "Full frame");
  fillFormFromResponse();
}

function renderMetadata() {
  const record = state.current;
  $("visitTitle").textContent = `${record.source_title} - ${record.date} - ${record.filter}`;
  const fields = [
    ["Visit", record.visit_id],
    ["Observation ID", record.observation_id],
    ["Members", record.member_observation_ids],
    ["Member count", record.member_count],
    ["Product level", record.product_level],
    ["Centering", record.centering_method],
    ["PI", record.pi_definition],
  ];
  $("visitMeta").innerHTML = fields
    .map(([key, value]) => `<dt>${escapeHtml(key)}</dt><dd>${escapeHtml(String(value || "-"))}</dd>`)
    .join("");
}

function renderImages(containerId, images, descriptor) {
  const container = $(containerId);
  const template = $("imageCardTemplate");
  container.innerHTML = "";
  [
    ["itot", "I_total"],
    ["qphi", "Q_phi"],
    ["pi", "PI = sqrt(Q^2 + U^2)"],
  ].forEach(([key, label]) => {
    const node = template.content.firstElementChild.cloneNode(true);
    const img = node.querySelector("img");
    const caption = node.querySelector("figcaption");
    img.src = images[key];
    img.alt = `${state.current.source_title} ${state.current.date} ${label} ${descriptor}`;
    caption.innerHTML = `<strong>${label}</strong><span>${descriptor}</span>`;
    container.appendChild(node);
  });
}

function renderOptionGroups() {
  renderRadioGroup("morphologyOptions", "primary_morphology", state.schema.primary_morphology, "primary_morphology");
  renderRadioGroup("channelOptions", "best_display_channel", state.schema.best_display_channel, "best_display_channel");
  renderRadioGroup("companionOptions", "companion_visible", state.schema.companion_visible, "companion_visible");
}

function renderRadioGroup(containerId, name, options, responseKey) {
  const container = $(containerId);
  container.innerHTML = options
    .map(
      (option) => `
        <label class="option">
          <input type="radio" name="${name}" value="${escapeAttr(option.id)}" data-response-key="${escapeAttr(responseKey)}" />
          <span>
            <strong>${escapeHtml(option.label)}</strong>
            <span>${escapeHtml(option.definition)}</span>
          </span>
        </label>
      `,
    )
    .join("");
  container.querySelectorAll("input").forEach((input) => {
    input.addEventListener("change", () => {
      setCurrentResponse({ [input.dataset.responseKey]: input.value, saved: false });
    });
  });
}

function renderSchemaDefinitions() {
  const container = $("schemaDefinitions");
  container.innerHTML = state.schema.primary_morphology
    .map(
      (item) => `
        <article class="schema-card">
          <h3>${escapeHtml(item.label)}</h3>
          <p>${escapeHtml(item.definition)}</p>
          ${
            item.examples?.length
              ? `<p class="muted">Examples: ${escapeHtml(item.examples.join(", "))}</p>`
              : ""
          }
        </article>
      `,
    )
    .join("");
}

function fillFormFromResponse() {
  const response = responseForCurrent();
  document.querySelectorAll("input[type='radio']").forEach((input) => {
    input.checked = response[input.dataset.responseKey] === input.value;
  });
  $("morphologyNotes").value = response.morphology_notes || "";
  $("companionNotes").value = response.companion_notes || "";
}

function saveNotesFromTextAreas() {
  setCurrentResponse({
    morphology_notes: $("morphologyNotes").value.trim(),
    companion_notes: $("companionNotes").value.trim(),
  });
}

function exportRows() {
  return Object.values(state.responses)
    .filter((response) => response.saved)
    .map((response) => ({
      ...profileFields(),
      ...response,
      reviewer_id: response.reviewer_id || state.profile?.reviewer_id || "",
      reviewer_name: response.reviewer_name || state.profile?.reviewer_name || "",
      reviewer_type: response.reviewer_type || state.profile?.reviewer_type || "",
    }))
    .sort((a, b) => `${a.source} ${a.date} ${a.visit_id}`.localeCompare(`${b.source} ${b.date} ${b.visit_id}`));
}

function exportCsv({ stopNow = false } = {}) {
  if (!requireProfile()) return;
  const rows = exportRows();
  if (!rows.length) {
    alert("No saved classifications yet. Save at least one source before exporting.");
    return;
  }
  const columns = [
    "reviewer_id",
    "reviewer_name",
    "reviewer_type",
    "id",
    "source",
    "source_title",
    "date",
    "filter",
    "visit_id",
    "observation_id",
    "member_observation_ids",
    "centering_method",
    "primary_morphology",
    "best_display_channel",
    "companion_visible",
    "morphology_notes",
    "companion_notes",
    "updated_at",
  ];
  const csv = [
    columns.join(","),
    ...rows.map((row) => columns.map((column) => csvCell(row[column] ?? "")).join(",")),
  ].join("\n");
  downloadBlob(csv, `sphere_herbig_morphology_${slugify(state.profile.reviewer_name)}_${dateStamp()}.csv`, "text/csv");
  if (stopNow) {
    const total = state.records.length;
    const done = rows.length;
    alert(`Thank you! Exported ${done}/${total} saved classifications. You can close this page now.`);
  }
}

function exportJson() {
  if (!requireProfile()) return;
  if (!exportRows().length) {
    alert("No saved classifications yet. Save at least one source before exporting.");
    return;
  }
  downloadBlob(
    JSON.stringify({ exported_at: new Date().toISOString(), reviewer: state.profile, responses: exportRows() }, null, 2),
    `sphere_herbig_morphology_${slugify(state.profile.reviewer_name)}_${dateStamp()}.json`,
    "application/json",
  );
}

function downloadBlob(content, filename, type) {
  const blob = new Blob([content], { type });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

function csvCell(value) {
  const text = String(value).replaceAll('"', '""');
  return `"${text}"`;
}

function dateStamp() {
  return new Date().toISOString().slice(0, 10).replaceAll("-", "");
}

function slugify(value) {
  return String(value)
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "");
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function escapeAttr(value) {
  return escapeHtml(value);
}

$("saveReviewerBtn").addEventListener("click", () => startFreshSession($("reviewerNameInput").value, "named"));
$("reviewerNameInput").addEventListener("keydown", (event) => {
  if (event.key === "Enter") {
    event.preventDefault();
    startFreshSession($("reviewerNameInput").value, "named");
  }
});
$("randomAliasBtn").addEventListener("click", () => startFreshSession(randomAlias(), "anonymous_alias"));
$("randomUnseenBtn").addEventListener("click", () => chooseRandom(false));
$("randomAnyBtn").addEventListener("click", () => chooseRandom(true));
$("exportCsvBtn").addEventListener("click", exportCsv);
$("exportJsonBtn").addEventListener("click", exportJson);
$("stopNowBtn").addEventListener("click", () => exportCsv({ stopNow: true }));
$("resetCurrentBtn").addEventListener("click", () => {
  if (!state.current) return;
  delete state.responses[state.current.id];
  saveResponses();
  updateProgress();
  fillFormFromResponse();
});
$("toCompanionBtn").addEventListener("click", () => {
  saveNotesFromTextAreas();
  state.step = "companion";
  renderCurrent();
  window.scrollTo({ top: 0, behavior: "smooth" });
});
$("backToMorphologyBtn").addEventListener("click", () => {
  saveNotesFromTextAreas();
  state.step = "morphology";
  renderCurrent();
});
$("saveBtn").addEventListener("click", () => {
  if (!requireProfile()) return;
  saveNotesFromTextAreas();
  setCurrentResponse({ saved: true });
  chooseRandom(false);
  window.scrollTo({ top: 0, behavior: "smooth" });
});
$("morphologyNotes").addEventListener("input", () => setCurrentResponse({ morphology_notes: $("morphologyNotes").value, saved: false }));
$("companionNotes").addEventListener("input", () => setCurrentResponse({ companion_notes: $("companionNotes").value, saved: false }));

init();
