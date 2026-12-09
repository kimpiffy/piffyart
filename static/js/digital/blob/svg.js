import { escapeHtml } from "../utils.js";

export function makeWarpSVG({ uid, cover, title, initialD, focusY = "Mid", coverZoom = 1 }) {
  const hasCover = !!(cover && String(cover).trim().length);
  const normalizedFocus = typeof focusY === "string" && focusY.trim() ? focusY.trim() : "Mid";
  const yAlign = /^[A-Za-z]+$/.test(normalizedFocus)
    ? normalizedFocus.charAt(0).toUpperCase() + normalizedFocus.slice(1).toLowerCase()
    : "Mid";
  const validYAlign = ["Min", "Mid", "Max"].includes(yAlign) ? yAlign : "Mid";
  const imageSize = 100 * (Number.isFinite(coverZoom) && coverZoom > 0 ? coverZoom : 1);
  const imageOffset = (100 - imageSize) / 2;

  return `
    <svg class="blob-svg" viewBox="0 0 100 100" role="img" aria-label="${escapeHtml(title)}" data-uid="${uid}" xmlns:xlink="http://www.w3.org/1999/xlink">
      <defs>
        <clipPath id="${uid}_clip">
          <path id="${uid}_path" d="${initialD}"></path>
        </clipPath>
      </defs>

      <g clip-path="url(#${uid}_clip)">
        ${hasCover
          ? `<image href="${escapeHtml(cover)}" xlink:href="${escapeHtml(cover)}" x="${imageOffset}" y="${imageOffset}" width="${imageSize}" height="${imageSize}" preserveAspectRatio="xMidY${validYAlign} slice" class="blob-img"></image>`
          : `<rect x="0" y="0" width="100" height="100" fill="rgba(255,255,255,0.12)"></rect>`
        }
        <!-- Purple overlay that hides on hover -->
        <rect x="0" y="0" width="100" height="100" class="blob-shade"></rect>
      </g>

      ${!hasCover
        ? `<text x="50" y="54" text-anchor="middle" fill="rgba(255,255,255,0.85)" font-size="7" font-family="picnic">${escapeHtml(title)}</text>`
        : ""
      }

      <path id="${uid}_outline" d="${initialD}" fill="none" stroke="rgba(255,255,255,0.22)" stroke-width="1.2"></path>
    </svg>
  `;
}
