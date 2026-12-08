/*
  segments.js - the "I lent / I borrowed" switch on the Loans page.

  Clicking a segment shows its list and hides the other one.
  The choice is saved in the address (#borrowed), so the back button
  and a page reload keep you on the same list.
*/

const segments = document.querySelectorAll(".segment[data-panel]");

/* Show one panel ("lent" or "borrowed") and update the buttons. */
function showPanel(name) {
  segments.forEach(function (segment) {
    const isActive = segment.dataset.panel === name;
    segment.classList.toggle("is-active", isActive);
    segment.setAttribute("aria-selected", isActive ? "true" : "false");
    document.getElementById("panel-" + segment.dataset.panel).hidden = !isActive;
  });
}

segments.forEach(function (segment) {
  segment.addEventListener("click", function () {
    showPanel(segment.dataset.panel);
    history.replaceState(null, "", "#" + segment.dataset.panel);
  });
});

// On page load, open the list named in the address, if any.
if (location.hash === "#borrowed") {
  showPanel("borrowed");
}
