// Small progressive enhancements. The site works without this file.
(function () {
  var root = document.documentElement;

  // Light/dark toggle: remembered in localStorage.
  var toggle = document.querySelector(".theme-toggle");
  if (toggle) {
    var sync = function () {
      toggle.setAttribute("aria-pressed", String(root.getAttribute("data-theme") === "dark"));
    };
    toggle.hidden = false;
    sync();
    toggle.addEventListener("click", function () {
      var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try { localStorage.setItem("theme", next); } catch (e) { /* private mode */ }
      sync();
    });
  }
})();
