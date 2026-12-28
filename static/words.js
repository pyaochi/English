document.querySelectorAll("[data-say]").forEach(button => {
  button.addEventListener("click", () => {
    const unavailable = () => {
      button.textContent = "Audio unavailable — use IPA";
      button.disabled = true;
    };
    if (!window.speechSynthesis) return unavailable();
    speechSynthesis.cancel();
    const voice = new SpeechSynthesisUtterance(button.dataset.say);
    voice.lang = "en-GB";
    voice.rate = 0.85;
    voice.onerror = event => {
      if (!["interrupted", "canceled"].includes(event.error)) unavailable();
    };
    speechSynthesis.speak(voice);
  });
});
const deck = [...document.querySelectorAll(".flip-card")];
deck.forEach((card, i) => {
  const reveal = card.querySelector(".reveal");
  reveal.onclick = () => {
    reveal.hidden = true;
    card.querySelector(".back").hidden = false;
    card.querySelector("[data-rate]").focus();
  };
  card.querySelectorAll("[data-rate]").forEach(button => {
    button.onclick = () => {
      card.querySelector("input").value = button.dataset.rate;
      if (!deck[i+1]) return document.querySelector("#round").requestSubmit();
      card.hidden = true;
      deck[i+1].hidden = false;
      document.querySelector("#card-count").textContent = i+2;
      deck[i+1].querySelector(".reveal").focus();
    };
  });
});
const matches = [...document.querySelectorAll(".match-row select")];
matches.forEach(select => select.onchange = () => {
  const used = new Set(matches.map(field => field.value));
  for (const field of matches) {
    for (const option of field.options) {
      option.disabled = Boolean(option.value && field.value !== option.value && used.has(option.value));
    }
  }
});
