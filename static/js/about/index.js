// static/js/about/index.js
import { $ } from "./utils.js";
import { injectWobbleFilter } from "./wobbleFilter.js";
import { createOverlay } from "./overlay.js";
import { createPortraitController } from "./portrait.js";
import { createOrbitController } from "./orbit.desktop.js";
import { createMobileStaticController } from "./orbit.mobile.static.js"; // NEW

document.addEventListener("DOMContentLoaded", () => {
  const stage = $("aboutStage");
  const portraitBlob = $("portraitBlob");
  const wordsLayer = $("aboutWords");

  if (!stage || !portraitBlob || !wordsLayer) return;

  // URLs from template dataset
  const routes = {
    art: stage.dataset.urlArt,
    digital: stage.dataset.urlDigital,
    community: stage.dataset.urlCommunity,
    shop: stage.dataset.urlShop,
    contact: stage.dataset.urlContact,
    cv: stage.dataset.urlCv,
  };

  injectWobbleFilter();

  const overlay = createOverlay({
    overlay: $("overlay"),
    backdrop: $("overlayBackdrop"),
    closeBtn: $("overlayClose"),
    content: $("overlayContent"),
  });

  const zodiacDialog = $("zodiacDialog");
  const zodiacClose = $("zodiacClose");
  let zodiacTrigger = null;
  $("overlayContent").addEventListener("click", event => {
    const trigger = event.target.closest(".bio-zodiac");
    if (!trigger) return;
    zodiacTrigger = trigger;
    zodiacDialog.classList.toggle("is-pointer-opened", event.detail > 0);
    zodiacDialog.showModal();
    zodiacClose.focus();
  });
  zodiacClose.addEventListener("click", () => zodiacDialog.close());
  zodiacDialog.addEventListener("keydown", event => {
    zodiacDialog.classList.remove("is-pointer-opened");
    if (event.key === "Escape") event.stopPropagation();
  });
  zodiacDialog.addEventListener("close", () => {
    if (zodiacTrigger?.isConnected) zodiacTrigger.focus();
  });

  const portrait = createPortraitController(portraitBlob);
  portrait.mount();

  const mq = window.matchMedia("(max-width: 767px)");
  let controller = null;

  function mountByMode() {
    controller?.destroy?.();
    controller = null;

    if (mq.matches) {
      // MOBILE: no orbit animation, static corner tags (CSS positions them)
      controller = createMobileStaticController({
        overlay,
        routes,
        wordsLayer,
      });
    } else {
      // TABLET/DESKTOP: orbit animation
      controller = createOrbitController({
        stage,
        overlay,
        routes,
        wordsLayer,
      });
    }

    controller?.mount?.();
  }

  mountByMode();
  mq.addEventListener("change", mountByMode);
});
