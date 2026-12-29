function initProductCarousel() {
  const carousel = document.getElementById("productCarousel");
  if (!carousel) return;

  const mainImage = carousel.querySelector(".carousel-main-image");
  const trigger = carousel.querySelector(".carousel-container");
  const dotsContainer = carousel.querySelector(".carousel-dots");
  const imageData = [...carousel.querySelectorAll("[data-carousel-item]")];
  const images = imageData.length ? imageData : [mainImage];
  const dialog = document.getElementById("productImageOverlay");
  const enlargedImage = document.getElementById("productImageOverlayImage");
  const closeButton = document.getElementById("productImageOverlayClose");
  if (!mainImage || !trigger || !dialog || !enlargedImage || !closeButton) return;

  let currentIndex = 0;
  let timer = null;
  const dots = [];
  const colors = ["lilac", "pink", "uranium"];

  function nextIndexFor(position) {
    for (let offset = 1; offset <= images.length; offset++) {
      const index = (currentIndex + offset) % images.length;
      if (index % 3 === position) return index;
    }
    return null;
  }

  function update() {
    mainImage.src = images[currentIndex].src;
    mainImage.alt = images[currentIndex].alt;
    dots.forEach((dot, position) => {
      const target = nextIndexFor(position);
      dot.disabled = target === null;
      dot.classList.toggle("active", currentIndex % 3 === position);
      if (target !== null) dot.setAttribute("aria-label", `Show image ${target + 1} of ${images.length}`);
      dot.setAttribute("aria-pressed", String(currentIndex % 3 === position));
    });
  }

  function stopPlayback() {
    if (timer !== null) clearInterval(timer);
    timer = null;
  }

  function startPlayback() {
    stopPlayback();
    if (images.length > 1 && !dialog.open) {
      timer = setInterval(() => {
        currentIndex = (currentIndex + 1) % images.length;
        update();
      }, 4000);
    }
  }

  if (dotsContainer) {
    colors.forEach((color, position) => {
      const dot = document.createElement("button");
      dot.type = "button";
      dot.className = `carousel-dot site-preloader__dot site-preloader__dot--${color}`;
      dot.addEventListener("click", () => {
        const target = nextIndexFor(position);
        if (target === null) return;
        currentIndex = target;
        update();
        startPlayback();
      });
      dotsContainer.appendChild(dot);
      dots.push(dot);
    });
  }

  function openDialog() {
    if (dialog.open) return;
    stopPlayback();
    enlargedImage.src = mainImage.currentSrc || mainImage.src;
    enlargedImage.alt = mainImage.alt;
    dialog.showModal();
    closeButton.focus();
  }

  trigger.addEventListener("click", openDialog);
  trigger.addEventListener("keydown", event => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      openDialog();
    }
  });
  closeButton.addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", event => {
    if (event.target === dialog) dialog.close();
  });
  dialog.addEventListener("keydown", event => {
    if (event.key === "Tab") {
      event.preventDefault();
      closeButton.focus();
    }
  });
  dialog.addEventListener("close", () => {
    enlargedImage.removeAttribute("src");
    enlargedImage.alt = "";
    trigger.focus({ preventScroll: true });
    startPlayback();
  });

  update();
  startPlayback();
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initProductCarousel);
} else {
  initProductCarousel();
}
