// static/js/about/orbit.mobile.static.js
import { escapeHtml } from "./utils.js";
import { BIO_TEXT, BIO_ZODIAC, NAV_ORDER } from "./config.js";

export function createMobileStaticController({ overlay, routes, wordsLayer }) {
  const nodes = [...wordsLayer.querySelectorAll(".about-word")];
  const byKey = new Map(nodes.map((el) => [el.dataset.key, el]));
  const ordered = NAV_ORDER.map((k) => byKey.get(k)).filter(Boolean);

  /* -----------------------------
     Wobble (no transform conflicts)
     - Mobile uses CSS positioning
     - Wobble animates a child span
     ----------------------------- */
  function ensureWobbleSpan(el) {
    if (el.querySelector(".wobble-span")) return;
    const s = document.createElement("span");
    s.className = "wobble-span";
    s.textContent = el.textContent;
    el.textContent = "";
    el.appendChild(s);
  }

  function wobble(el) {
    el.classList.remove("is-wobbling");
    void el.offsetWidth; // restart animation
    el.classList.add("is-wobbling");
  }

  function openBio() {
    const [bioFirst, bioSecond] = BIO_TEXT.split("\n");
    const contactHref = routes?.contact || "/contact/";
    const cvHref = routes?.cv || "#";
    const cvLink =
      cvHref && cvHref !== "#"
        ? `
          <a class="btn project-cta lilac"
             href="${escapeHtml(cvHref)}"
             target="_blank" rel="noopener noreferrer"
             style="font-family: picnic; font-size: 2rem; text-decoration:none;">
            cv
          </a>`
        : "";

    overlay.open(
      `
      <h2 class="bio-modal-title" style="font-family: picnic; font-size: 3rem; margin:0 0 1rem 0; text-align:center;">i'm kim</h2>
      ${BIO_ZODIAC}
      <p class="bio-modal-copy" style="display:block; width:100%; max-width:100%; margin:0 auto 1rem auto; padding:0; box-sizing:border-box; opacity:.85; line-height:1.4; white-space:pre-line; text-align:center;">
        ${escapeHtml(bioFirst)}<b class="bio-portrait-comma">, </b><b class="bio-other-break">\n</b>${escapeHtml(bioSecond)}
      </p>
      <div style="display:flex; gap:6px; justify-content:center; flex-wrap:wrap; margin-top: 12px;">
        ${cvLink}
        <a class="btn project-cta lilac"
           href="${escapeHtml(contactHref)}"
           style="font-family: picnic; font-size: 2rem; text-decoration:none;">
          contact
        </a>
      </div>
      `,
      { reason: "bio" }
    );
  }

  function navigateTo(key) {
    const href =
      key === "art"
        ? routes?.art
        : key === "digital"
        ? routes?.digital
        : key === "community"
        ? routes?.community
        : key === "shop"
        ? routes?.shop
        : null;

    if (href) window.location.assign(href);
  }

  function mount() {
    // Ensure no leftover orbit transforms if resized down from desktop
    ordered.forEach((el) => {
      ensureWobbleSpan(el);

      // Clean any desktop styles
      el.style.transform = "";
      el.style.filter = "";
      el.style.opacity = "1";

      // Wobble triggers
      el.addEventListener("pointerdown", () => wobble(el), { passive: true });
      el.addEventListener("mouseenter", () => wobble(el));
      el.addEventListener("animationend", (e) => {
        if (e.animationName === "navWobbleTouch") el.classList.remove("is-wobbling");
      });

      // Click behaviour
      el.addEventListener("click", (event) => {
        const key = el.dataset.key;
        if (key === "shop") {
          if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
          event.preventDefault();
        }
        if (key === "bio") openBio();
        else navigateTo(key);
      });
    });
  }

  function destroy() {
    // minimal for now
  }

  return { mount, destroy };
}
