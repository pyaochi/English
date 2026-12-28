(() => {
  const el = id => document.getElementById(id);
  const lang = el("voice-lang"), rate = el("voice-rate"), quiet = el("voice-quiet");
  const synth = window.speechSynthesis;
  let utterance, active = false;
  for (const field of [lang, rate]) {
    try {
      const value = sessionStorage.getItem(field.id);
      if ([...field.options].some(option => option.value === value)) field.value = value;
      field.onchange = () => sessionStorage.setItem(field.id, field.value);
    } catch {}
  }
  function silence() {
    utterance = null;
    synth?.cancel();
    quiet.hidden = true;
  }
  quiet.onclick = silence;
  const buttons = [...document.querySelectorAll("[data-say]")];
  if (!synth) el("voice-alert").textContent = "Speech playback unavailable. Use the written cues.";
  for (const button of buttons) {
    button.disabled = !synth;
    button.onclick = () => {
      if (active) return;
      silence();
      el("playback")?.pause();
      const phrase = button.dataset.say;
      const spoken = button.hasAttribute("data-letter") ? `Letter ${phrase}.` : phrase;
      const voice = new SpeechSynthesisUtterance(spoken);
      utterance = voice;
      voice.lang = lang.value;
      voice.rate = Number(rate.value);
      voice.voice = synth.getVoices().find(v => v.lang === lang.value) || null;
      el("voice-alert").textContent = "";
      quiet.hidden = false;
      voice.onend = () => { if (utterance === voice) quiet.hidden = true; };
      voice.onerror = () => {
        if (utterance !== voice) return;
        quiet.hidden = true;
        el("voice-alert").textContent = "Voice unavailable. Try another installed voice or use the text.";
      };
      synth.speak(voice);
    };
  }
  window.addEventListener("pagehide", silence);
  const form = el("voice-form");
  if (!form) return;
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  const canRecord = Boolean(navigator.mediaDevices?.getUserMedia && window.MediaRecorder);
  const record = el("record"), dictate = el("dictate"), stop = el("stop");
  const audio = el("playback"), discard = el("discard"), clock = el("clock");
  const text = el("voice-text"), status = el("mic-status");
  let stream, recorder, recognition, timer, url, run = 0;
  const release = device => device?.getTracks().forEach(track => track.stop());
  function clearAudio() {
    audio.pause();
    audio.removeAttribute("src");
    audio.load();
    if (url) URL.revokeObjectURL(url);
    url = null;
    audio.hidden = discard.hidden = true;
  }
  discard.onclick = () => { clearAudio(); status.textContent = "Recording deleted."; };
  audio.onplay = () => { if (active) audio.pause(); else silence(); };
  function idle(message) {
    clearInterval(timer);
    release(stream);
    stream = recorder = recognition = null;
    active = false;
    record.disabled = !canRecord;
    dictate.disabled = !Recognition;
    stop.hidden = clock.hidden = true;
    text.readOnly = false;
    for (const b of buttons) b.disabled = !synth;
    for (const b of form.querySelectorAll("[name=mode]")) b.disabled = false;
    status.textContent = message;
  }
  idle(!canRecord ? "Local recording unavailable. Use HTTPS or localhost in a supported browser." :
       "Ready. Allow microphone access when prompted.");
  if (!Recognition) el("dictation-info").textContent = "Dictation is unavailable in this browser. Type your response after replaying it.";
  function begin(message) {
    active = true;
    silence();
    audio.pause();
    status.textContent = message;
    record.disabled = dictate.disabled = true;
    stop.hidden = false;
    stop.disabled = false;
    for (const b of [...buttons, ...form.querySelectorAll("[name=mode]")]) b.disabled = true;
    return ++run;
  }
  function startClock() {
    const started = Date.now();
    clock.hidden = false;
    clock.value = "0:00";
    timer = setInterval(() => {
      const seconds = Math.floor((Date.now() - started) / 1000);
      clock.value = `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
      if (seconds >= 90) stop.click();
    }, 250);
  }
  stop.onclick = () => {
    stop.disabled = true;
    clearInterval(timer);
    if (recorder?.state === "recording") {
      recorder.stop();
      release(stream);
    } else if (recognition) {
      recognition.stop();
      const id = run;
      setTimeout(() => {
        if (id === run && recognition) {
          ++run;
          recognition.abort();
          idle("Dictation stopped. Check or type the response.");
        }
      }, 4000);
    } else {
      ++run;
      idle("Microphone request cancelled.");
    }
  };
  record.onclick = async () => {
    const id = begin("Waiting for microphone permission…");
    try {
      const device = await navigator.mediaDevices.getUserMedia({audio:true});
      if (id !== run) return release(device);
      stream = device;
      const chunks = [];
      const capture = new MediaRecorder(device);
      recorder = capture;
      capture.ondataavailable = e => { if (e.data.size) chunks.push(e.data); };
      capture.onerror = () => {
        if (id !== run) return;
        ++run;
        idle("Recording failed. Check the microphone and try again.");
      };
      capture.onstop = () => {
        if (id !== run) return;
        if (!chunks.length) return idle("No audio captured. Try a longer take.");
        clearAudio();
        url = URL.createObjectURL(new Blob(chunks, {type:capture.mimeType || chunks[0].type}));
        audio.src = url;
        audio.hidden = discard.hidden = false;
        idle("Replay your take, then type what you said or use Dictate for a new take.");
      };
      capture.start();
      status.textContent = "Recording… Press Stop to replay.";
      startClock();
    } catch (error) {
      if (id === run) idle(error.name === "NotAllowedError" ?
        "Microphone permission denied. Check site permissions or type your response." :
        "Could not start recording. Check your input device or type your response.");
    }
  };
  dictate.onclick = () => {
    const id = begin("Starting browser dictation…");
    const prefix = text.value.trim();
    let message = "No speech detected. Try again or type a response.";
    try {
      const listener = new Recognition();
      recognition = listener;
      listener.lang = lang.value;
      listener.continuous = true;
      listener.interimResults = true;
      text.readOnly = true;
      listener.onstart = () => {
        if (id === run) status.textContent = "Listening… Press Stop when finished.";
      };
      listener.onresult = event => {
        if (id !== run) return;
        const words = Array.from(event.results, result => result[0].transcript.trim());
        const combined = [prefix, ...words].filter(Boolean).join(" ");
        text.value = combined.slice(0, 2000);
        message = combined.length > 2000 ? "Transcript shortened to 2,000 characters. Review before sending." :
          "Check the transcript and edit any recognition errors.";
      };
      listener.onerror = event => {
        if (id !== run) return;
        ++run;
        idle(`Dictation unavailable (${event.error}). Check permissions or type what you said.`);
      };
      listener.onend = () => { if (id === run) idle(message); };
      listener.start();
      startClock();
    } catch {
      idle("Dictation could not start. Type what you said.");
    }
  };
  text.oninput = () => text.setCustomValidity("");
  form.onsubmit = event => {
    if (active) return event.preventDefault();
    if (!/[\p{L}\p{N}]/u.test(text.value)) {
      event.preventDefault();
      text.setCustomValidity("Enter a response before continuing.");
      text.reportValidity();
    }
  };
  window.addEventListener("pagehide", () => {
    ++run;
    recognition?.abort();
    if (recorder?.state === "recording") recorder.stop();
    clearAudio();
    idle("Ready for another take.");
  });
})();
