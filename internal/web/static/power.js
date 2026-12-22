// Receiver switches on when the page opens. This runs before the first paint, or the
// page would show lit for a moment first. app.js removes the class when it is over.
(function () {
  "use strict";
  var visit = performance.getEntriesByType("navigation")[0];
  // Coming back from a post is not a new visit.
  if (visit && visit.type === "back_forward") return;
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  document.documentElement.classList.add("starting");
})();
