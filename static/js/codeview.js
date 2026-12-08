/*
  codeview.js - the left panel: a whole file of the project, highlighted,
  with the lines of the current explanation marked.
*/

import { highlight } from "./highlight.js";
import { content, escapeHtml, rangeLabel, save, store } from "./state.js";

const body = document.getElementById("code-body");
const pathLabel = document.getElementById("file-path");
const rangeChip = document.getElementById("code-range");
const fileButton = document.getElementById("file-button");
const fileMenu = document.getElementById("file-menu");
const focusToggle = document.getElementById("focus-toggle");

const cache = new Map();
let currentFile = null;
let showToken = 0;

export async function loadSource(path) {
  if (!cache.has(path)) {
    const response = await fetch("/guida/api/source?path=" + encodeURIComponent(path));
    if (!response.ok) throw new Error("File not found: " + path);
    cache.set(path, await response.json());
  }
  return cache.get(path);
}

function render(source) {
  const lines = highlight(source.text, source.language);
  body.innerHTML = lines.map(function (html, index) {
    return `<div class="line" data-n="${index + 1}"><span class="line-number">${index + 1}</span>` +
      `<span class="line-text">${html || " "}</span></div>`;
  }).join("");
  currentFile = source.path;
  pathLabel.textContent = source.path;
}

/*
  Show a file. range = { start, end, marks } (1-based), or null for no range.
  options.flash: briefly light up the range (used by the live mode).
*/
export async function showCode(file, range, options) {
  options = options || {};
  const token = ++showToken;
  let source;
  try {
    source = await loadSource(file);
  } catch (error) {
    body.innerHTML = `<p class="code-empty">${escapeHtml(error.message)}</p>`;
    return;
  }
  if (token !== showToken) return;   // a newer request arrived meanwhile

  const fileChanged = file !== currentFile;
  if (fileChanged) render(source);

  const lines = body.children;
  body.querySelectorAll(".in-range, .is-mark, .is-flash").forEach(function (line) {
    line.classList.remove("in-range", "is-mark", "is-flash");
  });
  void body.offsetWidth;   // restart the CSS animations

  body.classList.toggle("has-range", Boolean(range));
  body.classList.toggle("is-focus", store.focus);
  rangeChip.textContent = range ? rangeLabel(range) : "";

  if (!range) {
    if (fileChanged) body.scrollTop = 0;
    return;
  }

  for (let n = range.start; n <= range.end && n <= lines.length; n++) {
    const line = lines[n - 1];
    line.classList.add("in-range");
    line.style.setProperty("--i", Math.min(n - range.start, 40));
    if (options.flash) line.classList.add("is-flash");
  }
  (range.marks || []).forEach(function (n) {
    if (lines[n - 1]) lines[n - 1].classList.add("is-mark");
  });

  const first = lines[range.start - 1];
  if (first) {
    const rangeHeight = (range.end - range.start + 1) * first.offsetHeight;
    const room = body.clientHeight;
    const offset = rangeHeight < room * 0.7 ? (room - rangeHeight) * 0.35 : 24;
    body.scrollTo({ top: Math.max(0, first.offsetTop - offset), behavior: fileChanged ? "auto" : "smooth" });
  }
}

/* --- the file menu ---------------------------------------------------------- */

const GROUPS = [
  ["Python (server e logica)", function (f) { return f.endsWith(".py") && !f.startsWith("tests/"); }],
  ["Database", function (f) { return f.endsWith(".sql"); }],
  ["Template HTML (Jinja)", function (f) { return f.startsWith("templates/"); }],
  ["JavaScript", function (f) { return f.endsWith(".js"); }],
  ["CSS", function (f) { return f.endsWith(".css"); }],
  ["Test", function (f) { return f.startsWith("tests/"); }],
  ["Documenti", function () { return true; }],
];

export function groupFiles(files) {
  const left = files.slice();
  return GROUPS.map(function ([name, test]) {
    const inGroup = left.filter(test);
    inGroup.forEach(function (f) { left.splice(left.indexOf(f), 1); });
    return [name, inGroup];
  }).filter(function ([, list]) { return list.length; });
}

function openMenu() {
  fileMenu.innerHTML = groupFiles(content.files).map(function ([name, files]) {
    return `<h3>${name}</h3>` + files.map(function (f) {
      return `<button type="button" role="option" data-file="${escapeHtml(f)}"` +
        `${f === currentFile ? ' class="is-current"' : ""}>${escapeHtml(f)}</button>`;
    }).join("");
  }).join("");
  fileMenu.hidden = false;
  fileButton.setAttribute("aria-expanded", "true");
}

function closeMenu() {
  fileMenu.hidden = true;
  fileButton.setAttribute("aria-expanded", "false");
}

export function initCodeView() {
  focusToggle.checked = store.focus;
  focusToggle.addEventListener("change", function () {
    store.focus = focusToggle.checked;
    body.classList.toggle("is-focus", store.focus);
    save();
  });
  fileButton.addEventListener("click", function () {
    if (fileMenu.hidden) openMenu(); else closeMenu();
  });
  fileMenu.addEventListener("click", function (event) {
    const button = event.target.closest("button[data-file]");
    if (!button) return;
    closeMenu();
    showCode(button.dataset.file, null);
  });
  document.addEventListener("click", function (event) {
    if (!fileMenu.hidden && !event.target.closest("#file-menu, #file-button")) closeMenu();
  });
  body.innerHTML = '<p class="code-empty">Qui compare il codice vero del progetto.</p>';
}
