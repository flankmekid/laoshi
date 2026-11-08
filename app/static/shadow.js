// Shadowing page: play the target sentence, record the repeat, show the comparison.
(() => {
  const card = document.getElementById("shadow-card");
  if (!card || !window.laoshiRecorder || !window.laoshiAudio) return;
  const voiceOn = window.laoshiAudio.voiceOn && window.laoshiRecorder.supported;

  function setup(autoplay) {
    const target = card.querySelector(".shadow-target");
    if (!target) return;
    const btn = target.querySelector(".shadow-ptt");
    const status = target.querySelector(".shadow-status");
    const results = target.querySelector(".shadow-results");
    const say = (m) => { status.textContent = m; };
    if (!voiceOn) {
      say(window.laoshiAudio.voiceOn ? "Recording needs HTTPS (or localhost)." : "Voice is off on the server.");
      return;
    }
    btn.hidden = false;
    if (autoplay) window.laoshiAudio.play(target.dataset.audio).catch(() => {});

    window.laoshiRecorder.attach(btn, {
      onStatus: say,
      onClip: async (blob) => {
        btn.disabled = true;
        say("Checking…");
        const form = new FormData();
        form.append("audio", blob, window.laoshiRecorder.fileName(blob));
        try {
          const r = await fetch(`/api/shadow/${target.dataset.turn}`, { method: "POST", body: form });
          const data = await r.json().catch(() => ({ error: `Server error (${r.status})` }));
          if (!r.ok) { say(data.error || "Something went wrong."); return; }
          results.insertAdjacentHTML("afterbegin", data.html);
          say(data.perfect ? "Perfect match. Try a new sentence, or say it again." : "Listen again and repeat.");
        } catch (err) {
          say("Network error: " + err.message);
        } finally {
          btn.disabled = false;
        }
      },
    });
  }

  // A new sentence arrives through HTMX (the "New sentence" button) and plays at once;
  // that click counts as the user gesture that allows playback.
  card.addEventListener("htmx:afterSwap", () => setup(true));
  setup(false);
})();
