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

  // Gallery lightbox. Without JS (or <dialog>), each thumbnail simply links to the large image.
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
})();
