// Keeps the app unlocked while it is being used, and leaves the page once it locks.
(() => {
  const csrf = document.querySelector('meta[name="csrf-token"]').content;
  let active = false;

  for (const event of ["pointerdown", "pointermove", "keydown", "scroll"]) {
    addEventListener(event, () => { active = true; }, { passive: true });
  }

  async function beat() {
    const body = new URLSearchParams({ active: active ? "1" : "0", csrf_token: csrf });
    active = false;
    try {
      const response = await fetch("/heartbeat", { method: "POST", body });
      if (response.status !== 204) location.reload();
    } catch {
      // The app is not running. Keep the page, so unsaved text is not lost.
    }
  }

  setInterval(beat, 30_000);
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) beat();
  });
})();

// Drag and drop to reorder a list. The server saves the order and returns the section.
htmx.onLoad(() => {
  for (const list of document.querySelectorAll("[data-reorder-url]")) {
    if (Sortable.get(list)) continue;
    Sortable.create(list, {
      animation: 150,
      ghostClass: "opacity-30",
      // Firefox cannot start its built-in dragging on a button.
      forceFallback: true,
      fallbackTolerance: 5,
      // On touch screens, hold first, so that swiping still scrolls.
      delay: 200,
      delayOnTouchOnly: true,
      onEnd({ oldIndex, newIndex }) {
        if (oldIndex === newIndex) return;
        htmx.ajax("POST", list.dataset.reorderUrl, {
          source: list,
          target: list.closest("section"),
          swap: "outerHTML",
          values: { id: [...list.children].map((item) => item.dataset.id) },
        });
      },
    });
  }
});

// Sections reload when another one changes. Not while a form is open in them, though:
// that would lose what is being typed.
document.body.addEventListener("htmx:beforeRequest", (event) => {
  const { elt } = event.detail;
  if (elt.matches("section") && elt.querySelector("form")) event.preventDefault();
});
