/*
  main.js - starts the guide: loads the content, connects the panels and
  switches between the four modes (Percorso, Dal vivo, Mappa, Interrogazione).
*/

import { initCodeView } from "./codeview.js";
import { forgetEvents, leaveLive, renderLive, startLive } from "./live.js";
import { initMap, renderMap } from "./mapview.js";
import { initPhone, reloadApp } from "./phone.js";
import { initQuiz, quizKey, renderQuiz } from "./quiz.js";
import { content, escapeHtml, save, store, toast } from "./state.js";
import { openChapter, renderTour, tourKey } from "./tour.js";

const middle = document.getElementById("middle");
const phoneArea = document.getElementById("phone-area");
const sidePanel = document.getElementById("side-panel");
const modeButtons = document.querySelectorAll(".mode[data-mode]");

const MODES = {
  tour: { render: renderTour, phone: true },
  live: { render: renderLive, phone: true },
  map: { render: renderMap, phone: false },
  quiz: { render: renderQuiz, phone: false },
};

function setMode(mode) {
  if (!MODES[mode]) mode = "tour";
  if (store.mode === "live" && mode !== "live") leaveLive();
  store.mode = mode;
  save();
  document.body.dataset.mode = mode;
  modeButtons.forEach(function (button) {
    button.setAttribute("aria-pressed", button.dataset.mode === mode ? "true" : "false");
  });
  // The phone stays loaded (it is only hidden), so the app keeps its page.
  phoneArea.hidden = !MODES[mode].phone;
  sidePanel.hidden = MODES[mode].phone;
  MODES[mode].render();
}

function rerender() {
  MODES[store.mode].render();
}

async function loadContent() {
  const response = await fetch("/guida/api/content");
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Content not available");
  Object.assign(content, data);
}

function bindTopbar() {
  modeButtons.forEach(function (button) {
    button.addEventListener("click", function () { setMode(button.dataset.mode); });
  });

  const area = document.getElementById("area-filter");
  area.value = store.area;
  area.addEventListener("change", function () {
    store.area = area.value;
    save();
    rerender();
  });

  document.querySelector("[data-go-home]").addEventListener("click", function (event) {
    event.preventDefault();
    setMode("tour");
    openChapter(null);
  });

  document.getElementById("reset-data").addEventListener("click", async function () {
    await fetch("/guida/api/reset", { method: "POST" });
    forgetEvents();
    reloadApp();
    toast("Dati di esempio ricreati: tutto come la prima volta.");
  });

  document.getElementById("toggle-phone").addEventListener("click", function () {
    document.body.classList.toggle("show-phone");
  });
}

function bindKeys() {
  document.addEventListener("keydown", function (event) {
    if (event.target.closest("input, textarea, select") || event.metaKey || event.ctrlKey || event.altKey) return;
    if (["1", "2", "3", "4"].includes(event.key)) {
      setMode(["tour", "live", "map", "quiz"][Number(event.key) - 1]);
      return;
    }
    if (store.mode === "tour") tourKey(event);
    if (store.mode === "quiz") quizKey(event);
  });
}

async function start() {
  initCodeView();
  bindTopbar();
  bindKeys();
  try {
    await loadContent();
  } catch (error) {
    middle.innerHTML = `<div class="middle-scroll"><h1 class="home-title">La guida non si è caricata</h1>
      <p class="home-lead">${escapeHtml(error.message)}</p>
      <p>Controlla il terminale dove hai lanciato <code>python guida.py</code>.</p></div>`;
    return;
  }
  initPhone();
  initMap();
  initQuiz();
  startLive();
  setMode(store.mode);
}

start();
