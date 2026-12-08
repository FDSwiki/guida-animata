/*
  flow.js - the little diagram "browser → JavaScript → Flask → Python →
  SQLite → Jinja": a red dot travels along the path a request takes.
*/

const NODES = [
  ["browser", "Browser", "WWW"],
  ["js", "JavaScript", "JS"],
  ["flask", "Flask", "F"],
  ["python", "Python", "Py"],
  ["db", "SQLite", "DB"],
  ["jinja", "Jinja", "{ }"],
];

export function flowHtml() {
  return '<div class="flow" aria-hidden="true"><span class="flow-track"></span>' +
    NODES.map(function ([key, name, short]) {
      return `<span class="flow-node" data-node="${key}"><span class="flow-dot">${short}</span>${name}</span>`;
    }).join("") + '<span class="flow-runner"></span></div>';
}

/* Animate the dot through the nodes of sequence, e.g. ["browser", "flask", "db"]. */
export function playFlow(container, sequence) {
  const flow = container.querySelector(".flow");
  if (!flow || !sequence || !sequence.length) return;
  const runner = flow.querySelector(".flow-runner");
  const nodes = {};
  flow.querySelectorAll(".flow-node").forEach(function (node) {
    nodes[node.dataset.node] = node;
    node.classList.toggle("is-on", sequence.includes(node.dataset.node));
    node.classList.remove("is-hot");
  });

  const box = flow.getBoundingClientRect();
  const points = sequence.filter(function (key) { return nodes[key]; }).map(function (key) {
    const dot = nodes[key].querySelector(".flow-dot").getBoundingClientRect();
    return { key: key, x: dot.left + dot.width / 2 - box.left };
  });
  if (!points.length) return;

  const hop = 520;
  if (flow.animation) flow.animation.cancel();
  (flow.timers || []).forEach(clearTimeout);
  flow.animation = runner.animate(
    points.map(function (point) { return { transform: `translateX(${point.x}px)`, opacity: 1 }; })
      .concat([{ transform: `translateX(${points[points.length - 1].x}px)`, opacity: 0 }]),
    { duration: hop * points.length + 300, easing: "ease-in-out", fill: "forwards" }
  );
  flow.timers = points.map(function (point, index) {
    return setTimeout(function () {
      flow.querySelectorAll(".is-hot").forEach(function (node) { node.classList.remove("is-hot"); });
      nodes[point.key].classList.add("is-hot");
    }, (hop * points.length + 300) * (points.length > 1 ? index / points.length : 0));
  });
}
