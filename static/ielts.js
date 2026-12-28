(() => {
  const pace = document.querySelector(".prep .pace");
  if (!pace) return;
  pace.hidden = false;
  const clock = pace.querySelector("strong");
  const initial = clock.textContent;
  let timer;
  pace.querySelectorAll("[data-time]").forEach(button => {
    button.onclick = () => {
      clearInterval(timer);
      const end = Date.now() + Number(button.dataset.time) * 60000;
      const tick = () => {
        const left = Math.max(0, Math.ceil((end - Date.now()) / 1000));
        clock.textContent = left ? `${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}` : "Time’s up";
        if (!left) clearInterval(timer);
      };
      timer = setInterval(tick, 500);
      tick();
    };
  });
  pace.querySelector("[data-reset]").onclick = () => {
    clearInterval(timer);
    clock.textContent = initial;
  };
  const words = document.getElementById("words");
  if (words) {
    const field = words.previousElementSibling;
    const count = () => {
      const tokens = field.value.match(/[\p{L}\p{N}]+(?:[’'-][\p{L}\p{N}]+)*/gu);
      words.textContent = `${tokens?.length || 0} words`;
    };
    field.oninput = count;
    count();
  }
  const button = document.getElementById("record");
  if (!button || !navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) return;
  const player = document.getElementById("playback");
  const status = document.getElementById("mic");
  let recorder, stream, stop;
  button.hidden = false;
  const release = () => {
    clearTimeout(stop);
    stream?.getTracks().forEach(track => track.stop());
    button.textContent = "Record answer";
    button.disabled = false;
  };
  window.addEventListener("pagehide", release);
  button.onclick = async () => {
    button.disabled = true;
    if (recorder?.state === "recording") {
      recorder.stop();
      return;
    }
    try {
      player.pause();
      stream = await navigator.mediaDevices.getUserMedia({audio:true});
      recorder = new MediaRecorder(stream);
      const chunks = [];
      recorder.ondataavailable = event => chunks.push(event.data);
      recorder.onstop = () => {
        release();
        if (player.src) URL.revokeObjectURL(player.src);
        player.src = URL.createObjectURL(new Blob(chunks, {type: recorder.mimeType}));
        player.hidden = false;
        status.textContent = "Replay your take below. A new recording replaces it.";
      };
      recorder.start();
      button.disabled = false;
      button.textContent = "Stop recording";
      status.textContent = "Recording locally · Stops after five minutes";
      stop = setTimeout(() => recorder.stop(), 300000);
    } catch {
      release();
      status.textContent = "Microphone unavailable. Practise aloud and type notes below.";
    }
  };
})();
