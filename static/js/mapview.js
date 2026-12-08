/*
  mapview.js - "Mappa del codice": every file of the project with the
  pieces the guide explains, in line order. It answers the exam question
  "where is X?" in one glance. On the right: the course topics.
*/

import { groupFiles, showCode } from "./codeview.js";
import { areaChip, content, escapeHtml, matchesArea, rangeLabel } from "./state.js";
import { openStepAt } from "./tour.js";

const middle = document.getElementById("middle");
const side = document.getElementById("side-panel");

let query = "";

function plain(html) {
  return html.replace(/<[^>]+>/g, "");
}

/* All the places the guide talks about, grouped by file. */
function entriesByFile() {
  const byFile = {};
  content.chapters.forEach(function (chapter, chapterNumber) {
    chapter.steps.forEach(function (step, stepIndex) {
      if (!step.code || !matchesArea(chapter.area)) return;
      (byFile[step.code.file] = byFile[step.code.file] || []).push({
        code: step.code, title: plain(step.title), area: chapter.area,
        where: `Cap. ${chapterNumber} · ${chapter.title}`, chapter: chapter.id, step: stepIndex,
      });
    });
  });
  Object.values(byFile).forEach(function (list) {
    list.sort(function (a, b) { return a.code.start - b.code.start || a.code.end - b.code.end; });
  });
  return byFile;
}

function renderList() {
  const byFile = entriesByFile();
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  const matches = function (file, entry) {
    const text = (file + " " + entry.title + " " + entry.where).toLowerCase();
    return words.every(function (word) { return text.includes(word); });
  };
  const list = middle.querySelector("#map-list");
  list.innerHTML = groupFiles(content.files).map(function ([group, files]) {
    const blocks = files.map(function (file) {
      const entries = (byFile[file] || []).filter(function (entry) { return matches(file, entry); });
      if (!entries.length && words.length) return "";
      return `<div class="map-file">
        <button type="button" data-file="${escapeHtml(file)}">${escapeHtml(file)}
          <span>${entries.length ? entries.length + " spiegazioni" : "da sfogliare"}</span></button>
        ${entries.length ? `<ul class="map-entries">${entries.map(function (entry) {
          return `<li><button type="button" data-file="${escapeHtml(file)}" data-start="${entry.code.start}"
            data-end="${entry.code.end}" data-chapter="${entry.chapter}" data-step="${entry.step}"
            title="${escapeHtml(entry.where)} (doppio clic: apri il passo)">
            <span class="map-lines">${rangeLabel(entry.code)}</span><span>${escapeHtml(entry.title)}</span></button></li>`;
        }).join("")}</ul>` : ""}
      </div>`;
    }).join("");
    return blocks.trim() ? `<section class="map-group"><h3>${group}</h3>${blocks}</section>` : "";
  }).join("") || '<p class="empty-live">Nessun risultato.</p>';
}

function renderTopics() {
  side.innerHTML = `
    <h2 class="side-title">Argomenti del corso</h2>
    <p class="side-lead">Per ogni argomento d'esame: dove lo usiamo nel codice e dove sta nelle slide.</p>
    ${content.topics.map(function (topic) {
      const missing = (topic.slide || "").toLowerCase().startsWith("non");
      return `<div class="topic">
        <p class="topic-name">${topic.title}</p>
        <div class="prose">${topic.html}</div>
        ${topic.code ? `<button type="button" class="link-code" data-file="${topic.code.file}"
          data-start="${topic.code.start}" data-end="${topic.code.end}">${topic.code.file} · ${rangeLabel(topic.code)}</button>` : ""}
        ${topic.slide ? `<br><span class="slide-ref ${missing ? "is-missing" : ""}">Slide: ${escapeHtml(topic.slide)}</span>` : ""}
      </div>`;
    }).join("")}`;
}

function onClick(event) {
  const button = event.target.closest("[data-file]");
  if (!button) return;
  const range = button.dataset.start ? { start: Number(button.dataset.start), end: Number(button.dataset.end) } : null;
  showCode(button.dataset.file, range);
}

function onDoubleClick(event) {
  const button = event.target.closest("[data-chapter]");
  if (!button) return;
  document.querySelector('.mode[data-mode="tour"]').click();
  openStepAt(button.dataset.chapter, Number(button.dataset.step));
}

export function renderMap() {
  middle.innerHTML = `
    <div class="middle-scroll">
      <h1 class="home-title">Mappa del codice</h1>
      <p class="home-lead">Ogni file con i pezzi spiegati nella guida, in ordine di riga.
        Clic: mostra il codice. Doppio clic: apri la spiegazione.</p>
      <input type="search" class="search" id="map-search" placeholder="Cerca: login, JOIN, fetch, grid…" value="${escapeHtml(query)}">
      <div id="map-list"></div>
    </div>`;
  middle.querySelector("#map-search").addEventListener("input", function (event) {
    query = event.target.value;
    renderList();
  });
  renderList();
  renderTopics();
}

export function initMap() {
  middle.addEventListener("click", function (event) {
    if (document.body.dataset.mode === "map") onClick(event);
  });
  middle.addEventListener("dblclick", function (event) {
    if (document.body.dataset.mode === "map") onDoubleClick(event);
  });
  side.addEventListener("click", function (event) {
    if (document.body.dataset.mode === "map") onClick(event);
  });
}

export { areaChip };
