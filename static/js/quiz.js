/*
  quiz.js - "Interrogazione": the professor's likely questions.
  Answer out loud (in English), then reveal the answer and the code,
  and mark it as known or to review. Results are saved in the browser.
*/

import { showCode } from "./codeview.js";
import { AREA_NAMES, areaChip, content, matchesArea, rangeLabel, save, store } from "./state.js";

const middle = document.getElementById("middle");
const side = document.getElementById("side-panel");

let filter = "all";        // all | again | new
let order = null;          // shuffled list of ids, or null
let currentId = null;
let revealed = false;

function pool() {
  let list = content.questions.filter(function (q) { return matchesArea(q.area); });
  if (filter === "again") list = list.filter(function (q) { return store.quiz[q.id] === "again"; });
  if (filter === "new") list = list.filter(function (q) { return !store.quiz[q.id]; });
  if (order) {
    list = list.slice().sort(function (a, b) { return order.indexOf(a.id) - order.indexOf(b.id); });
  }
  return list;
}

function current(list) {
  return list.find(function (q) { return q.id === currentId; }) || list[0];
}

function render() {
  const list = pool();
  const question = current(list);
  const position = question ? list.indexOf(question) + 1 : 0;
  currentId = question ? question.id : null;
  const result = question ? store.quiz[question.id] : null;

  middle.innerHTML = `
    <div class="middle-scroll">
      <div class="quiz-tabs" role="group" aria-label="Quali domande">
        <button type="button" data-filter="all" aria-pressed="${filter === "all"}">Tutte</button>
        <button type="button" data-filter="new" aria-pressed="${filter === "new"}">Mai fatte</button>
        <button type="button" data-filter="again" aria-pressed="${filter === "again"}">Da ripassare</button>
        <button type="button" data-shuffle aria-pressed="${Boolean(order)}">Mescola</button>
      </div>
      ${question ? `
      <article class="quiz-card enter">
        ${result ? `<span class="stamp stamp-${result}">${result === "ok" ? "La so" : "Ripassa"}</span>` : ""}
        <p class="eyebrow">${areaChip(question.area)} domanda ${position} di ${list.length}</p>
        <h1 class="quiz-question">${question.title}</h1>
        ${revealed ? `<div class="quiz-answer prose">
            ${question.code ? `<button type="button" class="where" data-show-code>
              <span class="where-label">Dove:</span> ${question.code.file} · ${rangeLabel(question.code)}</button>` : ""}
            ${question.html}</div>
          <div class="quiz-actions">
            <button type="button" class="button button-ok" data-grade="ok">La sapevo <small>(S)</small></button>
            <button type="button" class="button button-late" data-grade="again">Da ripassare <small>(R)</small></button>
          </div>`
        : `<p class="quiz-hint">Rispondi ad alta voce, in inglese, come davanti alla prof. Di': che file è,
            che parte del codice e cosa fa. Poi controlla.</p>
          <div class="quiz-actions">
            <button type="button" class="button button-primary" data-reveal>Mostra la risposta <small>(spazio)</small></button>
            <button type="button" class="button" data-skip>Salta →</button>
          </div>`}
      </article>` : `<div class="empty-live"><strong>Nessuna domanda qui.</strong>
        ${filter === "again" ? "Non hai domande da ripassare. Ottimo." : "Cambia filtro o area."}</div>`}
    </div>`;

  if (revealed && question && question.code) showCode(question.code.file, question.code);
  renderSide();
}

function renderSide() {
  const areas = ["dati", "interfaccia", "server", "tutti"];
  side.innerHTML = `
    <h2 class="side-title">Come sto andando</h2>
    <p class="side-lead">Verde: la sai. Rosso: da ripassare. Vuoto: mai fatta.</p>
    ${areas.map(function (area) {
      const questions = content.questions.filter(function (q) { return (q.area || "tutti") === area; });
      if (!questions.length) return "";
      const known = questions.filter(function (q) { return store.quiz[q.id] === "ok"; }).length;
      return `<div class="stat area-${area}"><div class="stat-head"><span>${AREA_NAMES[area]}</span>
        <span>${known}/${questions.length}</span></div>
        <div class="progress"><span style="width:${100 * known / questions.length}%"></span></div></div>`;
    }).join("")}
    <ol class="question-list">
      ${content.questions.filter(function (q) { return matchesArea(q.area); }).map(function (q) {
        const state = store.quiz[q.id];
        return `<li><button type="button" data-jump="${q.id}"><span class="dot ${state ? "dot-" + state : ""}"></span>${q.title}</button></li>`;
      }).join("")}
    </ol>
    <button type="button" class="button button-small" data-reset-quiz>Azzera i risultati</button>`;
}

function next() {
  const list = pool();
  const index = list.findIndex(function (q) { return q.id === currentId; });
  const following = list[index + 1] || list[0];
  currentId = following ? following.id : null;
  revealed = false;
  render();
}

function grade(value) {
  store.quiz[currentId] = value;
  save();
  next();
}

function onClick(event) {
  const target = event.target.closest("button");
  if (!target) return;
  if (target.dataset.filter) { filter = target.dataset.filter; currentId = null; revealed = false; render(); }
  else if (target.hasAttribute("data-shuffle")) {
    order = order ? null : content.questions.map(function (q) { return q.id; }).sort(function () { return Math.random() - 0.5; });
    currentId = null; revealed = false; render();
  }
  else if (target.hasAttribute("data-reveal")) { revealed = true; render(); }
  else if (target.hasAttribute("data-skip")) { next(); }
  else if (target.dataset.grade) { grade(target.dataset.grade); }
  else if (target.dataset.jump) { currentId = target.dataset.jump; filter = "all"; revealed = false; render(); }
  else if (target.hasAttribute("data-show-code")) {
    const question = content.questions.find(function (q) { return q.id === currentId; });
    showCode(question.code.file, question.code);
  }
  else if (target.hasAttribute("data-reset-quiz")) { store.quiz = {}; save(); render(); }
}

export function initQuiz() {
  middle.addEventListener("click", function (event) { if (document.body.dataset.mode === "quiz") onClick(event); });
  side.addEventListener("click", function (event) { if (document.body.dataset.mode === "quiz") onClick(event); });
}

export function renderQuiz() {
  render();
}

export function quizKey(event) {
  const key = event.key.toLowerCase();
  if (key === " " && !revealed && currentId) { revealed = true; render(); event.preventDefault(); }
  else if (revealed && key === "s") grade("ok");
  else if (revealed && key === "r") grade("again");
  else if (key === "arrowright") next();
}
