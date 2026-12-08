/*
  phone.js - the right panel: the REAL Prestami app inside a phone frame.

  The app runs on the same address as the guide, so the guide can look
  inside its page: it opens the right screen for each step, logs in as a
  demo user when needed and puts a spotlight on the element it explains.
*/

import { content } from "./state.js";

const frame = document.getElementById("app-frame");
const phone = document.getElementById("phone");
const area = document.getElementById("phone-area");
const fit = document.getElementById("phone-fit");
const urlLabel = document.getElementById("phone-url");
const userLabel = document.getElementById("phone-user");

const PHONE_HEIGHT = 860;

let pendingHighlight = null;
let loadWaiters = [];
// The page the phone is loading right now (null when nothing is loading).
let targetPath = null;

const SPOTLIGHT_CSS = `
  .guida-hl {
    position: relative;
    z-index: 50;
    outline: 3px solid #ffd666 !important;
    outline-offset: 4px;
    border-radius: 10px;
    animation: guida-spot 3s ease forwards, guida-pulse 1.1s ease-in-out 3;
  }
  @keyframes guida-spot {
    0%, 55% { box-shadow: 0 0 0 9999px rgba(20, 12, 6, 0.5); }
    100% { box-shadow: 0 0 0 9999px rgba(20, 12, 6, 0); }
  }
  @keyframes guida-pulse { 50% { outline-color: #b3261e; outline-offset: 9px; } }
`;

/* The phone is as big as the available HEIGHT allows (never wider than
   the real size). The width follows from it and never feeds back: the size
   only changes when the window is resized, not when the page changes. */
function fitPhone() {
  const scale = Math.max(0.45, Math.min(1, fit.clientHeight / PHONE_HEIGHT)).toFixed(3);
  if (area.style.getPropertyValue("--phone-scale") !== scale) {
    area.style.setProperty("--phone-scale", scale);
  }
}

function currentPath() {
  try {
    const where = frame.contentWindow.location;
    return where.pathname + where.search;
  } catch (error) {
    return "";
  }
}

function onLoad() {
  targetPath = null;
  phone.classList.remove("is-loading");
  const path = currentPath();
  urlLabel.textContent = path || "/";
  applyHighlight();
  refreshUser();
  loadWaiters.forEach(function (resolve) { resolve(); });
  loadWaiters = [];
}

function waitForLoad() {
  return new Promise(function (resolve) {
    loadWaiters.push(resolve);
    setTimeout(resolve, 4000);   // never wait forever
  });
}

function applyHighlight() {
  let doc;
  try { doc = frame.contentDocument; } catch (error) { return; }
  if (!doc || !doc.body) return;
  doc.querySelectorAll(".guida-hl").forEach(function (element) { element.classList.remove("guida-hl"); });
  if (!pendingHighlight) return;
  if (!doc.getElementById("guida-style")) {
    const style = doc.createElement("style");
    style.id = "guida-style";
    style.textContent = SPOTLIGHT_CSS;
    doc.head.appendChild(style);
    doc.addEventListener("click", function () {
      doc.querySelectorAll(".guida-hl").forEach(function (element) { element.classList.remove("guida-hl"); });
    }, true);
  }
  const element = doc.querySelector(pendingHighlight);
  if (element) {
    element.scrollIntoView({ block: "center", behavior: "smooth" });
    void element.offsetWidth;
    element.classList.add("guida-hl");
  }
}

export async function whoami() {
  const response = await fetch("/guida/api/whoami");
  return (await response.json()).username;
}

export async function refreshUser() {
  const username = await whoami();
  userLabel.textContent = username ? "dentro come " + username : "";
  return username;
}

/* login: "fede" (or another demo user) = log in; "none" = log out. Returns true if it changed. */
export async function ensureLogin(login) {
  if (!login) return false;
  const current = await whoami();
  if (login === "none") {
    if (!current) return false;
    await fetch("/logout", { method: "POST", headers: { "X-Guida": "1" } });
    return true;
  }
  if (current === login) return false;
  await fetch("/login", {
    method: "POST",
    headers: { "X-Guida": "1" },
    body: new URLSearchParams({ username: login, password: content.demo.password }),
  });
  return true;
}

/* Open a screen of the app (if given) and highlight an element (if given). */
export async function showInApp(path, selector, force) {
  pendingHighlight = selector || null;
  // Compare with the page being loaded, if any: otherwise a quick back-and-forth
  // between steps would leave the phone on the wrong page.
  const shownOrComing = targetPath !== null ? targetPath : currentPath();
  if (path && (force || path !== shownOrComing)) {
    phone.classList.add("is-loading");
    const loaded = waitForLoad();
    targetPath = path;
    frame.contentWindow.location.href = path;
    await loaded;
  } else if (force) {
    reloadApp();
  } else {
    applyHighlight();
  }
}

export function reloadApp() {
  phone.classList.add("is-loading");
  frame.contentWindow.location.reload();
}

export function initPhone() {
  new ResizeObserver(fitPhone).observe(fit);
  window.addEventListener("resize", fitPhone);
  fitPhone();
  frame.addEventListener("load", onLoad);
  frame.src = "/";
  document.getElementById("phone-back").addEventListener("click", function () {
    frame.contentWindow.history.back();
  });
  document.getElementById("phone-reload").addEventListener("click", reloadApp);
}
