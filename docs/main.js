/* Zabān website interactions — no frameworks, no build step. */
(function () {
  "use strict";

  var T = window.ZabanTranslator;

  /* ---------- footer year ---------- */
  document.querySelectorAll("[data-year]").forEach(function (el) {
    el.textContent = String(new Date().getFullYear());
  });

  /* ---------- mobile nav ---------- */
  var navToggle = document.querySelector(".nav-toggle");
  var navLinks = document.querySelector(".nav-links");
  if (navToggle && navLinks) {
    navToggle.addEventListener("click", function () {
      var open = navLinks.classList.toggle("open");
      navToggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
    navLinks.addEventListener("click", function (e) {
      if (e.target.tagName === "A") navLinks.classList.remove("open");
    });
  }

  /* ---------- code variant tabs ---------- */
  var tabs = document.querySelectorAll(".code-tab");
  var panels = document.querySelectorAll(".code-panel");
  var COPY_LABEL = { ur: "Copy · اردو", roman: "Copy · Roman", en: "Copy · English" };

  function syncCopyLabel(scope, variant) {
    var btn = scope ? scope.querySelector(".copy-btn") : null;
    if (btn) {
      var label = COPY_LABEL[variant] || "Copy";
      btn.textContent = label;
      btn.setAttribute("data-label", label);
    }
  }

  tabs.forEach(function (tab) {
    tab.addEventListener("click", function () {
      var variant = tab.getAttribute("data-variant");
      tabs.forEach(function (t) {
        var on = t === tab;
        t.classList.toggle("active", on);
        t.setAttribute("aria-selected", on ? "true" : "false");
      });
      panels.forEach(function (p) {
        p.classList.toggle("active", p.getAttribute("data-panel") === variant);
      });
      syncCopyLabel(tab.closest(".spec-code"), variant);
    });
  });

  // Initialise the code-card copy label to the default active script.
  document.querySelectorAll(".spec-code").forEach(function (sc) {
    var active = sc.querySelector(".code-panel.active");
    syncCopyLabel(sc, active ? active.getAttribute("data-panel") : "ur");
  });

  /* ---------- syntax-highlight static blocks ---------- */
  if (T) {
    document.querySelectorAll("code[data-zaban]").forEach(function (code) {
      var raw = code.textContent;
      code.innerHTML = T.highlight(raw);
    });
  }

  /* ---------- copy buttons ---------- */
  function copyText(text, btn) {
    var done = function () {
      if (!btn) return;
      var original = btn.getAttribute("data-label") || btn.textContent;
      btn.textContent = "کاپی ہو گیا ✓";
      btn.classList.add("copied");
      setTimeout(function () {
        btn.textContent = original;
        btn.classList.remove("copied");
      }, 1600);
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done, function () {
        fallbackCopy(text); done();
      });
    } else {
      fallbackCopy(text); done();
    }
  }
  function fallbackCopy(text) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand("copy"); } catch (e) {}
    document.body.removeChild(ta);
  }
  document.querySelectorAll("[data-copy-target]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var sel = btn.getAttribute("data-copy-target");
      var target = document.querySelector(sel);
      if (target) copyText(target.innerText || target.textContent, btn);
    });
  });
  document.querySelectorAll(".copy-btn").forEach(function (btn) {
    btn.setAttribute("data-label", btn.textContent);
    btn.addEventListener("click", function () {
      var block = btn.closest(".terminal, .term, .code-card, .copy-wrap") || document;
      var activePanel = block.querySelector(".code-panel.active");
      var code = activePanel
        ? activePanel.querySelector("code, pre")
        : block.querySelector("code, pre");
      if (code) copyText(code.innerText || code.textContent, btn);
    });
  });

  /* ---------- interactive translator ---------- */
  var input = document.getElementById("tr-input");
  var output = document.getElementById("tr-output");
  var direction = document.getElementById("tr-direction");
  var runBtn = document.getElementById("tr-run");
  var autoNote = document.getElementById("tr-auto-note");

  var SAMPLES = {
    en:
      'function greet(name) {\n' +
      '    print "Hello,", name\n' +
      '}\n\n' +
      'let total = 0\n' +
      'for i in 1..5 {\n' +
      '    total += i\n' +
      '}\n' +
      'print greet("Ali"), total',
    ur:
      'فنکشن greet(name) {\n' +
      '    کہو "Hello,", name\n' +
      '}\n\n' +
      'رکھو total = ۰\n' +
      'ہر i میں ۱..۵ {\n' +
      '    total += i\n' +
      '}\n' +
      'کہو greet("Ali")، total',
    roman:
      'fn greet(name) {\n' +
      '    kaho "Hello,", name\n' +
      '}\n\n' +
      'rakho total = 0\n' +
      'har i mein 1..5 {\n' +
      '    total += i\n' +
      '}\n' +
      'kaho greet("Ali"), total'
  };

  function runTranslate() {
    if (!T || !input || !output) return;
    var dir = direction ? direction.value : "auto";
    var result = T.translate(input.value, dir);
    output.innerHTML = T.highlight(result);
    if (autoNote) {
      var resolved = T.normalizeTarget(dir);
      if (resolved === "auto") {
        var detected = T.translate(input.value, "auto") === T.translate(input.value, "ur") ? "ur" : "en";
        // auto picks a destination; show which one
        var target = (function () {
          // Re-run detection indirectly: if source has Urdu keywords -> en else ur
          return /[\u0600-\u06FF]/.test(input.value) && /(اگر|کہو|رکھو|فنکشن|ہر|میں|واپس|جب|ورنہ)/.test(input.value) ? "en" : "ur";
        })();
        autoNote.textContent = "خودکار سمت: " + (target === "ur" ? "انگریزی/رومن → اردو" : "اردو → انگریزی");
      } else {
        autoNote.textContent = "";
      }
    }
  }

  if (input && output) {
    if (!input.value.trim()) input.value = SAMPLES.en;
    var timer;
    input.addEventListener("input", function () {
      clearTimeout(timer);
      timer = setTimeout(runTranslate, 120);
    });
    if (direction) direction.addEventListener("change", runTranslate);
    if (runBtn) runBtn.addEventListener("click", runTranslate);
    runTranslate();

    var trCopyBtn = document.getElementById("tr-copy");
    if (trCopyBtn) {
      trCopyBtn.addEventListener("click", function () {
        copyText(output.textContent, trCopyBtn);
      });
    }
  }

  document.querySelectorAll("[data-sample]").forEach(function (chip) {
    chip.addEventListener("click", function () {
      var key = chip.getAttribute("data-sample");
      if (input && SAMPLES[key]) {
        input.value = SAMPLES[key];
        if (direction) direction.value = "auto";
        runTranslate();
        input.focus();
      }
    });
  });

})();
