document.addEventListener("DOMContentLoaded", () => {
  const modal = document.getElementById("contactModal");
  if (!modal || modal.dataset.hasMessages !== "true") return;

  const closeBtn = document.getElementById("contactModalClose");
  const fallbackFocus = document.querySelector(".contact-form .contact-btn");
  const previousFocus = document.activeElement;
  const returnFocus = previousFocus instanceof HTMLElement && previousFocus !== document.body
    ? previousFocus : fallbackFocus;
  const background = [];

  function focusableControls() {
    return [...modal.querySelectorAll(
      'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), ' +
      'textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
    )].filter(element => element.getClientRects().length && !element.closest("[inert]"));
  }

  requestAnimationFrame(() => {
    for (let child = modal; child.parentElement; child = child.parentElement) {
      for (const sibling of child.parentElement.children) {
        if (sibling !== child && !sibling.hasAttribute("inert")) {
          sibling.setAttribute("inert", "");
          background.push(sibling);
        }
      }
      if (child.parentElement === document.body) break;
    }

    modal.removeAttribute("inert");
    modal.removeAttribute("aria-hidden");
    modal.classList.add("is-active");
    document.documentElement.classList.add("no-scroll");
    document.body.classList.add("no-scroll");
    document.body.style.overflow = "hidden";
    closeBtn.focus();
  });

  function closeModal() {
    if (!modal.classList.contains("is-active")) return;
    modal.classList.remove("is-active");
    background.forEach(element => element.removeAttribute("inert"));
    if (returnFocus && returnFocus.isConnected) returnFocus.focus({ preventScroll: true });
    if (modal.contains(document.activeElement) && fallbackFocus) {
      fallbackFocus.focus({ preventScroll: true });
    }
    modal.setAttribute("inert", "");
    modal.setAttribute("aria-hidden", "true");
    document.documentElement.classList.remove("no-scroll");
    document.body.classList.remove("no-scroll");
    document.body.style.overflow = "";
    window.setTimeout(() => modal.remove(), 400);
  }

  closeBtn.addEventListener("click", closeModal);
  modal.addEventListener("click", event => {
    if (event.target === modal) closeModal();
  });
  document.addEventListener("focusin", event => {
    if (modal.classList.contains("is-active") && !modal.contains(event.target)) {
      closeBtn.focus();
    }
  });
  document.addEventListener("keydown", event => {
    if (!modal.classList.contains("is-active")) return;
    if (event.key === "Escape") {
      event.preventDefault();
      closeModal();
    } else if (event.key === "Tab") {
      const controls = focusableControls();
      const first = controls[0];
      const last = controls[controls.length - 1];
      if (!first) {
        event.preventDefault();
        return;
      }
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    }
  });
});
