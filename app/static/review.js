// Review screen: flip the card and keyboard shortcuts.
// Space/Enter = show answer, 1-4 = Again/Hard/Good/Easy.
(() => {
  const card = () => document.querySelector("#review .flashcard");

  function flip() {
    const c = card();
    if (!c || c.dataset.flipped === "true") return false;
    c.dataset.flipped = "true";
    c.querySelector(".rate-3")?.focus({ preventScroll: true });
    return true;
  }

  document.addEventListener("click", (e) => {
    if (e.target.closest("[data-flip]")) flip();
    const hidden = e.target.closest(".tap-reveal");
    if (hidden) hidden.classList.add("revealed");
  });

  document.addEventListener("keydown", (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey || e.target.matches?.("input, textarea, select")) return;
    const c = card();
    if (!c) return;
    if ((e.key === " " || e.key === "Enter") && c.dataset.flipped !== "true") {
      e.preventDefault();
      flip();
    } else if (/^[1-4]$/.test(e.key) && c.dataset.flipped === "true") {
      e.preventDefault();
      c.querySelector(`.rate-${e.key}`)?.click();
    }
  });

  // Block a second rating while the first request is in flight.
  document.addEventListener("htmx:beforeRequest", (e) => {
    const form = e.target.closest?.(".ratings");
    if (!form) return;
    if (form.dataset.busy) { e.preventDefault(); return; }
    form.dataset.busy = "1";
  });
})();
