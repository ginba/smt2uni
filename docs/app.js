// Web interface: converting files (same rules as batch.py) and the paste box.
import * as enc from "./encoding.js";
import { convertDocx, kindOf, Problem, Result, TO_UNICODE, TO_SAMBHOTA, UNICODE_FONT,
         convertToUnicode, convertToSambhota } from "./docx.js";
import { LANGUAGES, text, setLanguage, savedLanguage } from "./i18n.js";

const $ = (id) => document.getElementById(id);
const SUFFIX = { [TO_UNICODE]: "_Unicode", [TO_SAMBHOTA]: "_桑布扎" };

const state = {
  sources: [],      // [{type: "file", file}] or [{type: "dir", name, files: [{file, rel}]}]
  busy: false,
  message: [["ready", {}]],   // status bar: one or more [key, args], shown again when the language changes
  error: false,
  outputs: null,    // { url, name } of the last download
  failed: [],       // [[file name, Problem | text]]
  unmapped: new Map(),
};

const mode = () => document.querySelector("input[name=mode]:checked").value;

// ── drawing ──────────────────────────────────────────────

function say(message, error = false) {
  state.message = message;
  state.error = error;
  renderStatus();
}

function renderStatus() {
  const st = $("status");
  st.textContent = state.message.map(([k, a]) => text(k, a)).join(text("comma"));
  st.classList.toggle("error", state.error);
}

function renderTexts() {
  document.title = text("title");
  for (const el of document.querySelectorAll("[data-t]")) el.textContent = text(el.dataset.t);
  $("paste-label").textContent = text(mode() === TO_UNICODE ? "paste_samb" : "paste_uni");
  $("paste-in").dataset.placeholder = $("paste-label").textContent;
}

function renderPath() {
  const files = state.sources.flatMap((s) => (s.type === "dir" ? [] : [s.file]));
  const dirs = state.sources.filter((s) => s.type === "dir");
  let label = "";
  if (state.sources.length === 1) label = files.length ? files[0].name : `${dirs[0].name}/`;
  else if (state.sources.length > 1) label = text("selected", { n: state.sources.length });
  const path = $("path");
  path.textContent = label || text("drop_hint");
  path.title = label;
  path.classList.toggle("filled", !!label);
}

function renderResults() {
  const box = $("results");
  const list = $("result-list");
  list.replaceChildren();
  if (state.outputs) {
    const li = document.createElement("li");
    const a = document.createElement("a");
    a.href = state.outputs.url;
    a.download = state.outputs.name;
    a.textContent = state.outputs.name;
    li.append(a, "  ");
    const again = document.createElement("button");
    again.type = "button";
    again.textContent = text("download_again");
    again.onclick = () => download(state.outputs.url, state.outputs.name);
    li.append(again);
    list.append(li);
  }
  const notes = [];
  if (state.failed.length) {
    const lines = state.failed.map(([name, why]) => text("failed_item", { name, why }));  // a Problem is translated by text()
    notes.push(text("failed_list") + "\n" + lines.join("\n"));
  }
  $("notes").replaceChildren();
  for (const n of notes) $("notes").append(n);
  if (state.unmapped.size) {
    if (notes.length) $("notes").append("\n\n");
    $("notes").append(text("unmapped", { n: [...state.unmapped.values()].reduce((a, b) => a + b, 0) }) + "\n");
    const chars = document.createElement("span");
    chars.className = "chars";
    chars.textContent = mostCommon(state.unmapped, 12).map(([c, n]) => `${c}×${n}`).join("　");
    $("notes").append(chars);
  }
  box.hidden = !state.outputs && !notes.length && !state.unmapped.size;
}

/** Python Counter.most_common: highest count first; ties keep first-seen order. */
function mostCommon(map, n) {
  return [...map.entries()].sort((a, b) => b[1] - a[1]).slice(0, n);
}

function render() {
  renderTexts();
  renderPath();
  renderStatus();
  renderResults();
  for (const el of [$("file-btn"), $("dir-btn"), $("start"), ...document.querySelectorAll("input[name=mode]")]) {
    el.disabled = state.busy;
  }
}

// ── choosing files ──────────────────────────────────────────────

function pickFiles(files) {
  state.sources = [...files].map((file) => ({ type: "file", file }));
  afterPick();
}

function pickFolder(name, files) {
  state.sources = [{ type: "dir", name, files }];
  afterPick();
}

function afterPick() {
  clearOutputs();
  say([["ready", {}]]);
  render();
}

function clearOutputs() {
  if (state.outputs) URL.revokeObjectURL(state.outputs.url);
  state.outputs = null;
  state.failed = [];
  state.unmapped = new Map();
}

$("file-btn").onclick = () => $("file-input").click();
$("dir-btn").onclick = () => $("dir-input").click();
$("file-input").onchange = (e) => { if (e.target.files.length) pickFiles(e.target.files); e.target.value = ""; };
$("dir-input").onchange = (e) => {
  const files = [...e.target.files];
  if (files.length) {
    const name = files[0].webkitRelativePath.split("/")[0];
    pickFolder(name, files.map((file) => ({ file, rel: file.webkitRelativePath.split("/").slice(1).join("/") })));
  }
  e.target.value = "";
};

// Drag and drop: files or folders (folders include subfolders, as in the desktop version)
async function readDir(entry, prefix, out) {
  const reader = entry.createReader();
  for (;;) {
    const batch = await new Promise((res, rej) => reader.readEntries(res, rej));
    if (!batch.length) break;
    for (const e of batch) {
      if (e.isFile) out.push({ file: await new Promise((res, rej) => e.file(res, rej)), rel: prefix + e.name });
      else if (e.isDirectory) await readDir(e, `${prefix}${e.name}/`, out);
    }
  }
}

let dragDepth = 0;
window.addEventListener("dragenter", (e) => { e.preventDefault(); if (!state.busy) { dragDepth++; $("drop-hint").hidden = false; } });
window.addEventListener("dragleave", () => { dragDepth = Math.max(0, dragDepth - 1); if (!dragDepth) $("drop-hint").hidden = true; });
window.addEventListener("dragover", (e) => e.preventDefault());
window.addEventListener("drop", async (e) => {
  if (e.target.closest && e.target.closest("#paste-in")) { dragDepth = 0; $("drop-hint").hidden = true; return; }
  e.preventDefault();
  dragDepth = 0;
  $("drop-hint").hidden = true;
  if (state.busy) return;
  const entries = [...(e.dataTransfer.items || [])].map((it) => it.webkitGetAsEntry && it.webkitGetAsEntry()).filter(Boolean);
  if (!entries.length) { pickFiles(e.dataTransfer.files); return; }
  const sources = [];
  for (const entry of entries) {
    if (entry.isFile) sources.push({ type: "file", file: await new Promise((res, rej) => entry.file(res, rej)) });
    else if (entry.isDirectory) {
      const files = [];
      await readDir(entry, "", files);
      sources.push({ type: "dir", name: entry.name, files });
    }
  }
  state.sources = sources;
  afterPick();
});

// ── converting (batch.py collect / convert_all) ──────────────────────

const isWord = (name) => /\.docx?$/i.test(name) && !name.startsWith("~$") && !name.startsWith(".");
const stemOf = (name) => name.replace(/\.[^.]*$/, "");

/** Returns [{file, path in the zip or download name}]. */
function collect(m) {
  const suffix = SUFFIX[m];
  const jobs = [];
  for (const s of state.sources) {
    if (s.type === "dir") {
      const files = s.files.filter((f) => isWord(f.file.name)).sort((a, b) => (a.rel < b.rel ? -1 : a.rel > b.rel ? 1 : 0));
      for (const { file, rel } of files) {
        const dir = rel.split("/").slice(0, -1).join("/");
        jobs.push({ file, folder: [s.name + suffix, dir].filter(Boolean).join("/"), stem: stemOf(file.name) });
      }
    } else if (!isWord(s.file.name)) {
      throw new Problem("not_word_name", { name: s.file.name });
    } else {
      jobs.push({ file: s.file, folder: "", stem: stemOf(s.file.name) + suffix });
    }
  }
  return jobs;
}

/** Python _free_name: never overwrite; add " (2)" etc. */
function freeName(used, folder, stem) {
  let n = 2, name = `${stem}.docx`;
  const full = (x) => (folder ? `${folder}/${x}` : x);
  while (used.has(full(name))) name = `${stem} (${n++}).docx`;
  used.add(full(name));
  return full(name);
}

function download(url, name) {
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  document.body.append(a);
  a.click();
  a.remove();
}

async function start() {
  if (state.busy) return;
  const m = mode();
  let jobs;
  try {
    if (!state.sources.length) throw new Problem("need_path");
    jobs = collect(m);
    if (!jobs.length) throw new Problem("no_files");
  } catch (e) {
    if (e instanceof Problem) { say([[e.key, e.args]], true); return; }
    throw e;
  }
  clearOutputs();
  state.busy = true;
  $("bar").value = 0;
  render();

  const done = [], skipped = [], outputs = [];
  const used = new Set();
  for (let n = 0; n < jobs.length; n++) {
    const { file, folder, stem } = jobs[n];
    const label = { n: n + 1, total: jobs.length, name: file.name };
    say([["converting", label]]);
    $("bar").value = (n / jobs.length) * 100;
    try {
      const bytes = new Uint8Array(await file.arrayBuffer());
      if (kindOf(bytes, file.name) === "doc") throw new Problem("doc_web");
      const { result, output } = await convertDocx(bytes, m,
        (f) => { $("bar").value = ((n + f) / jobs.length) * 100; });
      if (output) {
        done.push(file);
        outputs.push({ path: freeName(used, folder, stem), data: output });
        for (const [k, v] of result.unmapped) state.unmapped.set(k, (state.unmapped.get(k) || 0) + v);
      } else {
        skipped.push(file);
      }
    } catch (e) {
      console.error(file.name, e);
      state.failed.push([file.name, e instanceof Problem ? e : String(e.message || e)]);
    }
    await new Promise((r) => setTimeout(r, 0));
  }

  // One file chosen on its own → download the docx; several files or a folder → one zip
  const single = state.sources.length === 1 && state.sources[0].type === "file";
  if (outputs.length) {
    let blob, name;
    if (single) {
      name = outputs[0].path;
      blob = new Blob([outputs[0].data], { type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document" });
    } else {
      const zip = new JSZip();
      for (const o of outputs) zip.file(o.path, o.data);
      blob = await zip.generateAsync({ type: "blob", compression: "DEFLATE" });
      const dirs = state.sources.filter((s) => s.type === "dir");
      name = (state.sources.length === 1 && dirs.length ? dirs[0].name : "smt2uni") + SUFFIX[m] + ".zip";
    }
    state.outputs = { url: URL.createObjectURL(blob), name };
    download(state.outputs.url, name);
  }

  state.busy = false;
  $("bar").value = 100;
  const parts = [["done", { n: done.length }]];
  if (skipped.length) parts.push(["skipped", { n: skipped.length }]);
  if (state.failed.length) parts.push(["failed", { n: state.failed.length }]);
  say(parts, state.failed.length > 0);
  render();
}

$("start").onclick = () => start();

// ── paste box ──────────────────────────────────────────────
// Pasted text is split into segments [{text, font}]; each segment is treated as one Word run and
// converted with the same code as documents.

const NEWLINE = { nodeType: -1 };   // marks a line break (a non-text element in a run)
const BLOCK = /^(P|DIV|LI|H[1-6]|TR|BLOCKQUOTE|PRE|TABLE|UL|OL)$/;

/** Read segments from a DOM tree; fontOf(el) gives the font in effect. */
function segmentsFrom(root, fontOf) {
  const segs = [];
  const push = (t, font) => {
    const last = segs[segs.length - 1];
    if (last && last.font === font) last.text += t;
    else segs.push({ text: t, font });
  };
  const walk = (node) => {
    for (const c of node.childNodes) {
      if (c.nodeType === 3) {
        if (c.textContent) push(c.textContent.replace(/\r\n?/g, "\n"), fontOf(c.parentElement));
      } else if (c.nodeType === 1) {
        if (c.tagName === "BR") { push("\n", null); continue; }
        if (c.tagName === "STYLE" || c.tagName === "SCRIPT" || c.tagName === "HEAD") continue;
        const block = BLOCK.test(c.tagName);
        if (block && segs.length && !segs[segs.length - 1].text.endsWith("\n")) push("\n", null);
        walk(c);
        if (block && segs.length && !segs[segs.length - 1].text.endsWith("\n")) push("\n", null);
      }
    }
  };
  walk(root);
  return segs;
}

/** Word's copied HTML: find each text's font via the computed style in a hidden, script-less frame. */
async function segmentsFromHtml(html) {
  const frame = document.createElement("iframe");
  frame.setAttribute("sandbox", "allow-same-origin");   // no scripts run
  frame.style.cssText = "position:absolute;width:10px;height:10px;left:-9999px;visibility:hidden";
  document.body.append(frame);
  try {
    await new Promise((res) => { frame.onload = res; frame.srcdoc = html; });
    const doc = frame.contentDocument;
    const win = frame.contentWindow;
    const fontOf = (el) => {
      if (!el) return null;
      const f = win.getComputedStyle(el).fontFamily.split(",")[0].trim().replace(/^["']|["']$/g, "");
      return f || null;
    };
    const segs = segmentsFrom(doc.body, fontOf);
    while (segs.length && /^\n+$/.test(segs[segs.length - 1].text)) segs.pop();
    return segs;
  } finally {
    frame.remove();
  }
}

function escapeHtml(s) {
  return s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
}

/** Show segments in a box: spans carry the font (data-font, and font-family for when it is installed). */
function showSegments(box, segs) {
  box.replaceChildren();
  for (const { text: t, font } of segs) {
    const parts = t.split("\n");
    parts.forEach((p, i) => {
      if (i) box.append(document.createElement("br"));
      if (!p) return;
      if (font) {
        const span = document.createElement("span");
        span.dataset.font = font;
        span.style.fontFamily = `"${font}", var(--tibetan)`;
        span.textContent = p;
        box.append(span);
      } else {
        box.append(p);
      }
    });
  }
}

function convertSegments(segs, m) {
  const runs = [], items = [];
  for (const { text: t, font } of segs) {
    const idx = runs.length;
    runs.push([null, null, { ascii: font, hAnsi: font, eastAsia: font }]);
    for (const ch of t) items.push(ch === "\n" ? [idx, null, NEWLINE] : [idx, ch, "t"]);
  }
  const result = new Result();
  const out = items.length ? (m === TO_UNICODE ? convertToUnicode : convertToSambhota)(runs, items, result) : null;
  const pieces = (out || items.map(([i, ch, tag]) => [i, ch, null, tag])).map(([i, t, font]) => ({
    text: t === null ? "\n" : Array.isArray(t) ? t[1] : t,
    font: font || segs[i].font,
  }));
  // join neighbours with the same font, so the copied HTML stays small
  const joined = [];
  for (const piece of pieces) {
    const last = joined[joined.length - 1];
    if (last && last.font === piece.font && piece.text !== "\n" && !last.text.endsWith("\n")) last.text += piece.text;
    else joined.push({ ...piece });
  }
  return { pieces: joined, result, converted: !!out };
}

let pasteResult = null;

function updatePaste() {
  const m = mode();
  const segs = segmentsFrom($("paste-in"), (el) => el.closest("[data-font]")?.dataset.font || null);
  while (segs.length && /^\n+$/.test(segs[segs.length - 1].text)) segs.pop();
  const msg = [];
  if (!segs.length) {
    $("paste-out").replaceChildren();
    pasteResult = null;
    $("paste-msg").textContent = "";
    return;
  }
  const { pieces, result } = convertSegments(segs, m);
  pasteResult = { pieces, mode: m };
  showSegments($("paste-out"), pieces);
  if (m === TO_UNICODE && !segs.some((s) => enc.fontGroup(s.font))) msg.push(text("no_samb_font"));
  if (m === TO_SAMBHOTA && result.converted) msg.push(text("paste_font_note"));
  if (result.unmapped.size) {
    msg.push(text("unmapped", { n: [...result.unmapped.values()].reduce((a, b) => a + b, 0) }) + " " +
      mostCommon(result.unmapped, 12).map(([c, n]) => `${c}×${n}`).join("　"));
  }
  $("paste-msg").textContent = msg.join("\n");
}

$("paste-in").addEventListener("paste", async (e) => {
  e.preventDefault();
  const html = e.clipboardData.getData("text/html");
  const plain = e.clipboardData.getData("text/plain");
  const segs = html ? await segmentsFromHtml(html) : [{ text: plain.replace(/\r\n?/g, "\n"), font: null }];
  // In the Unicode → Sambhota direction the source font doesn't matter; keep it anyway so the box looks like the original
  showSegments($("paste-in"), segs);
  updatePaste();
});
$("paste-in").addEventListener("input", updatePaste);

$("copy").onclick = async () => {
  if (!pasteResult) return;
  const plain = pasteResult.pieces.map((p) => p.text).join("");
  const html = pasteResult.pieces.map(({ text: t, font }) => {
    const body = escapeHtml(t).replace(/\n/g, "<br>");
    const f = font || (pasteResult.mode === TO_UNICODE ? UNICODE_FONT : null);
    return f ? `<span style="font-family:'${escapeHtml(f)}'">${body}</span>` : body;
  }).join("");
  try {
    await navigator.clipboard.write([new ClipboardItem({
      "text/html": new Blob([html], { type: "text/html" }),
      "text/plain": new Blob([plain], { type: "text/plain" }),
    })]);
    $("paste-msg").textContent = text("copied");
  } catch {
    $("paste-msg").textContent = text("copy_failed");
  }
};

// ── language, direction, startup ─────────────────────────────────────

const langSelect = $("lang");
for (const [code, name] of Object.entries(LANGUAGES)) langSelect.add(new Option(name, code));
langSelect.onchange = () => { setLanguage(langSelect.value); render(); updatePaste(); };
for (const r of document.querySelectorAll("input[name=mode]")) r.onchange = () => { renderTexts(); updatePaste(); };
document.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.target.closest("#paste-in, button, select, a")) start();
});

enc.loadTable(await (await fetch("table.tsv")).text());   // same mapping table as the Python version
const code = savedLanguage();
setLanguage(code);
langSelect.value = code;
render();
