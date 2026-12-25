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
