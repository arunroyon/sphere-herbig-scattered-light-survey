const STORAGE_KEY = "sphere_herbig_morphology_responses_v1";

const state = {
  manifest: null,
  schema: null,
  records: [],
  current: null,
  responses: {},
  step: "morphology",
};

const $ = (id) => document.getElementById(id);

function loadResponses() {
  try {
    state.responses = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
  } catch {
    state.responses = {};
  }
}

function saveResponses() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(state.responses));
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
    updateProgress();
    chooseRandom(false);
  } catch (error) {
    showError(
      `Could not load data/manifest.json. Build the assets first and serve this folder with python3 -m http.server. Details: ${error.message}`,
    );
    updateProgress();
  }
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

function updateProgress() {
  const total = state.records.length;
  const done = Object.values(state.responses).filter((r) => r.saved === true).length;
  $("progressText").textContent = total ? `${done}/${total} saved` : "No manifest loaded";
  $("progressBar").style.width = total ? `${Math.round((done / total) * 100)}%` : "0%";
}

function chooseRandom(allowAnswered) {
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
    .sort((a, b) => `${a.source} ${a.date} ${a.visit_id}`.localeCompare(`${b.source} ${b.date} ${b.visit_id}`));
}

function exportCsv() {
  const rows = exportRows();
  const columns = [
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
  downloadBlob(csv, `sphere_herbig_morphology_${dateStamp()}.csv`, "text/csv");
}

function exportJson() {
  downloadBlob(
    JSON.stringify({ exported_at: new Date().toISOString(), responses: exportRows() }, null, 2),
    `sphere_herbig_morphology_${dateStamp()}.json`,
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

$("randomUnseenBtn").addEventListener("click", () => chooseRandom(false));
$("randomAnyBtn").addEventListener("click", () => chooseRandom(true));
$("exportCsvBtn").addEventListener("click", exportCsv);
$("exportJsonBtn").addEventListener("click", exportJson);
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
  saveNotesFromTextAreas();
  setCurrentResponse({ saved: true });
  chooseRandom(false);
  window.scrollTo({ top: 0, behavior: "smooth" });
});
$("morphologyNotes").addEventListener("input", () => setCurrentResponse({ morphology_notes: $("morphologyNotes").value, saved: false }));
$("companionNotes").addEventListener("input", () => setCurrentResponse({ companion_notes: $("companionNotes").value, saved: false }));

init();
