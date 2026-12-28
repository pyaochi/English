const root = document.documentElement;
const menu = document.querySelector("#menu");
const profile = document.querySelector(".profile");
function navigation(open) {
  root.classList.toggle("show", open);
  menu.setAttribute("aria-expanded", String(open));
  document.querySelector("aside").inert = !open && mobile.matches;
  document.querySelector("main").inert = open;
  document.querySelector("header").inert = open;
  if (open) document.querySelector(".brand").focus();
}
const mobile = matchMedia("(max-width: 960px)");
mobile.addEventListener("change", () => navigation(false));
navigation(false);
menu.onclick = () => navigation(true);
document.querySelector(".shade").onclick = () => navigation(false);
document.addEventListener("keydown", event => {
  if (event.key === "Escape") {
    profile.open = false;
    if (root.classList.contains("show")) {
      navigation(false);
      menu.focus();
    }
  }
});
document.addEventListener("click", event => {
  if (!profile.contains(event.target)) profile.open = false;
});
try { root.classList.toggle("dark", localStorage.theme === "dark"); } catch {}
document.querySelectorAll(".theme").forEach(button => {
  button.onclick = () => {
    const dark = root.classList.toggle("dark");
    try { localStorage.theme = dark ? "dark" : "light"; } catch {}
  };
});
const listen = document.querySelector("#listen");
if (listen) listen.onclick = () => {
  const status = document.querySelector("#audio-status");
  const fallback = () => { status.textContent = "Audio unavailable. Open the transcript below."; };
  if (!window.speechSynthesis) return fallback();
  if (speechSynthesis.speaking) return;
  const voice = new SpeechSynthesisUtterance(document.querySelector("blockquote").textContent);
  voice.lang = "en-GB";
  voice.rate = 0.85;
  voice.onerror = fallback;
  voice.onend = () => { status.textContent = ""; };
  status.textContent = "Playing…";
  speechSynthesis.speak(voice);
};
