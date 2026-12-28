/* Examination Center runner: countdown, autosave, progress and word helpers. */
(function () {
  "use strict";
  var form = document.getElementById("exam-form");
  if (!form) return;
  var timer = document.getElementById("exam-timer");
  var display = document.getElementById("timer-display");
  var saveStatus = document.getElementById("save-status");
  var progressText = document.getElementById("progress-text");
  var submitButtons = form.querySelectorAll('button[type="submit"]');
  var saveTimer = null;
  var submitting = false;
  var expired = false;
  var lastSaved = "";
  var saving = false;
  var csrf = (form.querySelector('input[name="csrfmiddlewaretoken"]') || {}).value || "";
  var saveUrl = form.getAttribute("data-save-url") ||
    form.getAttribute("action").replace(/submit\/?$/, "save/");

  function pad(n) { return n < 10 ? "0" + n : "" + n; }

  function formatClock(total) {
    total = Math.max(0, Math.floor(total));
    var hours = Math.floor(total / 3600);
    var minutes = Math.floor((total % 3600) / 60);
    var seconds = total % 60;
    return hours ? hours + ":" + pad(minutes) + ":" + pad(seconds) : pad(minutes) + ":" + pad(seconds);
  }

  /* ------------------------------ timer ------------------------------ */
  var remaining = parseInt(timer ? timer.getAttribute("data-remaining") : "0", 10) || 0;
  var endAt = Date.now() + remaining * 1000;

  function paintTimer() {
    if (!timer || !display) return;
    var left = Math.max(0, Math.ceil((endAt - Date.now()) / 1000));
    display.textContent = formatClock(left);
    timer.classList.toggle("warning", left > 0 && left <= 300);
    timer.classList.toggle("danger", left <= 60);
    timer.setAttribute("aria-label", left > 0 ? "Time remaining " + formatClock(left) : "Time is up");
    if (left <= 0 && !submitting && !expired) {
      expired = true;
      window.clearInterval(tick);
      setStatus("Time is up. Submitting your saved answers\u2026", "danger");
      if (saveTimer) window.clearTimeout(saveTimer);
      submitButtons.forEach(function (button) { button.disabled = true; });
      submitting = true;
      window.setTimeout(function () { form.submit(); }, 350);
    }
  }

  if (timer && display) {
    paintTimer();
    var tick = window.setInterval(paintTimer, 500);
  }

  /* --------------------------- answer helpers --------------------------- */
  function controls() {
    return form.querySelectorAll("input, select, textarea");
  }

  function payload() {
    var data = {};
    controls().forEach(function (field) {
      if (!field.name || !/^q\d{1,3}(?:p\d{1,2})?$/.test(field.name)) return;
      if (field.type === "radio") {
        if (field.checked) data[field.name] = field.value;
        return;
      }
      var value = (field.value || "").trim();
      if (value) data[field.name] = value;
    });
    return data;
  }

  function questionAnswered(block) {
    var matches = block.querySelectorAll(".exam-match select");
    if (matches.length) return Array.from(matches).every(function (field) { return !!field.value; });
    var fields = block.querySelectorAll("input, select, textarea");
    for (var i = 0; i < fields.length; i++) {
      var field = fields[i];
      if (field.type === "radio") {
        if (field.checked) return true;
      } else if ((field.value || "").trim()) {
        return true;
      }
    }
    return false;
  }

  function refreshProgress() {
    var blocks = form.querySelectorAll(".exam-q[data-pos]");
    var answered = 0;
    blocks.forEach(function (block) {
      var done = questionAnswered(block);
      if (done) answered += 1;
      var dot = form.querySelector('.nav-dot[data-goto="q-' + block.getAttribute("data-pos") + '"]');
      if (dot) dot.classList.toggle("answered", done);
    });
    if (progressText) progressText.textContent = answered + " of " + blocks.length + " answered";
  }

  function setStatus(text, tone) {
    if (!saveStatus) return;
    saveStatus.textContent = text;
    saveStatus.className = tone || "";
  }

  /* ------------------------------ autosave ------------------------------ */
  function save(force) {
    if (submitting || expired || saving) return Promise.resolve();
    var data = payload();
    var serialized = JSON.stringify(data);
    if (!force && serialized === lastSaved) {
      setStatus("All changes saved", "saved");
      return Promise.resolve();
    }
    saving = true;
    setStatus("Saving\u2026", "saving");
    return fetch(saveUrl, {
      method: "POST",
      credentials: "same-origin",
      keepalive: new Blob([serialized]).size < 64000,
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrf, "Accept": "application/json" },
      body: JSON.stringify({ answers: data })
    }).then(function (response) {
      if (!response.ok) throw new Error("save failed");
      return response.json();
    }).then(function (result) {
      if (result.saved) {
        lastSaved = serialized;
        if (JSON.stringify(payload()) !== serialized) return;
        var stamp = new Date();
        setStatus("Saved " + pad(stamp.getHours()) + ":" + pad(stamp.getMinutes()) + ":" + pad(stamp.getSeconds()), "saved");
      } else if (result.submitted) {
        setStatus("Already submitted. Opening review\u2026", "saved");
        window.location.reload();
      } else if (result.expired) {
        expired = true;
        setStatus("Time is up", "danger");
        form.submit();
      } else {
        lastSaved = "";
        setStatus("Not saved. Will retry\u2026", "danger");
      }
    }).catch(function () {
      lastSaved = "";
      setStatus("Connection problem. Retrying on next change\u2026", "danger");
    }).finally(function () {
      saving = false;
      if (JSON.stringify(payload()) !== serialized) save(false);
    });
  }

  function scheduleSave() {
    if (saveTimer) window.clearTimeout(saveTimer);
    setStatus("Unsaved changes\u2026", "saving");
    saveTimer = window.setTimeout(function () { save(false); }, 900);
  }

  form.addEventListener("input", function (event) {
    var field = event.target;
    if (field.matches("[data-writing]")) updateWordCount(field);
    if (field.matches(".arrange-row input")) {
      var row = field.closest(".arrange-row");
      if (row) {
        var bank = row.closest(".exam-q").querySelector(".word-bank");
        if (bank && bank.classList.contains("word-bank")) {
          var words = field.value.trim().split(/\s+/);
          bank.querySelectorAll(".word-chip").forEach(function (chip) {
            var index = words.indexOf(chip.dataset.word);
            chip.classList.toggle("used", index >= 0);
            if (index >= 0) words.splice(index, 1);
          });
        }
      }
    }
    refreshProgress();
    scheduleSave();
  });
  form.addEventListener("change", function () { refreshProgress(); scheduleSave(); });

  window.setInterval(function () { save(false); }, 12000);
  document.addEventListener("visibilitychange", function () {
    if (document.visibilityState === "hidden" && !submitting && !expired) { save(true); }
  });

  /* ------------------------------ submit ------------------------------ */
  form.addEventListener("submit", function (event) {
    if (submitting) return;
    if (event.submitter && event.submitter.id === "exam-submit") {
      /* Palette submit: let the browser's native flow continue. */
    }
    submitting = true;
    setStatus("Submitting\u2026", "saving");
    submitButtons.forEach(function (button) { button.disabled = true; });
  });

  /* ------------------------ navigation palette ------------------------ */
  var dots = form.querySelectorAll(".nav-dot");
  dots.forEach(function (dot) {
    dot.addEventListener("click", function () {
      var block = document.getElementById(dot.getAttribute("data-goto"));
      if (!block) return;
      block.scrollIntoView({ behavior: "smooth", block: "start" });
      var focusable = block.querySelector("input:not([type=radio]), select, textarea, input[type=radio]");
      if (focusable) window.setTimeout(function () { focusable.focus({ preventScroll: true }); }, 350);
      dots.forEach(function (d) { d.classList.remove("current"); });
      dot.classList.add("current");
    });
  });

  if ("IntersectionObserver" in window && dots.length) {
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        var pos = entry.target.getAttribute("data-pos");
        dots.forEach(function (d) { d.classList.toggle("current", d.getAttribute("data-goto") === "q-" + pos); });
      });
    }, { rootMargin: "-18% 0px -65% 0px", threshold: 0.01 });
    form.querySelectorAll(".exam-q[data-pos]").forEach(function (block) { observer.observe(block); });
  }

  document.querySelectorAll("[data-jump]").forEach(function (link) {
    link.addEventListener("click", function (event) {
      var target = document.getElementById(link.getAttribute("data-jump"));
      if (!target) return;
      event.preventDefault();
      target.scrollIntoView({ behavior: "smooth", block: "start" });
      target.classList.add("flash");
      window.setTimeout(function () { target.classList.remove("flash"); }, 1400);
    });
  });

  /* --------------------------- word arrangement --------------------------- */
  form.querySelectorAll(".word-chip").forEach(function (chip) {
    chip.addEventListener("click", function () {
      var input = document.getElementById(chip.getAttribute("data-target"));
      if (!input || chip.classList.contains("used")) return;
      var word = chip.getAttribute("data-word");
      var current = input.value.replace(/\s+$/, "");
      input.value = current ? current + " " + word : word;
      chip.classList.add("used");
      input.dispatchEvent(new Event("input", { bubbles: true }));
      input.focus();
    });
  });
  form.querySelectorAll("[data-clear-words]").forEach(function (button) {
    button.addEventListener("click", function () {
      var input = document.getElementById(button.getAttribute("data-clear-words"));
      if (!input) return;
      input.value = "";
      input.dispatchEvent(new Event("input", { bubbles: true }));
      input.focus();
    });
  });

  /* ------------------------------ writing ------------------------------ */
  function countWords(text) {
    var matches = (text || "").match(/[\p{L}\p{N}]+(?:[’'-][\p{L}\p{N}]+)*/gu);
    return matches ? matches.length : 0;
  }
  function updateWordCount(field) {
    var key = field.getAttribute("data-writing");
    var output = form.querySelector('[data-count-for="' + key + '"]');
    if (!output) return;
    var words = countWords(field.value);
    var target = parseInt(field.getAttribute("data-target"), 10) || 0;
    output.textContent = words + " word" + (words === 1 ? "" : "s") + " (target about " + target + ")" +
      (words >= target ? " \u2713" : "");
    output.classList.toggle("reached", words >= target && target > 0);
  }
  form.querySelectorAll("[data-writing]").forEach(updateWordCount);

  refreshProgress();
  setStatus("Autosave ready", "saved");
})();
