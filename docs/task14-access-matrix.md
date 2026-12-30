# Task 14 access-control test matrix

Tests ran against fictional records in an isolated database with `DEBUG=False`. Each cell lists **expected / actual** HTTP statuses. Staff GET and POST are shown separately because some endpoints deliberately reject GET or accept read-only POSTs. Anonymous redirects retain the requested URL as `next` and point to the staff login; customer 403s render the branded permission-denied page.

| Endpoint | Anonymous GET, POST | Customer GET, POST | Staff GET, POST |
|---|---|---|---|
| `/shop/manage/products/` | 302, 302 / 302, 302 | 403, 403 / 403, 403 | 200, 200 / 200, 200 |
| `/shop/manage/products/add/` | 302, 302 / 302, 302 | 403, 403 / 403, 403 | 200, 302 / 200, 302 |
| `/shop/manage/products/<id>/edit/` | 302, 302 / 302, 302 | 403, 403 / 403, 403 | 200, 302 / 200, 302 |
| `/shop/manage/products/<id>/delete/` | 302, 302 / 302, 302 | 403, 403 / 403, 403 | 405, 302 / 405, 302 |
| `/shop/manage/products/bulk-delete/` | 302, 302 / 302, 302 | 403, 403 / 403, 403 | 405, 302 / 405, 302 |
| `/shop/manage/products/<id>/duplicate/` | 302, 302 / 302, 302 | 403, 403 / 403, 403 | 405, 302 / 405, 302 |
| `/shop/manage/orders/` | 302, 302 / 302, 302 | 403, 403 / 403, 403 | 200, 200 / 200, 200 |
| `/shop/manage/orders/<id>/` | 302, 302 / 302, 302 | 403, 403 / 403, 403 | 200, 302 / 200, 302 |
| `/shop/manage/products/<id>/images/upload/` | 302, 302 / 302, 302 | 403, 403 / 403, 403 | 405, 302 / 405, 302 |
| `/shop/manage/images/<id>/delete/` | 302, 302 / 302, 302 | 403, 403 / 403, 403 | 405, 302 / 405, 302 |
| `/shop/manage/images/reorder/` | 302, 302 / 302, 302 | 403, 403 / 403, 403 | 405, 200 / 405, 200 |
| `/shop/manage/categories/` | 302, 302 / 302, 302 | 403, 403 / 403, 403 | 200, 200 / 200, 200 |
| `/shop/manage/categories/add/` | 302, 302 / 302, 302 | 403, 403 / 403, 403 | 200, 302 / 200, 302 |
| `/shop/manage/categories/<id>/edit/` | 302, 302 / 302, 302 | 403, 403 / 403, 403 | 200, 302 / 200, 302 |
| `/shop/manage/categories/<id>/delete/` | 302, 302 / 302, 302 | 403, 403 / 403, 403 | 405, 302 / 405, 302 |
| `/shop/manage/variants/add/<id>/` | 302, 302 / 302, 302 | 403, 403 / 403, 403 | 200, 302 / 200, 302 |
| `/shop/manage/variants/<id>/edit/` | 302, 302 / 302, 302 | 403, 403 / 403, 403 | 200, 302 / 200, 302 |
| `/shop/manage/variants/<id>/delete/` | 302, 302 / 302, 302 | 403, 403 / 403, 403 | 405, 302 / 405, 302 |
| `/accounts/dashboard/messages/` | 302, 302 / 302, 302 | 403, 403 / 403, 403 | 200, 200 / 200, 200 |
| `/accounts/dashboard/messages/bulk-delete/` | 302, 302 / 302, 302 | 403, 403 / 403, 403 | 405, 302 / 405, 302 |
| `/accounts/dashboard/messages/<id>/` | 302, 302 / 302, 302 | 403, 403 / 403, 403 | 200, 302 / 200, 302 |
| `/accounts/dashboard/messages/<id>/delete/` | 302, 302 / 302, 302 | 403, 403 / 403, 403 | 200, 302 / 200, 302 |
| `/accounts/dashboard/newsletter/` | 302, 302 / 302, 302 | 403, 403 / 403, 403 | 200, 200 / 200, 200 |
| `/accounts/dashboard/newsletter/export/` | 302, 302 / 302, 302 | 403, 403 / 403, 403 | 200, 200 / 200, 200 |
| `/accounts/dashboard/newsletter/<id>/delete/` | 302, 302 / 302, 302 | 403, 403 / 403, 403 | 200, 302 / 200, 302 |

The shared `/accounts/dashboard/` is intentionally **not staff-only**: anonymous users are redirected to customer login; signed-in customers see only their own order history; staff see the staff dashboard. This preserves existing customer account URLs and login behaviour.

For `/accounts/orders/<id>/`, an authenticated customer's own order returned **200 / 200**; another customer's, a guest's and a nonexistent order returned **404 / 404**. The anonymous request redirects to customer login. Invalid identifiers on staff endpoints were also rejected before object lookup. Existing guest checkout and account tests run in the full suite.

POST matrix requests isolate authorization using Django's normal test client. Separate CSRF-enforced checks returned **403 / 403** for staff POSTs without a token on all listed endpoints; valid tokens did not allow anonymous or customer order updates, and existing tests also exercise valid staff tokens. CSRF middleware can reject a tokenless anonymous POST before the login redirect. Unauthorized POSTs left products, variants, stock, categories, images, orders, messages and subscribers unchanged. Staff POST scenarios ran inside rolled-back transactions.

All staff share the existing `is_staff` management access; these endpoints do not implement per-feature staff roles.
