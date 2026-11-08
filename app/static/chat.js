// Chat page: Enter to send, keep the newest turn in view, tap to reveal English.
(() => {
  const form = document.getElementById("composer");
  const turns = document.getElementById("turns");
  const scrollDown = () => turns?.lastElementChild?.scrollIntoView({ behavior: "smooth", block: "end" });

  if (form) {
    const box = form.querySelector("textarea");
    box.addEventListener("keydown", (e) => {
      // Enter sends; Shift+Enter makes a new line. Ignore Enter while an IME is composing.
      if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
        e.preventDefault();
        if (box.value.trim()) htmx.trigger(form, "submit");
      }
    });
    form.addEventListener("htmx:afterRequest", (e) => {
      if (e.detail.successful && !turns.lastElementChild?.classList.contains("error")) box.value = "";
      box.focus();
    });
  }

  document.addEventListener("htmx:afterSwap", scrollDown);
  document.addEventListener("laoshi:turns-added", scrollDown);
  document.addEventListener("click", (e) => {
    const hidden = e.target.closest(".tap-reveal");
    if (hidden) hidden.classList.add("revealed");
  });
  scrollDown();
})();
