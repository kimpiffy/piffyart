| Date | Bug | Focus | Solution |
|:---|:---|:---|:---|
| 2025-11-29 | Product image upload rejected submitted files | Django/HTML | Separated upload form and endpoint; added multipart encoding. |
| 2025-12-05 | Gmail delivery issue | Email | Moved credentials into environment settings; original resolution unverified. |
| 2026-01-24–2026-02-02 | Digital and About mobile animation conflicts | CSS/JS | Adjusted breakpoints and removed conflicting transforms. |
| 2026-02-14 | Render build failed | Deployment/DB | Corrected database URL handling and PostgreSQL driver configuration. |
| 2026-02-15 | Mobile blobs and dropdown displaced content | CSS/JS | Adjusted positioning and made dropdown overlay content. |
| 2026-03-29 | Art image paths and sizing mismatched | Django/CSS | Corrected asset paths, templates and sizing. |
| 2026-03-30–2026-03-31 | Mobile preloader visibility and timing issues | JS/Video | Adjusted loading logic and MP4/WebM fallback. |
| 2026-04-14 | Creative prompt API failed | API/JS | Revised endpoint and retained fallback prompts; recovery unverified. |
| 2026-08-09 | Industry PDF viewer compatibility issues | HTML/PDF | Added inline fallback and static PDF source. |
| 2026-08-19–2026-08-21 | Mobile spacing, scrolling and navigation issues | CSS/JS | Corrected offsets, breakpoints and scrolling. |
| 2026-09-20 | Duplicate and missing product images | Cloudinary/Django | Uploaded canonical assets and used deterministic image IDs. |
| 2026-11-21 | Render seeding replaced existing images | Django/Media | Prevented replacement of existing product images on Render. |
| 2026-11-27 | Production secret mismatch and unsafe DEBUG fallback | Django/Security | Aligned environment keys, required production secret and disabled DEBUG on Render. |
| 2026-11-27 | Environment files tracked in Git | Git/Security | Updated ignore rules and removed local environment files from index. |
| 2026-11-27 | Static collection failed on missing font | Django/CSS | Removed obsolete Styles publication and its broken font references. |
| 2026-11-27 | Brand guidelines PDF missing | Static files | Restored original PDF from Git history. |
| 2026-12-14 | GET requests changed staff records | Django/Security | Required CSRF-protected POST requests and corrected form payloads. |
| 2026-12-14 | Migrations generated duplicate media | Django/Media | Reused canonical files and preserved existing references. |
| 2026-12-14 | Unsafe duplicate media cleanup | Media | Checked hashes and protected referenced files before approved cleanup. |
| 2026-12-14 | Vulnerable dependencies | Python/Security | Upgraded Django and affected packages. |
| 2026-12-14 | Product retirement could delete order items | Django/DB | Protected historical order items and corrected retirement behavior. |
| 2026-12-14 | Product forms lost errors and accepted invalid prices | Django/Forms | Preserved form errors and validated prices and slugs. |
| 2026-12-14 | Render Blueprint schema rejected legacy fields | Deployment | Identified invalid fields; correction pending before Blueprint sync. |
| 2026-12-15 | Variant forms missing; invalid prices and duplicate names | Django/Forms | Added templates and validated names and resulting prices. |
| 2026-12-15 | Cart accepted unsafe quantities, prices and GET mutations | Django/Cart | Required POST, validated stock and variants, calculated prices server-side. |
| 2026-12-20 | Confirmation obscured and payment status unverified | Stripe/CSS | Corrected modal layout, verified payment and protected order access. |
| 2026-12-20 | Purchased items remained in cart or entire cart was cleared | Django/Cart | Cleared only purchased quantities after verified payment. |
| 2026-12-20 | Missing or duplicate confirmation emails | Stripe/Email | Sent confirmation after verified payment and prevented duplicate orders/emails. |
| 2026-12-20 | Stock overselling and unreliable checkout reconciliation | Stripe/DB | Reserved stock, verified payment totals, preserved order snapshots and reconciled checkout events. |
| 2026-12-21 | Guest cart not merged on login. | Cart ownership | Transfer lines and track purchased quantities. |
| 2026-12-21 | Account pages lacked no-store headers. | Privacy | Add no-cache headers. |
| 2026-12-21 | Customer access to staff pages could loop. | Permissions | Return 403 to signed-in nonstaff. |
| 2026-12-21 | Empty registration omitted errors. | Forms | Bind empty POST data. |
| 2026-12-21 | PostgreSQL seed failed on nullable outer join lock. | Database | Separate locked product query from joined updates/deletes. |
| 2026-12-21 | Unverified registration, unlimited login/reset attempts and request-host reset links. | Authentication | Email-first registration, throttling and canonical origin; correct stale addresses, expiry and cleanup. |
| 2026-12-21 | Verification POST failed CSRF with Origin: null. | Browser security | Preserve token privacy while allowing same-origin POST. |
| 2026-12-28 | Login stripped password spaces | Django/Auth | Preserved submitted passwords and corrected credential input attributes. Production failure cause unconfirmed. |
| 2026-12-28 | Legacy email login failed after reset; staff personal orders inaccessible. | Authentication / ownership | Verify unique legacy email ownership; separate owned order history. |
| 2026-12-28 | Staff customer login redirected to management. | Navigation | Route customer login to owned order history; retain separate staff login. |
| 2026-12-28 | Staff dropdown gap and broken Messages/Newsletter routes. | Navigation | Native dropdown buttons, parent positioning and named routes. |
| 2026-12-28 | Seeding overwrote existing product descriptions and other catalogue fields. | Data integrity | Create missing products only; preserve existing records and media. |
| 2026-12-29 | Missing or inconsistent staff Back links. | Navigation | Named parent routes and shared footer clearance. |
| 2026-12-29 | Staff order layouts cramped on mobile; About orbit oversized in landscape; Community tablet blobs too large. | Responsive CSS | Responsive order cards, smaller orbit and adjusted carousel spacing. |
| 2026-12-29 | Category filter empty and ignored; long product titles overflowed; checkbox oversized; variant controls clipped. | Staff CRUD / CSS | Populate and apply filter; wrap titles, normalise checkbox and stack controls. |
| 2026-12-29 | Category table overflow hid Edit/Delete. | Responsive CSS | Wrap content and stack labelled fields on narrow screens. |
| 2026-12-29 | Mobile order Total/View split; deleted catalogue product caused order detail failure. | Orders | Align controls; display saved purchase title and price with legacy fallback. |
| 2026-12-29 | Long messages and subscriber details overflowed or squeezed short table fields. | Responsive CSS | Wrap long text and preserve readable short fields. |
| 2026-12-29 | Other contact field hidden; no-JS preloader blocked form. | Forms / accessibility | Correct field IDs, retain invalid input and expose no-JS fallback. |
| 2026-12-29 | Contact success dialog hidden from assistive technology; focus and stacking incorrect. | Accessibility | Expose active dialog, trap/restore focus, inert background and correct stacking. |
| 2026-12-29 | Repeated spam submissions. | Contact security | Honeypot, message limit and database-backed rate limits. |
| 2026-12-29 | Product viewer CSS absent and enlarged image stale. | Carousel / modal | Scoped styles, current-image dialog, pause/resume and accessible dismissal. |
| 2026-12-29 | Variant selection showed wrong price and unavailable options. | Pricing / stock | Update selected price, disable unavailable variants; server reprices. |
| 2026-12-29 | Django admin add forms returned 500. | Admin forms | Omit stock_at_load on creation; retain edit protection and price validation. |
| 2026-12-29 | Inconsistent staff permission redirects and unbranded denials. | Access control | Shared staff check; staff login for anonymous, branded 403 for nonstaff. |
| 2026-12-30 | Product viewer sizing and title wrapping on tablets; indicator design inconsistent with final requirements. | Responsive viewer | Reduce touch-tablet image width, wrap titles, one indicator per image. |
| 2026-12-30 | Community large-tablet layout needed correction. | Responsive CSS | Apply tablet blob sizing to large portrait touch viewports. |
| 2026-12-31 | Staff footer text overlapped on tablet | CSS | Reduced footer font size at affected widths and reserved space for Dashboard label; browser regression passed. |
