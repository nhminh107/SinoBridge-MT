"use strict";

const $ = (s, scope = document) => scope.querySelector(s);
const namedLabels = new Map(Object.entries({
  CORRECT: "Chính xác", MISTRANSLATION: "Sai nghĩa", OMISSION: "Thiếu ý",
  UNSUPPORTED_ADDITION: "Thêm vô căn cứ", ENTITY_ERROR: "Sai thực thể",
  NUMBER_OR_TIME_ERROR: "Sai số / thời gian", OTHER: "Khác"
}));
const models = new Map([["e1_fairseq", ["E1", "Fairseq"]], ["e2_llm", ["E2", "LLM"]],
  ["e3_knowledge_v2", ["E3", "Knowledge v2"]]]);
const state = {samples: [], labels: [], index: 0, saved: {}, drafts: new Map(), files: [], reviewer: ""};
let openVersion = 0;
let userVersion = 0;
let timer;

function node(tag, text, className) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (className) el.className = className;
  return el;
}
function message(text) {
  const area = $("#toast");
  area.textContent = text;
  area.hidden = false;
  clearTimeout(timer);
  timer = setTimeout(() => { area.hidden = true; }, 3200);
}
function showError(text) {
  $("#error").textContent = text;
  $("#error").hidden = !text;
}
async function api(path, payload) {
  const response = await fetch("/api/" + path, {method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify(payload)});
  if (!response.headers.get("content-type")?.includes("application/json")) {
    throw new Error("Máy chủ chưa xử lý được yêu cầu (" + response.status + ").");
  }
  const data = await response.json();
  if (!response.ok) throw new Error(data.error);
  return data;
}
function download(name, text, mime) {
  const url = URL.createObjectURL(new Blob([text], {type: mime}));
  const link = node("a");
  link.href = url; link.download = name; document.body.append(link); link.click(); link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
const narrow = window.matchMedia("(max-width:760px)");
function menu(open) {
  document.body.classList.toggle("menu-open", open);
  $("#scrim").hidden = !open;
  $("#rail").inert = narrow.matches && !open;
  $("#menu").setAttribute("aria-expanded", String(open));
}
$("#menu").onclick = () => menu(true);
$("#scrim").onclick = $(".close-rail").onclick = $("#workspace").onclick = () => menu(false);
narrow.addEventListener("change", () => menu(false));
menu(false);

function renderList() {
  const list = $("#sample-list");
  const filter = $("#search").value.trim().toLowerCase();
  const fragment = document.createDocumentFragment();
  state.samples.forEach((sample, i) => {
    if (!sample.id.toLowerCase().includes(filter)) return;
    const button = node("button", undefined, "sample");
    const complete = sample.rows.every(r => state.saved[r.key]);
    button.classList.toggle("done", complete);
    button.setAttribute("aria-current", String(i === state.index));
    button.title = complete ? "Đã đánh giá đủ mô hình" : sample.id;
    button.append(node("i", "", "sample-dot"), document.createTextNode(sample.id));
    button.onclick = () => { menu(false); selectSample(i); };
    fragment.append(button);
  });
  if (!fragment.childNodes.length) fragment.append(node("p", "Không tìm thấy mã câu."));
  list.replaceChildren(fragment);
}
function refreshProgress() {
  let done = 0, total = 0;
  for (const sample of state.samples) {
    for (const row of sample.rows) { total++; if (state.saved[row.key]) done++; }
  }
  $("#progress").max = total || 1; $("#progress").value = done;
  $("#progress-text").textContent = done + " / " + total + " bản dịch";
  renderList();
}
function renderCard(row, index) {
  const card = $("#card-template").content.firstElementChild.cloneNode(true);
  const [short, name] = models.get(row.experiment_id) || ["M" + (index + 1), row.experiment_id];
  $(".model-icon", card).textContent = short;
  $("h3", card).textContent = name;
  $(".model-head", card).title = row.experiment_id + " · " + row.model_name + " · " + row.checkpoint;
  $(".output p", card).textContent = row.prediction || "(Bản dịch rỗng)";
  const author = state.reviewer;
  const draftKey = JSON.stringify([author, row.key]);
  const stored = state.saved[row.key] || [[], ""];
  const current = state.drafts.get(draftKey) || {labels: [...stored[0]], notes: stored[1]};
  const status = $(".state", card), note = $("textarea", card);
  const tags = $(".tags", card);
  function update() {
    const dirty = state.drafts.has(draftKey);
    status.textContent = dirty ? "Chưa lưu" : state.saved[row.key] ? "✓ Đã lưu" : "Chưa đánh giá";
    status.classList.toggle("saved", !dirty && Boolean(state.saved[row.key]));
    for (const button of tags.children) button.setAttribute("aria-pressed", String(current.labels.includes(button.value)));
  }
  function markDraft() { state.drafts.set(draftKey, current); update(); }
  for (const label of state.labels) {
    const tag = node("button", namedLabels.get(label) || label, "tag");
    tag.value = label; tag.title = label;
    tag.onclick = () => {
      if (current.labels.includes(label)) current.labels = current.labels.filter(k => k !== label);
      else if (label === "CORRECT") current.labels = [label];
      else current.labels = [...current.labels.filter(k => k !== "CORRECT"), label];
      markDraft();
    };
    tags.append(tag);
  }
  note.value = current.notes;
  note.oninput = () => { current.notes = note.value; markDraft(); };
  const saveButton = $(".save", card);
  saveButton.onclick = async () => {
    if (!author) {
      if (narrow.matches) menu(true);
      $("#reviewer").focus(); message("Nhập tên người gán nhãn để lưu đánh giá."); return;
    }
    if (!current.labels.length) { message("Chọn ít nhất một nhãn đánh giá."); tags.firstChild.focus(); return; }
    const labels = [...current.labels], notes = current.notes;
    saveButton.disabled = true;
    try {
      await api("save", {reviewer: author, row, labels, notes});
      if (JSON.stringify(current.labels) === JSON.stringify(labels) && current.notes === notes) state.drafts.delete(draftKey);
      if (author === state.reviewer) {
        state.saved[row.key] = [labels, notes];
        if (!card.isConnected && state.samples[state.index]?.rows.some(r => r.key === row.key)) selectSample(state.index);
        else { update(); refreshProgress(); }
      }
      message("Đã lưu đánh giá " + name + ".");
    } catch (err) { showError(err.message); }
    finally { saveButton.disabled = false; }
  };
  update();
  return card;
}
function selectSample(index) {
  const sample = state.samples[index];
  if (!sample) return;
  state.index = index;
  $("#source").textContent = sample.rows[0].source;
  $("#reference").textContent = sample.rows[0].reference;
  $("#position").textContent = (index + 1) + " / " + state.samples.length;
  $("#previous").disabled = index === 0;
  $("#next").disabled = index === state.samples.length - 1;
  $("#cards").replaceChildren(...sample.rows.map(renderCard));
  refreshProgress();
}
$("#previous").onclick = () => selectSample(state.index - 1);
$("#next").onclick = () => selectSample(state.index + 1);
$("#search").oninput = renderList;

async function setReviewer() {
  const name = $("#reviewer").value.trim();
  const version = ++userVersion;
  const previous = state.reviewer;
  state.reviewer = name;
  // A first-time reviewer may have already labelled a sentence before entering a name.
  if (!previous && name) {
    for (const [key, draft] of Array.from(state.drafts)) {
      const [owner, record] = JSON.parse(key);
      if (owner === "") { state.drafts.set(JSON.stringify([name, record]), draft); state.drafts.delete(key); }
    }
  }
  state.saved = {};
  selectSample(state.index);
  localStorage.setItem("sinobridge.reviewer", name);
  try {
    const saved = name ? await api("reviews", {reviewer: name}) : {};
    if (version === userVersion) { state.saved = {...saved, ...state.saved}; selectSample(state.index); }
  } catch (err) { showError(err.message); }
}
$("#reviewer").value = localStorage.getItem("sinobridge.reviewer") || "";
$("#reviewer").onchange = setReviewer;

async function openData(files) {
  const version = ++openVersion;
  const data = await api("open", {files, sample100: $("#sample100").checked, seed: $("#seed").value});
  if (version !== openVersion) return;
  state.files = files; state.samples = data.samples; state.labels = data.labels;
  $("#search").value = "";
  $("#queue-count").textContent = data.samples.length;
  $("#dataset-name").textContent = files.length ? files.length + " tệp · " + data.samples.length + " câu" : "Bộ mẫu minh họa";
  $("#file-hint").textContent = files.length ? files.map(f => f.name).join(" · ") : "Mỗi mô hình dùng một tệp có cùng danh sách sample_id.";
  showError(""); selectSample(0);
}
function openDialog(id) {
  menu(false);
  const dialog = $(id);
  $(".dialog-error", dialog).textContent = "";
  dialog.showModal();
}
$("#import").onclick = () => openDialog("#data-dialog");
async function applyFiles(demo) {
  const dialog = $("#data-dialog");
  const buttons = dialog.querySelectorAll(".actions button");
  buttons.forEach(b => { b.disabled = true; });
  try {
    const picked = [...$("#files").files];
    const files = demo ? [] : picked.length ? await Promise.all(picked.map(async f => ({name: f.name, text: await f.text()}))) : state.files;
    await openData(files); $("#files").value = ""; dialog.close();
  } catch (err) { $(".dialog-error", dialog).textContent = err.message; }
  finally { buttons.forEach(b => { b.disabled = false; }); }
}
$("#data-form").onsubmit = e => { e.preventDefault(); applyFiles(false); };
$("#demo").onclick = () => applyFiles(true);
$("#export").onclick = () => {
  openDialog("#export-dialog");
  $("#export-hint").textContent = state.reviewer ? "Đánh giá đã lưu của " + state.reviewer : "Nhập tên người gán nhãn để xuất các đánh giá đã lưu.";
  const downloads = $("#downloads");
  downloads.replaceChildren();
  for (const model of state.samples[0]?.rows || []) {
    const id = model.experiment_id;
    const rows = state.samples.flatMap(s => s.rows.filter(r => r.experiment_id === id && state.saved[r.key]));
    const short = models.get(id)?.[0] || id;
    const button = node("button", "Tải " + short + " · " + rows.length + " bản dịch", "primary");
    button.disabled = !rows.length;
    button.onclick = async () => {
      const format = $("#format").value;
      try {
        const data = await api("export", {reviewer: state.reviewer, rows, format});
        download("annotations_" + short + "." + format, data.text, format === "csv" ? "text/csv" : "application/x-ndjson");
      } catch (err) { $("#export-dialog .dialog-error").textContent = err.message; }
    };
    downloads.append(button);
  }
};
$("#ids").onclick = () => download("samples.jsonl", state.samples.map(s => JSON.stringify({sample_id:s.id}) + "\n").join(""), "application/x-ndjson");
Promise.all([openData([]), setReviewer()]).catch(err => showError(err.message));
