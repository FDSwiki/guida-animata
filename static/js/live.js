/*
  live.js - "Dal vivo": use the app on the right and see, for every request,
  which route answered, which SQL ran (and from which line), which template
  was rendered and what came back.
*/

import { loadSource, showCode } from "./codeview.js";
import { flowHtml, playFlow } from "./flow.js";
import { escapeHtml, save, store } from "./state.js";

const middle = document.getElementById("middle");
const modeButton = document.querySelector('.mode[data-mode="live"]');

const events = [];
let lastId = 0;
let selectedId = null;
let active = false;
let unseen = 0;

/* The JavaScript file that sends each fetch() request. */
const FETCH_SOURCES = {
  add_friend: "static/js/friends.js",
  remove_friend: "static/js/friends.js",
  return_loan: "static/js/return-loan.js",
};

function sequenceOf(event) {
  return ["browser", event.kind === "fetch" ? "js" : null, "flask", "python",
    event.sql.length ? "db" : null, event.templates.length ? "jinja" : null, "browser"]
    .filter(Boolean);
}

function eventHtml(event) {
  const status = String(event.status);
  const rows = [];
  if (event.source) {
    rows.push(["Rotta", `<button type="button" class="link-code" data-code="${event.source.file}"
      data-start="${event.source.start}" data-end="${event.source.end}">${event.source.function}()</button>
      <span class="by-guide">${event.source.file}, righe ${event.source.start}–${event.source.end}</span>`]);
  } else if (event.endpoint === null) {
    rows.push(["Rotta", "nessuna: l'indirizzo non esiste (404)"]);
  }
  if (event.kind === "fetch" && FETCH_SOURCES[event.endpoint]) {
    rows.push(["Chi chiama", `<button type="button" class="link-code" data-fetch="${FETCH_SOURCES[event.endpoint]}">
      fetch() in ${FETCH_SOURCES[event.endpoint]}</button>`]);
  }
  const form = Object.entries(event.form || {});
  if (form.length) {
    rows.push(["Modulo", form.map(function ([key, value]) {
      return `<code>${escapeHtml(key)}</code>=${escapeHtml(value || "''")}`;
    }).join(", ") + (event.files.length ? ` + file ${escapeHtml(event.files.join(", "))}` : "")]);
  }
  if (event.sql.length) {
    rows.push(["SQL", event.sql.map(function (query) {
      const caller = query.caller;
      return `<button type="button" class="sql" ${caller ? `data-code="${caller.file}" data-start="${caller.line}" data-end="${caller.line}" data-flash="1"` : ""}>` +
        `${caller ? `<small>${caller.file}:${caller.line} · ${caller.function}()</small>` : ""}${escapeHtml(query.text)}</button>`;
    }).join("")]);
  }
  if (event.templates.length) {
    rows.push(["Template", event.templates.map(function (name) {
      return `<button type="button" class="link-code" data-code="templates/${name}">${name}</button>`;
    }).join(" ")]);
  }
  if (event.location) rows.push(["Redirect", `→ <code>${escapeHtml(event.location)}</code>`]);
  if (event.json) rows.push(["JSON", `<pre class="json">${escapeHtml(event.json.trim())}</pre>`]);

  return `<li class="event ${event.id === selectedId ? "is-selected" : ""}" data-id="${event.id}">
    <div class="event-head">
      <span class="method method-${event.method}">${event.method}</span>
      <span class="event-path">${escapeHtml(event.path)}</span>
      <span class="kind kind-${event.kind}">${event.kind === "fetch" ? "fetch() da JS" : "pagina"}</span>
      <span class="status status-${status[0]}">${status} · ${event.ms} ms</span>
    </div>
    ${event.by_guide ? '<p class="by-guide">mandata dalla guida (accesso automatico)</p>' : ""}
    <div class="event-rows">${rows.map(function ([label, value]) {
      return `<div class="event-row"><span>${label}</span><span>${value}</span></div>`;
    }).join("")}</div>
  </li>`;
}

function render() {
  if (!active) return;
  const list = events.slice().reverse();
  middle.innerHTML = `
    <div class="middle-scroll">
      ${flowHtml()}
      <p class="live-intro">Usa l'app nel telefono: ogni volta che il browser chiede qualcosa al
        server compare qui una scheda. Tocca una riga per vederla nel codice.</p>
      <div class="live-tools">
        <label><input type="checkbox" id="follow" ${store.follow ? "checked" : ""}> Segui: apri subito il codice</label>
        <span class="spacer"></span>
        <button type="button" class="button button-small" id="clear-events">Svuota</button>
      </div>
      ${list.length ? `<ol class="event-list">${list.map(eventHtml).join("")}</ol>`
        : `<div class="empty-live"><strong>Ancora niente.</strong>Tocca qualcosa nell'app: apri un prestito, aggiungi un amico, segna un prestito come restituito.</div>`}
    </div>`;
  middle.querySelector("#follow").addEventListener("change", function (event) {
    store.follow = event.target.checked;
    save();
  });
  middle.querySelector("#clear-events").addEventListener("click", function () {
    events.length = 0;
    render();
  });
}

async function openFetchSource(file) {
  const source = await loadSource(file);
  const lines = source.text.split("\n");
  const start = lines.findIndex(function (line) { return line.includes("fetch("); });
  showCode(file, start >= 0 ? { start: start + 1, end: Math.min(start + 4, lines.length) } : null, { flash: true });
}

function onClick(event) {
  if (!active) return;
  const card = event.target.closest(".event");
  if (card) {
    selectedId = Number(card.dataset.id);
    middle.querySelectorAll(".event").forEach(function (item) {
      item.classList.toggle("is-selected", item === card);
    });
  }
  const fetchLink = event.target.closest("[data-fetch]");
  if (fetchLink) { openFetchSource(fetchLink.dataset.fetch); return; }
  const link = event.target.closest("[data-code]");
  if (!link) return;
  const range = link.dataset.start ? { start: Number(link.dataset.start), end: Number(link.dataset.end) } : null;
  showCode(link.dataset.code, range, { flash: Boolean(link.dataset.flash) });
}

async function poll() {
  try {
    const response = await fetch("/guida/api/trace?after=" + lastId);
    const data = await response.json();
    if (data.events.length) {
      data.events.forEach(function (event) { events.push(event); lastId = event.id; });
      while (events.length > 80) events.shift();
      const newest = data.events[data.events.length - 1];
      if (active) {
        selectedId = newest.id;
        render();
        playFlow(middle, sequenceOf(newest));
        const fromUser = data.events.filter(function (e) { return !e.by_guide; });
        const shown = fromUser[fromUser.length - 1];
        if (store.follow && shown && shown.source) {
          showCode(shown.source.file, { start: shown.source.start, end: shown.source.end });
        }
      } else {
        unseen += data.events.length;
        modeButton.dataset.badge = unseen;
      }
    }
  } catch (error) {
    // The server is restarting: try again at the next tick.
  }
  setTimeout(poll, 800);
}

export function startLive() {
  middle.addEventListener("click", onClick);
  poll();
}

export function renderLive() {
  active = true;
  unseen = 0;
  delete modeButton.dataset.badge;
  render();
}

export function leaveLive() {
  active = false;
}

export function forgetEvents() {
  events.length = 0;
  if (active) render();
}
