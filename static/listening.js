(() => {
  const audio = document.getElementById("track");
  const status = document.getElementById("audio-status");
  const tools = document.querySelector(".listen-tools");
  const speed = document.getElementById("speed");
  const buttons = document.querySelectorAll("[data-start]");
  const cues = [...document.querySelectorAll(".cue")];
  const list = document.querySelector(".cue-list");
  let current, url;
  function showCurrent() {
    if (!current || !list.clientHeight) return;
    const offset = current.getBoundingClientRect().top - list.getBoundingClientRect().top;
    if (offset < 0 || offset + current.offsetHeight > list.clientHeight) list.scrollTop += offset;
  }
  document.getElementById("transcript").addEventListener("toggle", showCurrent);
  function failed() {
    audio.hidden = tools.hidden = true;
    buttons.forEach(b => b.hidden = true);
    status.textContent = "Audio unavailable. Reload to retry or read the transcript below.";
    document.getElementById("transcript").open = true;
  }
  audio.addEventListener("error", failed);
  audio.addEventListener("canplay", () => {
    if (!audio.hidden) return;
    audio.controls = true;
    audio.hidden = tools.hidden = false;
    buttons.forEach(b => b.hidden = false);
    status.textContent = "";
  });
  audio.addEventListener("timeupdate", () => {
    const index = cues.findIndex(cue => Number(cue.dataset.time) > audio.currentTime);
    const cue = cues[index < 0 ? cues.length - 1 : index - 1];
    if (cue === current) return;
    current?.removeAttribute("aria-current");
    current = cue;
    current?.setAttribute("aria-current", "true");
    showCurrent();
  });
  buttons.forEach(button => {
    button.onclick = async () => {
      try {
        audio.currentTime = Number(button.dataset.start);
        await audio.play();
        status.textContent = "";
      } catch {
        status.textContent = "Use the audio player’s Play button to continue.";
      }
    };
  });
  document.getElementById("rewind").onclick = () => {
    audio.currentTime = Math.max(0, audio.currentTime - 5);
  };
  speed.onchange = () => {
    audio.playbackRate = Number(speed.value);
  };
  audio.onratechange = () => { speed.value = String(audio.playbackRate); };
  // Each file is under 1 MB. A local blob makes seeking work even without HTTP Range support.
  async function load() {
    status.textContent = "Loading audio…";
    try {
      const response = await fetch(audio.dataset.src);
      if (!response.ok) return failed();
      const blob = await response.blob();
      if (!blob.size) return failed();
      url = URL.createObjectURL(blob);
      audio.preload = "auto";
      audio.src = url;
      audio.load();
    } catch {
      failed();
    }
  }
  window.addEventListener("pagehide", event => {
    audio.pause();
    if (url && !event.persisted) URL.revokeObjectURL(url);
  });
  load();
})();
