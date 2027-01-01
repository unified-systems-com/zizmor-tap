/* zizmor panel behaviour: bring the flagged lines into view.
 *
 * The panel templates hold no inline script: TAP 0.10 serves pages with a content security
 * policy that runs only scripts from /static/ or carrying the page's nonce, and a panel that
 * arrives by htmx cannot carry that nonce. So this file starts from the markup, once on page
 * load and again when htmx adds a panel:
 *
 *   - finding detail: each source excerpt (.tap-zizmor-src) is scrolled so that its flagged
 *     line ([data-hit]) sits a third of the way down the box;
 *   - workflow source: each annotated file (.tap-zizmor-annot__grid) is scrolled so that its
 *     first callout (.tap-zizmor-annot__note) sits a quarter of the way down.
 *
 * Nothing is read from the template context, so nothing is passed in.
 */
(function () {
  "use strict";

  function bringIntoView(scope, boxes, mark, share) {
    Array.prototype.slice.call(scope.querySelectorAll(boxes)).forEach(function (box) {
      var target = box.querySelector(mark);
      if (target) { box.scrollTop = Math.max(0, target.offsetTop - box.clientHeight / share); }
    });
  }

  function start(root) {
    var scope = root && root.querySelectorAll ? root : document;
    bringIntoView(scope, ".tap-zizmor-src", "[data-hit]", 3);
    bringIntoView(scope, ".tap-zizmor-annot__grid", ".tap-zizmor-annot__note", 4);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () { start(document); });
  } else {
    start(document);
  }
  // A panel arrives by htmx after the page loaded; its boxes exist only then. The settle event
  // fires on the element that received the panel, so its parent is searched: the box may be
  // that element itself.
  document.addEventListener("htmx:afterSettle", function (evt) {
    var arrived = evt.target || document;
    start(arrived.parentNode && arrived.parentNode.querySelectorAll ? arrived.parentNode : arrived);
  });
})();
