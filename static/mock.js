(() => {
  const $ = selector => document.querySelector(selector);
  const all = selector => [...document.querySelectorAll(selector)];
  const form = $("#sim");
  if (!form) return;
  const stage = form.dataset.stage;
  const total = Number(form.dataset.minutes) * 60;
  const deadline = Date.now() + Number(form.dataset.left);
  const elapsed = () => total - (deadline - Date.now()) / 1000;
  const clock = s => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
  const fields = all(".m-item [name]");
  let locked = false, dirty = false, saving = false, saveTimer;
  const status = $("#saved");

  function progress() {
    let count = 0;
    fields.forEach(field => {
      const filled = !!field.value.trim();
      if (filled) count++;
      $(`[data-jump="${field.name}"]`)?.classList.toggle("filled", filled);
      if (field.tagName === "TEXTAREA") {
        const words = field.value.match(/[\p{L}\p{N}]+(?:[’'-][\p{L}\p{N}]+)*/gu);
        field.nextElementSibling.textContent = `${words?.length || 0} words`;
      }
    });
    $("#answered").textContent = `${count} of ${fields.length} answered`;
    return count;
  }

  async function save() {
    if (!dirty || saving || locked) return;
    saving = true;
    dirty = false;
    status.textContent = "Saving…";
    const data = new FormData(form);
    data.set("action", "save");
    try {
      const response = await fetch(location.href, {method: "POST", body: data});
      if (!response.ok) throw Error();
      const state = await response.json();
      if (state.closed) return expire();
      status.textContent = dirty ? "Unsaved changes" : "Saved";
    } catch {
      dirty = true;
      status.textContent = "Save failed · retrying";
    } finally {
      saving = false;
    }
  }
  form.addEventListener("input", e => {
    if (!e.target.name) return;
    progress();
    status.textContent = "Unsaved changes";
    dirty = true;
    clearTimeout(saveTimer);
    saveTimer = setTimeout(save, 450);
  });
  setInterval(save, 3000);
  document.addEventListener("visibilitychange", () => { if (document.hidden) save(); });
  window.addEventListener("beforeunload", e => {
    if (!locked && (dirty || saving || recording)) {
      e.preventDefault();
      e.returnValue = "";
    }
  });
  progress();

  const sections = all("[data-section]");
  let page = 1;
  function show(n) {
    page = n;
    sections.forEach((section, i) => section.hidden = i !== n - 1);
    all("[data-tab]").forEach(button => {
      if (+button.dataset.tab === n) button.setAttribute("aria-current", "page");
      else button.removeAttribute("aria-current");
    });
    $("#next").hidden = n >= sections.length;
    if ($("#sheet")) {
      $("#sheet").hidden = true;
      $("#sheet-toggle").setAttribute("aria-expanded", "false");
    }
    window.scrollTo(0, 0);
  }
  all("[data-tab]").forEach(button => button.onclick = () => show(+button.dataset.tab));
  $("#next").onclick = () => show(page + 1);
  if ($("#sheet")) {
    $("#sheet-toggle").onclick = () => {
      $("#sheet").hidden = !$("#sheet").hidden;
      $("#sheet-toggle").setAttribute("aria-expanded", String(!$("#sheet").hidden));
    };
    all("[data-jump]").forEach(button => button.onclick = () => {
      show(+button.dataset.part);
      $("#item" + button.dataset.jump).scrollIntoView();
      $("#a" + button.dataset.jump).focus({preventScroll:true});
    });
    show(1);
  }

  // The audio timeline follows server elapsed time, including after a reload.
  const lengths = $("#durations") ? JSON.parse($("#durations").textContent) : [];
  const rate = lengths.reduce((a,b) => a+b, 0) / (total - 120);
  const tracks = lengths.map((_, i) => {
    const track = new Audio(new URL(`listening/mock${i + 1}.mp3`, document.currentScript.src).href);
    track.preload = "auto";
    return track;
  });
  let current = -1;
  function position() {
    let offset = Math.max(0, elapsed() * rate);
    for (let i = 0; i < lengths.length; i++) {
      if (offset < lengths[i]) return [i, offset];
      offset -= lengths[i];
    }
    return [tracks.length, 0];
  }
  function play() {
    const [i, offset] = position();
    const track = tracks[i];
    if (!track || locked) return;
    track.playbackRate = rate;
    track.volume = +$("#volume").value;
    track.currentTime = offset;
    track.play().then(() => {
      $("#enable").hidden = true;
      $("#playing").textContent = `Playing part ${i + 1} · One play`;
    }).catch(() => {
      $("#enable").hidden = false;
      $("#playing").textContent = "Audio stopped · enable now";
    });
  }
  if (tracks.length) {
    $("#enable").onclick = play;
    $("#volume").oninput = e => tracks.forEach(a => a.volume = +e.target.value);
  }
  function listen() {
    const [i, offset] = position();
    if (current !== i) {
      tracks[current]?.pause();
      current = i;
      if (!tracks[i]) {
        $("#playing").textContent = "Check your answers";
        $("#enable").hidden = true;
        return;
      }
      show(i + 1);
      play();
    } else if (tracks[i] && !tracks[i].paused && Math.abs(tracks[i].currentTime - offset) > 2) {
      tracks[i].currentTime = offset;
    }
  }

  let active, recognition, recording, wav;
  const mic = $("#mic");
  const turns = all("[data-start]");
  function hear() {
    if (!active || !window.speechSynthesis) return;
    speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(active.querySelector("label b").textContent);
    utterance.lang = "en-GB";
    speechSynthesis.speak(utterance);
  }
  function interview() {
    const time = elapsed();
    const turn = turns.find(t => time < +t.dataset.start + +t.dataset.duration);
    if (!turn) return;
    if (active !== turn) {
      if (active) active.hidden = true;
      active = turn;
      turn.hidden = false;
      window.scrollTo(0, 0);
      hear();
    }
    const within = time - +turn.dataset.start;
    const prep = +turn.dataset.prep;
    const left = Math.ceil((within < prep ? prep : +turn.dataset.duration) - within);
    turn.querySelector(".turn").textContent = `${within < prep ? "Prepare" : "Speak"} · ${clock(left)}`;
  }
  if (turns.length) {
    $("#hear").hidden = !window.speechSynthesis;
    $("#hear").onclick = hear;
    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (Recognition) {
      const dictate = $("#dictate");
      dictate.hidden = false;
      dictate.onclick = () => {
        if (recognition) return recognition.stop();
        if (!confirm("Your browser may send speech to a remote recognition service. Start dictation?")) return;
        recognition = new Recognition();
        recognition.lang = "en-GB";
        recognition.continuous = true;
        recognition.onresult = e => {
          if (locked) return;
          const field = active.querySelector("[name]");
          for (let i=e.resultIndex; i<e.results.length; i++) {
            if (e.results[i].isFinal) field.value = (field.value + " " + e.results[i][0].transcript).trim().slice(0,12000);
          }
          field.dispatchEvent(new Event("input", {bubbles:true}));
        };
        recognition.onerror = () => mic.textContent = "Dictation unavailable. Enter a transcript manually.";
        recognition.onend = () => { recognition = null; dictate.textContent = "Start dictation"; };
        recognition.start();
        dictate.textContent = "Stop dictation";
      };
    }
    const record = $("#record");
    record.hidden = !navigator.mediaDevices?.getUserMedia || !window.AudioContext;
    record.onclick = async () => {
      if (recording) return recording();
      record.disabled = true;
      let stream, ctx;
      try {
        stream = await navigator.mediaDevices.getUserMedia({audio: true});
        if (locked) throw Error();
        ctx = new AudioContext({sampleRate:16000});
        await ctx.resume();
        const source = ctx.createMediaStreamSource(stream);
        const node = ctx.createScriptProcessor(4096, 1, 1);
        const chunks = [];
        node.onaudioprocess = event => {
          const input = event.inputBuffer.getChannelData(0);
          chunks.push(Int16Array.from(input, x => Math.max(-1, Math.min(1, x)) * 32767));
        };
        source.connect(node);
        node.connect(ctx.destination);
        record.textContent = "Stop recording";
        mic.textContent = "Recording locally. Stop to download the WAV.";
        recording = () => {
          node.disconnect();
          source.disconnect();
          stream.getTracks().forEach(t => t.stop());
          ctx.close();
          recording = null;
          const bytes = chunks.reduce((sum, chunk) => sum + chunk.byteLength, 0);
          const head = new DataView(new ArrayBuffer(44));
          const tag = (at, text) => [...text].forEach((char,i) => head.setUint8(at+i,char.charCodeAt(0)));
          tag(0,"RIFF"); tag(8,"WAVEfmt "); tag(36,"data");
          [[4,36+bytes],[16,16],[24,16000],[28,32000],[40,bytes]].forEach(([at,v]) => head.setUint32(at,v,true));
          [[20,1],[22,1],[32,2],[34,16]].forEach(([at,v]) => head.setUint16(at,v,true));
          if (wav) URL.revokeObjectURL(wav);
          wav = URL.createObjectURL(new Blob([head,...chunks], {type:"audio/wav"}));
          $("#download").href = $("#replay").src = wav;
          $("#download").hidden = $("#replay").hidden = false;
          record.textContent = "Record again";
          mic.textContent = "Save this WAV before leaving. A new take replaces it.";
        };
      } catch {
        stream?.getTracks().forEach(t => t.stop());
        ctx?.close();
        mic.textContent = "Recording unavailable. Speak aloud and enter a transcript.";
      } finally { record.disabled = false; }
    };
  }
  function stop() {
    locked = true;
    tracks.forEach(t => t.pause());
    recognition?.stop();
    recording?.();
    window.speechSynthesis?.cancel();
  }
  window.addEventListener("pagehide", stop);
  window.addEventListener("pageshow", e => { if (e.persisted) location.reload(); });
  form.onsubmit = e => {
    if (recording) recording();
    const message = `${progress()} of ${fields.length} answered. Submit and lock ${stage}?`;
    if (!confirm((wav ? "Download your recording before leaving or it will be lost. " : "") + message)) {
      e.preventDefault();
    } else stop();
  };
  function expire() {
    if (locked) return;
    stop();
    if (wav) {
      fields.forEach(f => f.readOnly = true);
      $("#record").hidden = $("#dictate").hidden = true;
      mic.textContent = "Time expired. Download your recording, then continue to results.";
      form.querySelector('[value="finish"]').textContent = "Continue to results";
      form.onsubmit = null;
      fetch(location.href, {headers:{"Accept":"text/html"}}).catch(() => {});
    } else location.replace(location.href);
  }
  function tick() {
    if (locked) return;
    const left = Math.max(0, Math.ceil(total - elapsed()));
    $("#time").textContent = clock(left);
    $("#time").classList.toggle("late", left <= 120);
    if (!left) return expire();
    if (tracks.length) listen();
    if (turns.length) interview();
  }
  tick();
  setInterval(tick, 300);
})();
