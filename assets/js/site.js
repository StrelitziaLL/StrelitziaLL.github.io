// Small progressive enhancements. The site works without this file.
(function () {
  var root = document.documentElement;

  // Light/dark theme. A click is remembered in localStorage; until then the site follows
  // the browser's own light/dark setting (Chrome's Appearance setting or the system's), live.
  var toggle = document.querySelector(".theme-toggle");
  var bar = document.querySelector('meta[name="theme-color"]');
  var systemDark = window.matchMedia && matchMedia("(prefers-color-scheme: dark)");
  var reduceMotion = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)");

  function syncControls() {
    if (toggle) toggle.setAttribute("aria-pressed", String(root.getAttribute("data-theme") === "dark"));
    if (bar) bar.setAttribute("content", getComputedStyle(root).getPropertyValue("--bg").trim());
  }

  function setTheme(next) {
    if (root.getAttribute("data-theme") === next) return;
    var apply = function () { root.setAttribute("data-theme", next); syncControls(); };
    if (!document.startViewTransition || (reduceMotion && reduceMotion.matches)) { apply(); return; }

    // Spread the new theme in a circle from the toggle button.
    var r = toggle && !toggle.hidden ? toggle.getBoundingClientRect() : null;
    var x = r ? r.left + r.width / 2 : innerWidth / 2;
    var y = r ? r.top + r.height / 2 : 0;
    var radius = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
    root.classList.add("theme-switching");
    var vt = document.startViewTransition(apply);
    vt.ready.then(function () {
      root.animate(
        { clipPath: ["circle(0px at " + x + "px " + y + "px)", "circle(" + radius + "px at " + x + "px " + y + "px)"] },
        { duration: 600, easing: "cubic-bezier(0.4, 0, 0.2, 1)", pseudoElement: "::view-transition-new(root)" }
      );
    }, function () {});
    vt.finished.then(done, done);
    function done() { root.classList.remove("theme-switching"); }
  }

  syncControls();
  if (toggle) {
    toggle.hidden = false;
    toggle.addEventListener("click", function () {
      var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      try { localStorage.setItem("theme", next); } catch (e) { /* private mode */ }
      setTheme(next);
    });
  }
  if (systemDark && systemDark.addEventListener) {
    systemDark.addEventListener("change", function (e) {
      var saved;
      try { saved = localStorage.getItem("theme"); } catch (err) { /* private mode */ }
      if (saved !== "light" && saved !== "dark") setTheme(e.matches ? "dark" : "light");
    });
  }

  // Email: the page holds "user [at] domain [dot] tld"; turn it into a mailto link.
  document.querySelectorAll(".email").forEach(function (el) {
    var m = el.textContent.trim().match(/^(.+?) \[at\] (.+)$/);
    if (!m) return;
    var address = m[1] + "@" + m[2].replace(/ \[dot\] /g, ".");
    var a = document.createElement("a");
    a.href = "mailto:" + address;
    a.textContent = address;
    el.replaceWith(a);
  });

  var still = reduceMotion && reduceMotion.matches;

  // Header: a thin rule and a slimmer bar once the page has scrolled.
  function onScroll() { root.classList.toggle("scrolled", window.scrollY > 8); }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  // Scroll reveal: .reveal blocks fade up as they enter the screen (CSS hides them only under html.js).
  var reveals = Array.prototype.slice.call(document.querySelectorAll(".reveal"));
  if (still || !("IntersectionObserver" in window)) {
    reveals.forEach(function (el) { el.classList.add("in"); });
  } else {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
      });
    }, { threshold: 0.12, rootMargin: "0px 0px -6% 0px" });
    reveals.forEach(function (el) { io.observe(el); });
  }

  initLightbox();

  // Gallery lightbox. Without JS (or <dialog>), each thumbnail simply links to the large image.
  function initLightbox() {
    var links = Array.prototype.slice.call(document.querySelectorAll(".gallery .photo-link"));
    if (!links.length || typeof HTMLDialogElement !== "function") return;

    var dlg = document.createElement("dialog");
    dlg.className = "lightbox";
    dlg.setAttribute("aria-label", "Photo viewer");
    dlg.innerHTML =
      '<button type="button" class="lb-close" aria-label="Close">×</button>' +
      '<button type="button" class="lb-prev" aria-label="Previous photo">‹</button>' +
      '<figure><img alt=""><figcaption></figcaption></figure>' +
      '<button type="button" class="lb-next" aria-label="Next photo">›</button>';
    document.body.appendChild(dlg);

    var img = dlg.querySelector("img");
    var cap = dlg.querySelector("figcaption");
    var current = 0;
    var many = links.length > 1;
    dlg.querySelector(".lb-prev").hidden = !many;
    dlg.querySelector(".lb-next").hidden = !many;

    function show(i) {
      current = (i + links.length) % links.length;
      var a = links[current];
      img.src = a.href;
      img.alt = a.querySelector("img").alt;
      cap.textContent = a.getAttribute("data-caption") || "";
      cap.hidden = !cap.textContent;
    }

    links.forEach(function (a, i) {
      a.addEventListener("click", function (e) {
        e.preventDefault();
        show(i);
        dlg.showModal();
      });
    });
    dlg.querySelector(".lb-close").addEventListener("click", function () { dlg.close(); });
    dlg.querySelector(".lb-prev").addEventListener("click", function () { show(current - 1); });
    dlg.querySelector(".lb-next").addEventListener("click", function () { show(current + 1); });
    dlg.addEventListener("click", function (e) { if (e.target === dlg) dlg.close(); }); // backdrop
    dlg.addEventListener("keydown", function (e) {
      if (!many) return;
      if (e.key === "ArrowLeft") show(current - 1);
      else if (e.key === "ArrowRight") show(current + 1);
    });
    dlg.addEventListener("close", function () {
      img.removeAttribute("src");
      links[current].focus();
    });
  }
})();
