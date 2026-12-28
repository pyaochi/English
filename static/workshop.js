(() => {
  const get = id => document.getElementById(id);
  const speech = window.speechSynthesis, play = get("speak-text"), pause = get("pause-text");
  const speed = get("voice-speed"), state = get("voice-state");
  const audio = get("workshop-audio");
  if (!audio.error && audio.canPlayType("audio/wav")) {
    play.hidden = pause.hidden = true;
    speed.onchange = () => { audio.playbackRate = Number(speed.value); };
    audio.onerror = () => {
      state.textContent = "Recording unavailable. The transcript is open.";
      get("script-box").open = true;
    };
    return;
  }
  audio.hidden = true;
  state.textContent = "Using browser speech. Changing speed restarts playback.";
  let current;
  function finish(message) {
    current = null;
    pause.disabled = true;
    pause.textContent = "Pause";
    state.textContent = message;
  }
  function fallback() {
    finish("Voice unavailable. The transcript is open for reading practice.");
    get("script-box").open = true;
  }
  if (!speech || !window.SpeechSynthesisUtterance) {
    play.hidden = speed.hidden = true;
    return fallback();
  }
  play.onclick = () => {
    current = null;
    speech.cancel();
    speech.resume();
    const voice = new SpeechSynthesisUtterance(get("script-text").textContent);
    current = voice;
    voice.lang = "en-US";
    voice.rate = Number(speed.value);
    voice.onend = () => { if (voice === current) finish("Finished. Replay to check details."); };
    voice.onerror = () => { if (voice === current) fallback(); };
    voice.onstart = () => {
      if (voice !== current) return;
      state.textContent = "Playing";
      pause.textContent = "Pause";
      pause.disabled = false;
    };
    speech.speak(voice);
  };
  pause.onclick = () => {
    if (speech.paused) { speech.resume(); pause.textContent = "Pause"; state.textContent = "Playing"; }
    else { speech.pause(); pause.textContent = "Resume"; state.textContent = "Paused"; }
  };
  speed.onchange = () => { if (current) play.click(); };
  window.addEventListener("pagehide", () => { current = null; speech.cancel(); });
})();
