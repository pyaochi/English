(() => {
  if (!/^\/(workshop|study|assessment|grammar|vocabulary|reading|listening|speaking|writing|exam-center\/run|ielts)\//.test(location.pathname)) return;
  const token = document.currentScript.dataset.token;
  let last = performance.now(), seconds = 0;
  for (const name of ["pointerdown", "keydown", "scroll", "input"]) {
    document.addEventListener(name, () => { last = performance.now(); }, { passive: true });
  }
  setInterval(() => {
    if (document.hidden || !document.hasFocus() || performance.now() - last > 90000) return;
    seconds += 5;
    if (seconds < 60) return;
    seconds = 0;
    fetch("/insights/minute/", { method: "POST", referrerPolicy: "origin",
      headers: { "X-CSRFToken": token } }).catch(() => {});
  }, 5000);
})();
