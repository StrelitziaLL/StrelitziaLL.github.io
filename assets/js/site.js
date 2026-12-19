// Small progressive enhancements. The site works without this file.
(function () {
  var root = document.documentElement;

  // Light/dark theme: follows the browser's own light/dark setting (Chrome's Appearance setting
  // or the system's), live. The button switches it for this tab only (sessionStorage), and a
  // change of the browser's setting ends that override.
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
      try { sessionStorage.setItem("theme", next); } catch (e) { /* private mode */ }
      setTheme(next);
    });
  }
  if (systemDark && systemDark.addEventListener) {
    systemDark.addEventListener("change", function (e) {
      try { sessionStorage.removeItem("theme"); } catch (err) { /* private mode */ }
      setTheme(e.matches ? "dark" : "light");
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

  // Printing: show every course description, then put the page back as it was.
  var printOpened = [];
  window.addEventListener("beforeprint", function () {
    printOpened = Array.prototype.filter.call(document.querySelectorAll("details:not([open])"), function (d) {
      d.open = true;
      return true;
    });
  });
  window.addEventListener("afterprint", function () {
    printOpened.forEach(function (d) { d.open = false; });
    printOpened = [];
  });

  // Header: a thin rule once the page has scrolled.
  function onScroll() { root.classList.toggle("scrolled", window.scrollY > 8); }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  // Scroll reveal: .reveal blocks fade up as they enter the screen (CSS hides them only under html.js).
  // Once a block has faded in, both classes are dropped so its own transitions (card hover lift) apply again.
  var reveals = Array.prototype.slice.call(document.querySelectorAll(".reveal"));
  function settle(el) { el.classList.remove("reveal", "in"); }
  function show(el) {
    el.classList.add("in");
    var fallback = setTimeout(function () { settle(el); }, 2000);
    el.addEventListener("transitionend", function done(e) {
      if (e.target !== el || e.propertyName !== "opacity") return;
      clearTimeout(fallback);
      el.removeEventListener("transitionend", done);
      settle(el);
    });
  }
  // Timelines: adding .in draws the line through the dots and floats each role up as the line reaches it
  // (CSS times it). They keep .in: nothing in them has its own motion to give back.
  var timelines = Array.prototype.slice.call(document.querySelectorAll(".timeline"));
  function draw(el) { el.classList.add("in"); }
  if (still || !("IntersectionObserver" in window)) {
    reveals.forEach(settle);
    timelines.forEach(draw);
  } else {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        io.unobserve(e.target);
        if (e.target.classList.contains("timeline")) draw(e.target);
        else show(e.target);
      });
    }, { threshold: 0, rootMargin: "0px 0px -8% 0px" });
    reveals.forEach(function (el) { io.observe(el); });
    timelines.forEach(function (el) { io.observe(el); });
  }
  window.siteReady = true; // reveals are handled: the head script's 3 s fallback can stand down

  initHero();
  initToc();
  initLightbox();

  // "On this page" sidebar: highlight the section being read.
  function initToc() {
    var links = Array.prototype.slice.call(document.querySelectorAll(".toc a[href^='#']"));
    if (!links.length || !("IntersectionObserver" in window)) return;
    var byId = {};
    links.forEach(function (a) { byId[decodeURIComponent(a.getAttribute("href").slice(1))] = a; });
    var spy = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        links.forEach(function (a) { a.classList.remove("active"); });
        var a = byId[e.target.id];
        if (a) a.classList.add("active");
      });
    }, { rootMargin: "-20% 0px -70% 0px" });
    Object.keys(byId).forEach(function (id) {
      var h = document.getElementById(id);
      if (h) spy.observe(h);
    });
  }

  // Home hero: particles tracing the Lorenz attractor (σ = 10, ρ = 28, β = 8/3), leaving fading trails.
  // Pauses when the hero is off screen or the tab is hidden; with reduced motion it draws one still frame.
  function initHero() {
    var canvas = document.querySelector(".hero-canvas");
    var ctx = canvas && canvas.getContext && canvas.getContext("2d");
    if (!ctx) return;

    // Drawn at about 30 frames a second to keep the CPU cost low.
    var S = 10, R = 28, B = 8 / 3, DT = 0.005, STEPS = 6, FRAME_MS = 1000 / 30;
    var rafId = 0, last = 0;
    var w = 0, h = 0, scale = 1, cx = 0, cy = 0, angle = 0.6;
    var colors = [], running = false, visible = true, frame = 0;
    var pts = [];
    for (var i = 0; i < 14; i++) {
      var p = { x: Math.random() * 30 - 15, y: Math.random() * 30 - 15, z: Math.random() * 30 + 5 };
      for (var k = 0; k < 600; k++) step(p); // settle onto the attractor before drawing
      pts.push(p);
    }

    function step(p) {
      var dx = S * (p.y - p.x), dy = p.x * (R - p.z) - p.y, dz = p.x * p.y - B * p.z;
      p.x += dx * DT; p.y += dy * DT; p.z += dz * DT;
    }
    function project(p) {
      var c = Math.cos(angle), s = Math.sin(angle);
      return [cx + (p.x * c - p.y * s) * scale, cy - (p.z - 25) * scale];
    }
    function readColors() {
      var cs = getComputedStyle(root);
      colors = [cs.getPropertyValue("--accent").trim(), cs.getPropertyValue("--accent-2").trim()];
    }
    function resize() {
      var dpr = Math.min(window.devicePixelRatio || 1, 2);
      var r = canvas.getBoundingClientRect();
      w = r.width; h = r.height;
      canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      var wide = w > 860;
      scale = Math.min(wide ? w * 0.5 : w, h) / (wide ? 58 : 70);
      cx = wide ? w * 0.7 : w * 0.5;
      cy = h * 0.5;
      ctx.clearRect(0, 0, w, h);
      if (still) drawStill();
    }
    function segment(p, i) {
      var a = project(p);
      step(p);
      var b = project(p);
      ctx.strokeStyle = colors[i % 2];
      ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke();
    }
    function drawStill() {
      ctx.lineWidth = 1; ctx.globalAlpha = 0.35;
      for (var n = 0; n < 900; n++) pts.forEach(segment);
    }
    function tick(now) {
      rafId = 0;
      if (!running) return;
      rafId = requestAnimationFrame(tick);
      if (now - last < FRAME_MS) return;
      last = now;
      // Fade old trails toward transparent, whatever the theme's background.
      ctx.globalCompositeOperation = "destination-out";
      ctx.globalAlpha = 1;
      ctx.fillStyle = "rgba(0,0,0,0.085)";
      ctx.fillRect(0, 0, w, h);
      ctx.globalCompositeOperation = "source-over";
      ctx.lineWidth = 1.4; ctx.globalAlpha = 0.75;
      angle += 0.0024;
      for (var n = 0; n < STEPS; n++) pts.forEach(segment);
      if (++frame % 60 === 0) readColors();
    }
    // Exactly one frame loop at a time: stopping cancels the queued frame.
    function update() {
      var go = visible && !document.hidden && !still;
      if (go && !running) {
        running = true;
        if (!rafId) rafId = requestAnimationFrame(tick);
      } else if (!go) {
        running = false;
        if (rafId) { cancelAnimationFrame(rafId); rafId = 0; }
      }
    }

    readColors();
    resize();
    var resizeTimer;
    window.addEventListener("resize", function () { clearTimeout(resizeTimer); resizeTimer = setTimeout(resize, 150); });
    if (window.MutationObserver) {
      new MutationObserver(function () { readColors(); if (still) resize(); })
        .observe(root, { attributes: true, attributeFilter: ["data-theme"] });
    }
    if ("IntersectionObserver" in window) {
      new IntersectionObserver(function (entries) { visible = entries[entries.length - 1].isIntersecting; update(); }).observe(canvas);
    }
    document.addEventListener("visibilitychange", update);
    update();
  }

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
