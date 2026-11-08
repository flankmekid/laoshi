// Shared audio playback: ▶ buttons and window.laoshiAudio for other scripts.
// One <audio> element is reused and "unlocked" on the first tap, so iOS Safari allows
// later playback that starts after a network request (outside the tap handler).
(() => {
  const voiceOn = document.body.dataset.voice === "1";
  const player = new Audio();
  player.preload = "auto";
  let unlocked = false;
  const SILENCE = "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAESsAACJWAAACABAAZGF0YQAAAAA=";

  function unlock() {
    if (unlocked) return;
    unlocked = true;
    player.src = SILENCE;
    player.play().then(() => player.pause()).catch(() => {});
  }

  // Resolves when playback actually starts (so callers can measure latency).
  function play(url) {
    return new Promise((resolve, reject) => {
      const done = () => { player.removeEventListener("error", fail); resolve(); };
      const fail = () => { player.removeEventListener("playing", done); reject(new Error("audio failed")); };
      player.addEventListener("playing", done, { once: true });
      player.addEventListener("error", fail, { once: true });
      player.src = url;
      player.play().catch(fail);
    });
  }

  function showPlayButtons(root = document) {
    if (!voiceOn) return;
    root.querySelectorAll?.(".play[data-tts]").forEach((b) => { b.hidden = false; });
  }

  document.addEventListener("pointerdown", unlock, { once: true, capture: true });
  document.addEventListener("keydown", unlock, { once: true, capture: true });
  document.addEventListener("click", (e) => {
    const b = e.target.closest(".play[data-tts]");
    if (!b) return;
    b.disabled = true;
    play(b.dataset.tts).catch(() => {}).finally(() => { b.disabled = false; });
  });
  document.addEventListener("htmx:afterSwap", (e) => showPlayButtons(e.target));
  document.addEventListener("laoshi:turns-added", () => showPlayButtons());
  showPlayButtons();

  window.laoshiAudio = { play, unlock, voiceOn, stop: () => player.pause() };
})();
