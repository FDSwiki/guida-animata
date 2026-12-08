/*
  state.js - what the guide remembers between visits (in localStorage):
  the open mode and chapter, the steps already seen, the quiz results.
*/

const KEY = "prestami-guida-v1";

const defaults = {
  mode: "tour",
  area: "tutte",
  chapter: null,      // id of the open chapter, null = list of chapters
  step: -1,           // -1 = chapter introduction
  seen: {},           // { chapterId: [step indexes] }
  quiz: {},           // { questionId: "ok" | "again" }
  focus: true,
  follow: true,
};

function load() {
  try {
    return Object.assign({}, defaults, JSON.parse(localStorage.getItem(KEY)) || {});
  } catch (error) {
    return Object.assign({}, defaults);
  }
}

export const store = load();

export function save() {
  localStorage.setItem(KEY, JSON.stringify(store));
}

/* Data loaded from the server once: chapters, questions, topics, files. */
export const content = { chapters: [], questions: [], topics: [], files: [], demo: null };

export function matchesArea(area) {
  return store.area === "tutte" || !area || area === "tutti" || area === store.area;
}

export const AREA_NAMES = {
  dati: "Dati e database",
  interfaccia: "Interfaccia",
  server: "Server e logica",
  tutti: "Tutto il gruppo",
};

export function areaChip(area) {
  const name = AREA_NAMES[area || "tutti"] || area;
  return `<span class="area-chip area-${area || "tutti"}">${name}</span>`;
}

export function toast(message, isError) {
  const element = document.getElementById("toast");
  element.textContent = message;
  element.classList.toggle("is-error", Boolean(isError));
  element.hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(function () { element.hidden = true; }, 2600);
}

export function escapeHtml(text) {
  return String(text).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

export function rangeLabel(code) {
  if (!code) return "";
  return code.start === code.end ? `riga ${code.start}` : `righe ${code.start}–${code.end}`;
}
