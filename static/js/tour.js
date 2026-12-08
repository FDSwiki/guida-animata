/*
  tour.js - "Percorso": the chapters, one step at a time.
  Each step moves the code on the left, the app on the right and the
  little request diagram, then explains what is happening.
*/

import { showCode } from "./codeview.js";
import { clearPick, flowHtml, onFlowPick, playFlow } from "./flow.js";
import { ensureLogin, showInApp } from "./phone.js";
import { areaChip, content, matchesArea, rangeLabel, save, store } from "./state.js";

const middle = document.getElementById("middle");

function chapterIndex(id) {
  return content.chapters.findIndex(function (chapter) { return chapter.id === id; });
}

function seenCount(chapter) {
  return (store.seen[chapter.id] || []).length;
}

function markSeen(chapter, index) {
  const seen = store.seen[chapter.id] || (store.seen[chapter.id] = []);
  if (!seen.includes(index)) seen.push(index);
}

/* --- list of chapters ------------------------------------------------------- */

function renderHome() {
  const chapters = content.chapters.filter(function (chapter) { return matchesArea(chapter.area); });
  const totalSteps = content.chapters.reduce(function (sum, c) { return sum + c.steps.length; }, 0);
  const totalSeen = content.chapters.reduce(function (sum, c) { return sum + Math.min(seenCount(c), c.steps.length); }, 0);
  middle.innerHTML = `
    <div class="middle-scroll">
      <h1 class="home-title enter">Il codice di Prestami, spiegato pezzo per pezzo</h1>
      <p class="home-lead enter">A sinistra il codice vero, a destra l'app vera. Ogni passo ti dice
        <strong>che file è, che righe sono e cosa fanno</strong>, con la frase da dire all'orale.
        Hai visto ${totalSeen} passi su ${totalSteps}.</p>
      <ol class="chapter-list">
        ${chapters.map(function (chapter, i) {
          const number = chapterIndex(chapter.id);
          const percent = Math.round(100 * Math.min(seenCount(chapter), chapter.steps.length) / chapter.steps.length);
          return `<li><button type="button" class="chapter-card area-${chapter.area}" style="--i:${i}" data-chapter="${chapter.id}">
            <span class="chapter-number">${number}</span>
            <span class="chapter-name">${chapter.title}</span>
            <span class="chapter-summary">${chapter.summary}</span>
            <span class="chapter-meta">${areaChip(chapter.area)} ${chapter.steps.length} passi
              <span class="progress"><span style="width:${percent}%"></span></span></span>
          </button></li>`;
        }).join("")}
      </ol>
    </div>`;
  middle.querySelectorAll("[data-chapter]").forEach(function (button) {
    button.addEventListener("click", function () { openChapter(button.dataset.chapter, -1); });
  });
}

/* --- one chapter ------------------------------------------------------------ */

function renderIntro(chapter) {
  const number = chapterIndex(chapter.id);
  const seen = store.seen[chapter.id] || [];
  middle.innerHTML = `
    <div class="middle-scroll enter">
      <p class="eyebrow">Capitolo ${number} ${areaChip(chapter.area)}</p>
      <h1 class="step-title">${chapter.title}</h1>
      <div class="prose">${chapter.intro}</div>
      <ol class="step-list">
        ${chapter.steps.map(function (step, i) {
          return `<li><button type="button" data-step="${i}" class="${seen.includes(i) ? "is-seen" : ""}">${step.title}</button></li>`;
        }).join("")}
      </ol>
    </div>
    <footer class="middle-foot">
      <button type="button" class="button button-small" data-home>← Capitoli</button>
      <span class="spacer"></span>
      <button type="button" class="button button-primary" data-step="0">Inizia →</button>
    </footer>`;
  bindChapterButtons(chapter);
  const first = chapter.steps.find(function (step) { return step.code; });
  if (first) showCode(first.code.file, null);
}

function renderStep(chapter, index) {
  const step = chapter.steps[index];
  const number = chapterIndex(chapter.id);
  const isLast = index === chapter.steps.length - 1;
  const next = content.chapters[number + 1];
  const percent = Math.round(100 * (index + 1) / chapter.steps.length);

  middle.innerHTML = `
    <div class="middle-scroll">
      ${step.flow ? flowHtml(Object.keys(step.nodes || {})) : ""}
      <div class="enter">
        <p class="eyebrow">Cap. ${number} · ${chapter.title} · passo ${index + 1} di ${chapter.steps.length}</p>
        <h1 class="step-title">${step.title}</h1>
        ${step.code ? `<button type="button" class="where" data-show-code>
            <span class="where-label">Dove:</span> ${step.code.file} · ${rangeLabel(step.code)}</button>` : ""}
        <div class="prose">${step.html}</div>
      </div>
    </div>
    <footer class="middle-foot">
      <button type="button" class="button button-small" data-step="${index - 1}" title="Freccia sinistra">←</button>
      <span class="counter">${index + 1}/${chapter.steps.length}</span>
      <div class="spacer progress"><span style="width:${percent}%"></span></div>
      ${isLast
        ? (next ? `<button type="button" class="button button-primary" data-next-chapter>Capitolo ${number + 1} →</button>`
                : `<button type="button" class="button button-primary" data-home>Fine ✓</button>`)
        : `<button type="button" class="button button-primary" data-step="${index + 1}" title="Freccia destra">Avanti →</button>`}
    </footer>`;
  bindChapterButtons(chapter);

  const where = middle.querySelector("[data-show-code]");
  if (where) where.addEventListener("click", function () { clearPick(middle); showCode(step.code.file, step.code); });

  // Click a circle of the flow: show the code of that part of the journey.
  onFlowPick(middle, function (node) {
    const code = step.nodes[node];
    showCode(code.file, code, { flash: true });
  });

  if (step.code) showCode(step.code.file, step.code);
  if (step.flow) requestAnimationFrame(function () { playFlow(middle, step.flow); });
  updateApp(step);

  markSeen(chapter, index);
  save();
}

let appRun = 0;

async function updateApp(step) {
  if (!step.app && !step.highlight && !step.login) return;
  const run = ++appRun;
  const changed = await ensureLogin(step.login);
  if (run !== appRun) return;  // the user already moved to another step
  await showInApp(step.app || (changed ? "/" : null), step.highlight, changed);
}

function bindChapterButtons(chapter) {
  middle.querySelectorAll("[data-step]").forEach(function (button) {
    button.addEventListener("click", function () { openChapter(chapter.id, Number(button.dataset.step)); });
  });
  middle.querySelectorAll("[data-home]").forEach(function (button) {
    button.addEventListener("click", function () { openChapter(null); });
  });
  const nextButton = middle.querySelector("[data-next-chapter]");
  if (nextButton) {
    nextButton.addEventListener("click", function () {
      openChapter(content.chapters[chapterIndex(chapter.id) + 1].id, -1);
    });
  }
}

/* --- public ----------------------------------------------------------------- */

export function openChapter(id, step) {
  store.chapter = id;
  store.step = step === undefined ? -1 : step;
  save();
  renderTour();
}

export function renderTour() {
  const index = chapterIndex(store.chapter);
  if (index < 0) {
    store.chapter = null;
    renderHome();
    return;
  }
  const chapter = content.chapters[index];
  if (store.step < 0 || store.step >= chapter.steps.length) {
    store.step = -1;
    renderIntro(chapter);
  } else {
    renderStep(chapter, store.step);
  }
}

/* Open the step that explains a given place in the code (used by the map). */
export function openStepAt(chapterId, stepIndex) {
  openChapter(chapterId, stepIndex);
}

export function tourKey(event) {
  if (store.chapter === null) return;
  const chapter = content.chapters[chapterIndex(store.chapter)];
  if (event.key === "ArrowRight") {
    if (store.step < chapter.steps.length - 1) openChapter(chapter.id, store.step + 1);
    else if (content.chapters[chapterIndex(chapter.id) + 1]) openChapter(content.chapters[chapterIndex(chapter.id) + 1].id, -1);
    event.preventDefault();
  } else if (event.key === "ArrowLeft") {
    if (store.step >= 0) openChapter(chapter.id, store.step - 1);
    event.preventDefault();
  }
}
