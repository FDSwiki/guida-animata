/*
  flow.js - the little diagram "browser → JavaScript → Flask → Python →
  SQLite → Jinja": a red dot travels along the path a request takes, and
  each circle turns yellow the moment the dot reaches it.

  Every circle is a button: clicking it shows the code that does that part
  of the job (the page decides which code, see onFlowPick).
*/

const NODES = [
  ["browser", "Browser", "WWW"],
  ["js", "JavaScript", "JS"],
  ["flask", "Flask", "F"],
  ["python", "Python", "Py"],
  ["db", "SQLite", "DB"],
  ["jinja", "Jinja", "{ }"],
];

const HOP = 480;    // ms to travel from one circle to the next
const PAUSE = 220;  // ms the dot rests on each circle

/* Horizontal centre of a circle, as a percentage of the lane (6 equal columns). */
function centre(key) {
  const index = NODES.findIndex(function ([name]) { return name === key; });
  return `${((index + 0.5) / NODES.length) * 100}%`;
}

function wait(ms) {
  return new Promise(function (resolve) { setTimeout(resolve, ms); });
}

/* clickable: the circles that have code to show (the others are disabled). */
export function flowHtml(clickable = []) {
  const buttons = NODES.map(function ([key, name, short]) {
    const can = clickable.includes(key);
    return `<button type="button" class="flow-node" data-node="${key}" ${can ? "" : "disabled"}
      title="${can ? `${name}: mostra il codice` : name}">
      <span class="flow-dot">${short}</span><span class="flow-name">${name}</span></button>`;
  }).join("");
  return `<div class="flow">
      <div class="flow-lane" aria-hidden="true"><span class="flow-track"></span><span class="flow-runner"></span></div>
      ${buttons}
    </div>
    ${clickable.length ? '<p class="flow-hint">Tocca un cerchio per vedere il codice di quel passaggio.</p>' : ""}`;
}

/* Enable exactly the circles listed in clickable. */
export function setClickable(container, clickable) {
  container.querySelectorAll(".flow-node").forEach(function (node) {
    node.disabled = !clickable.includes(node.dataset.node);
  });
}

/* Call handler(key) when a circle is clicked; the clicked circle stays marked. */
export function onFlowPick(container, handler) {
  const flow = container.querySelector(".flow");
  if (!flow) return;
  flow.addEventListener("click", function (event) {
    const node = event.target.closest(".flow-node");
    if (!node || node.disabled) return;
    clearPick(container);
    node.classList.add("is-picked");
    handler(node.dataset.node);
  });
}

export function clearPick(container) {
  container.querySelectorAll(".flow-node.is-picked").forEach(function (node) {
    node.classList.remove("is-picked");
  });
}

/* Move the dot through sequence, e.g. ["browser", "flask", "db", "browser"]. */
export function playFlow(container, sequence) {
  const flow = container.querySelector(".flow");
  if (!flow || !sequence || !sequence.length) return;
  const keys = sequence.filter(function (key) { return NODES.some(function ([name]) { return name === key; }); });
  if (!keys.length) return;

  // A new run makes any older run stop at its next step.
  const run = (flow.run || 0) + 1;
  flow.run = run;
  if (flow.animation) flow.animation.cancel();

  const runner = flow.querySelector(".flow-runner");
  const nodes = {};
  flow.querySelectorAll(".flow-node").forEach(function (node) {
    nodes[node.dataset.node] = node;
    node.classList.toggle("is-on", keys.includes(node.dataset.node));
    node.classList.remove("is-hot");
  });
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function light(key) {
    Object.values(nodes).forEach(function (node) { node.classList.remove("is-hot"); });
    nodes[key].classList.add("is-hot");
  }

  (async function () {
    runner.style.left = centre(keys[0]);
    runner.classList.add("is-visible");
    light(keys[0]);
    for (let i = 1; i < keys.length; i++) {
      await wait(PAUSE);
      if (flow.run !== run) return;
      const hop = runner.animate(
        [{ left: centre(keys[i - 1]) }, { left: centre(keys[i]) }],
        { duration: reduced ? 1 : HOP, easing: "ease-in-out" }
      );
      flow.animation = hop;
      try {
        await hop.finished;
      } catch (cancelled) {
        return;
      }
      if (flow.run !== run) return;
      runner.style.left = centre(keys[i]);
      light(keys[i]);  // exactly when the dot arrives
    }
    await wait(700);
    if (flow.run === run) runner.classList.remove("is-visible");
  })();
}
