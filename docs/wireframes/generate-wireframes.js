// Generate retrospective wireframes using the existing project's visual conventions.
// Run from the repository root: node docs/wireframes/generate-wireframes.js
const fs = require("node:fs");
const path = require("node:path");
const sharp = require("sharp");

const output = path.join(__dirname, "webp");
const ink = "#171717";
const mid = "#888888";
const fill = "#ebebeb";
const surface = "#f7f7f7";
const escape = value => String(value).replace(/[&<>"']/g, character => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&apos;",
})[character]);

class Wireframe {
  constructor(mobile, caption, options = {}) {
    this.mobile = mobile;
    this.long = Boolean(options.long);
    this.width = mobile ? (this.long ? 1000 : 800) : 1420;
    this.height = mobile ? (this.long ? 2190 : 1300) : (this.long ? 1496 : options.modal ? 1032 : 1020);
    this.x = mobile ? (this.width - 552) / 2 : 40;
    this.y = 40;
    this.w = mobile ? 552 : 1340;
    this.footerY = mobile ? (this.long ? 1910 : 1020) : (this.long ? 1290 : 810);
    this.footerHeight = mobile ? 160 : 102;
    this.caption = caption;
    this.elements = [];
    this.id = 0;
    this.rect(0, 0, this.w, this.footerY + this.footerHeight, surface, 3, 8);
    if (!options.expanded) this.hamburger();
  }

  add(markup) { this.elements.push(markup); }
  rect(x, y, w, h, color = fill, stroke = 2, radius = 0) {
    this.add(`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${radius}" fill="${color}" stroke="${ink}" stroke-width="${stroke}"/>`);
  }
  line(x1, y1, x2, y2, color = ink, width = 2, dash = "") {
    this.add(`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${color}" stroke-width="${width}"${dash ? ` stroke-dasharray="${dash}"` : ""}/>`);
  }
  text(x, y, value, size = 27, anchor = "start", color = ink, weight = "normal") {
    this.add(`<text x="${x}" y="${y}" text-anchor="${anchor}" font-family="Arial, sans-serif" font-size="${size}" font-weight="${weight}" fill="${color}">${escape(value)}</text>`);
  }
  paragraph(x, y, width, count = 3, step = 25) {
    for (let i = 0; i < count; i++) this.line(x, y + i * step, x + width * (i === count - 1 ? 0.66 : 1), y + i * step, mid, 2);
  }
  hamburger() {
    for (const y of [52, 76, 100]) this.line(44, y, 116, y, ink, 6);
  }
  heading(value, y = 172) { this.text(this.w / 2, y, value, this.mobile ? 38 : 44, "middle"); }
  image(x, y, w, h, radius = 20) {
    this.rect(x, y, w, h, fill, 3, radius);
    this.line(x + 10, y + 10, x + w - 10, y + h - 10, mid, 2);
    this.line(x + w - 10, y + 10, x + 10, y + h - 10, mid, 2);
  }
  input(x, y, w, h, label, size = 23) {
    this.rect(x, y, w, h, fill, 2, 12);
    this.text(x + 16, y + Math.min(h / 2 + size / 3, 37), label, size);
  }
  button(x, y, w, h, label, size = 25) {
    this.rect(x, y, w, h, fill, 2, Math.min(20, h / 3));
    this.text(x + w / 2, y + h / 2 + size / 3, label, size, "middle");
  }
  check(x, y, label, size = 22) {
    this.rect(x, y, 20, 20, "none", 2);
    this.text(x + 30, y + 19, label, size);
  }
  close(x, y) {
    this.line(x - 9, y - 9, x + 9, y + 9, ink, 4);
    this.line(x + 9, y - 9, x - 9, y + 9, ink, 4);
  }
  back(y = this.footerY - 30) { this.text(this.w / 2, y, "Go back", 28, "middle"); }
  modal(x, y, w, h, title) {
    this.rect(x, y, w, h, "#e5e5e5", 4, 28);
    this.close(x + w - 38, y + 35);
    this.text(x + w / 2, y + 90, title, this.mobile ? 35 : 42, "middle");
  }
  scroll(x, top, bottom) {
    this.line(x, top, x, bottom, ink, 2, "10 8");
    this.line(x, bottom, x - 8, bottom - 13, ink, 2);
    this.line(x, bottom, x + 8, bottom - 13, ink, 2);
  }
  blob(x, y, w, h) {
    const id = `blob-${this.id++}`;
    const shape = "M 50 3 C 78 7 96 4 98 32 C 104 61 85 76 74 94 C 59 105 38 93 23 84 C 3 73 -4 57 4 37 C 10 14 26 -1 50 3 Z";
    this.add(`<g transform="translate(${x} ${y}) scale(${w / 100} ${h / 100})"><defs><clipPath id="${id}"><path d="${shape}"/></clipPath></defs><path d="${shape}" fill="${fill}" stroke="${ink}" stroke-width="3" vector-effect="non-scaling-stroke"/><g clip-path="url(#${id})"><line x1="0" y1="0" x2="100" y2="100" stroke="${mid}" stroke-width="2" vector-effect="non-scaling-stroke"/><line x1="100" y1="0" x2="0" y2="100" stroke="${mid}" stroke-width="2" vector-effect="non-scaling-stroke"/></g></g>`);
  }
  svg() {
    this.rect(0, this.footerY, this.w, this.footerHeight, fill, 3);
    this.text(this.w / 2, this.footerY + this.footerHeight / 2 + 13, "FOOTER", 38, "middle");
    const note = `${this.caption} — ${this.mobile ? "mobile" : "desktop"}`;
    return `<svg xmlns="http://www.w3.org/2000/svg" width="${this.width}" height="${this.height}" viewBox="0 0 ${this.width} ${this.height}"><rect width="100%" height="100%" fill="white"/><g transform="translate(${this.x} ${this.y})">${this.elements.join("")}</g><text x="${this.width / 2}" y="${this.height - 30}" text-anchor="middle" font-family="Arial, sans-serif" font-size="25" fill="#666">${escape(note)}</text></svg>`;
  }
}

function nav(w, expandedWork) {
  const left = 44;
  w.close(75, 75);
  const entries = expandedWork ? ["About", "Work", "   Art", "   Digital", "   Community", "Shop", "Contact"] : ["About", "Work", "Shop", "Contact"];
  entries.forEach((value, i) => w.text(left + (value.startsWith(" ") ? 28 : 0), 170 + i * 58, value.trim(), 28));
}

function contact(w, variant) {
  const m = w.mobile;
  w.heading("Contact", m ? 170 : 160);
  if (m) {
    const names = ["Full name", "Location", "Email", "Phone number", "Query related to"];
    names.forEach((name, i) => {
      const y = 205 + i * 100;
      w.input(45, y, 462, 55, name);
      if (variant === "validation" && [0, 2, 4].includes(i)) w.text(50, y + 77, "Required", 19);
    });
    w.input(45, 705, 462, 135, variant === "return" ? "Message: return enquiry" : "Message");
    if (variant === "validation") w.text(50, 861, "Required", 19);
    w.check(45, 890, "Newsletter");
    w.button(180, 945, 192, 52, "Send");
  } else {
    const x = 340, width = 320;
    [["Full name", "Location"], ["Email", "Phone number"]].forEach((row, i) => row.forEach((label, j) => {
      const y = 205 + i * 125;
      w.input(x + j * 340, y, width, 60, label);
      if (variant === "validation" && j === 0) w.text(x, y + 83, "Required", 20);
    }));
    w.input(x, 455, 660, 60, "Query related to");
    if (variant === "validation") w.text(x, 538, "Required", 20);
    w.input(x, 565, 660, 115, variant === "return" ? "Message: return enquiry" : "Message");
    w.check(x, 710, "Newsletter");
    w.button(820, 705, 180, 52, "Send");
  }
}

function contactSuccess(w) {
  const m = w.mobile, x = m ? 40 : 270, y = m ? 270 : 245, width = m ? 472 : 800;
  w.modal(x, y, width, m ? 370 : 340, "Thank you");
  w.paragraph(x + 60, y + 155, width - 120, 3, 28);
  w.text(x + width / 2, y + 290, "Social links", 25, "middle");
}

function delivery(w) {
  const m = w.mobile, x = m ? 45 : 285, width = m ? 462 : 770;
  w.heading("Delivery & Returns", 170);
  const blocks = m ? [235, 375, 515, 655, 795] : [230, 355, 480, 605];
  const labels = ["UK delivery", "Cancellation & returns", "Refunds", "Faulty goods", "Cancellation form"];
  blocks.forEach((y, i) => {
    w.text(x, y, labels[i], 26);
    w.paragraph(x, y + 27, width, 3, 18);
  });
  if (!m) w.text(x, 745, "Cancellation form / contact form", 23);
  w.scroll(m ? 520 : 1290, 230, w.footerY - 35);
}

function horoscope(w) {
  const m = w.mobile, x = m ? 45 : 300, width = m ? 462 : 740;
  w.close(w.w - 45, 65);
  ["Aquarius", "Taurus", "Virgo"].forEach((sign, i) => {
    const y = 180 + i * (m ? 265 : 195);
    w.text(x, y, sign, 34);
    w.paragraph(x, y + 38, width, m ? 5 : 4, 23);
  });
}

function imageViewer(w, project) {
  const m = w.mobile;
  const x = m ? 50 : 375, y = m ? 225 : 125, width = m ? 452 : 590, height = m ? 550 : 590;
  w.image(x, y, width, height, project ? 34 : 24);
  w.close(x + width - 32, y + 34);
}

function basket(w, unavailable = false) {
  const m = w.mobile;
  w.heading("Your cart", 170);
  if (unavailable) {
    w.rect(m ? 40 : 390, 195, m ? 472 : 560, 55, "#e4e4e4", 2, 20);
    w.text(w.w / 2, 230, "Checkout unavailable", 23, "middle");
  }
  if (m) {
    w.image(45, 275, 96, 96, 10);
    w.text(165, 310, "Product / size", 25);
    w.text(165, 345, "£ Price", 24);
    w.text(45, 425, "Quantity", 23);
    w.text(300, 425, "Total", 23);
    w.input(45, 445, 105, 50, "1");
    w.text(300, 479, "£ Price", 24);
    w.button(45, 515, 135, 47, "Update", 21);
    w.button(195, 515, 135, 47, "Remove", 21);
    w.line(45, 595, 507, 595, mid);
    w.text(276, 650, "Subtotal: £ Price", 24, "middle");
    w.text(276, 700, "Delivery: £ Price", 24, "middle");
    w.text(276, 755, "Total: £ Price", 30, "middle");
    w.text(276, 805, "Delivery & returns", 21, "middle");
    w.button(155, 840, 240, 58, "Checkout");
    w.back(962);
  } else {
    const top = 295;
    [["Product", 125], ["Quantity", 650], ["Total", 860], ["Actions", 1080]].forEach(([s, x]) => w.text(x, top, s, 24));
    w.image(125, 320, 95, 95, 10);
    w.text(240, 370, "Product / size", 24);
    w.input(650, 330, 100, 50, "1");
    w.text(860, 364, "£ Price", 24);
    w.button(1030, 330, 120, 48, "Update", 20);
    w.button(1165, 330, 120, 48, "Remove", 20);
    w.text(670, 495, "Subtotal: £ Price", 25, "middle");
    w.text(670, 545, "Delivery: £ Price", 25, "middle");
    w.text(670, 595, "Total: £ Price", 31, "middle");
    w.text(670, 635, "Delivery & returns", 21, "middle");
    w.button(550, 660, 240, 58, "Checkout");
    w.back(785);
  }
}

function confirmation(w, pending) {
  const m = w.mobile, x = m ? 35 : 300, y = m ? 235 : 180, width = m ? 482 : 740;
  w.modal(x, y, width, m ? 560 : 480, pending ? "Confirmation pending" : "Thank you");
  w.paragraph(x + 55, y + 130, width - 110, 2, 24);
  if (pending) {
    w.text(x + width / 2, y + 280, "Continue shopping", 26, "middle");
  } else {
    w.text(x + 55, y + 225, "Order #", 24);
    w.text(x + 55, y + 275, "Item / quantity / price", 24);
    w.line(x + 55, y + 300, x + width - 55, y + 300, mid);
    w.text(x + 55, y + 345, "Delivery", 24);
    w.text(x + 55, y + 390, "Total", 26);
    w.text(x + width / 2, y + 445, "Continue shopping", 25, "middle");
  }
}

function product(w, variant) {
  const m = w.mobile;
  w.heading("Product title", 170);
  if (variant === "added") {
    w.rect(m ? 70 : 440, 190, m ? 412 : 460, 45, "#e4e4e4", 2, 20);
    w.text(w.w / 2, 220, "Added to cart", 22, "middle");
  }
  if (m) {
    w.image(70, 260, 412, 360);
    w.paragraph(80, 675, 392, 2);
    w.text(276, 755, "£ Price", 28, "middle");
    w.text(276, 805, variant === "sold" ? "Sold out" : "Select size / price", 25, "middle");
    w.text(276, 855, "Add to cart", 27, "middle");
    w.back(955);
  } else {
    w.image(120, 230, 530, 500);
    w.paragraph(740, 300, 440, 3);
    w.text(960, 440, "£ Price", 30, "middle");
    w.text(960, 495, variant === "sold" ? "Sold out" : "Select size / price", 25, "middle");
    w.text(960, 560, "Add to cart", 28, "middle");
    w.back(785);
  }
}

function statusPage(w, title, action = "Back to login") {
  const m = w.mobile, width = m ? 462 : 560, x = (w.w - width) / 2;
  w.heading(title, m ? 190 : 170);
  w.paragraph(x, m ? 245 : 230, width, 3, 24);
  w.text(x, m ? 350 : 330, action, 24);
}

function emailState(w, state) {
  const m = w.mobile, width = m ? 462 : 560, x = (w.w - width) / 2;
  w.heading(state === "sent" ? "Check your email" : state === "invalid" ? "Link unavailable" : "Verify account email", 180);
  w.paragraph(x, 235, width, 3, 24);
  if (state === "request") {
    w.input(x, 330, width, 58, "Email");
    w.button(x + width - 170, 415, 170, 54, "Send");
    w.text(x, 515, "Back to login", 23);
  } else if (state === "confirm") {
    w.button(x + width - 170, 330, 170, 54, "Confirm");
  } else {
    w.text(x, 350, state === "invalid" ? "Request another link" : "Back to login", 24);
  }
}

function dashboard(w) {
  const m = w.mobile;
  w.heading("Dashboard", 175);
  if (m) {
    [["Shop", ["Products", "Categories", "Orders"]], ["Contact", ["Messages", "Newsletter"]]].forEach(([title, links], i) => {
      const y = 250 + i * 250;
      w.text(w.w / 2, y, title, 30, "middle");
      links.forEach((label, j) => w.text(w.w / 2, y + 55 + j * 50, label, 25, "middle"));
    });
    w.text(w.w / 2, 800, "My order history", 25, "middle");
    w.text(w.w / 2, 930, "Log out", 28, "middle");
  } else {
    [["Shop", ["Products", "Categories", "Orders"]], ["Contact", ["Messages", "Newsletter"]]].forEach(([title, links], i) => {
      const x = 450 + i * 440;
      w.text(x, 260, title, 34, "middle");
      links.forEach((label, j) => w.text(x, 320 + j * 55, label, 25, "middle"));
    });
    w.text(w.w / 2, 565, "My order history", 24, "middle");
    w.text(w.w / 2, 755, "Log out", 28, "middle");
  }
}

function staffLogin(w) {
  const m = w.mobile, width = m ? 462 : 560, x = (w.w - width) / 2;
  w.heading("Staff login", 175);
  w.image(w.w / 2 - 85, 225, 170, 170, 80);
  w.input(x, 440, width, 58, "Username or email");
  w.input(x, 520, width, 58, "Password");
  w.button(x + width - 170, 610, 170, 55, "Log in");
}

function products(w) {
  const m = w.mobile;
  w.heading("Products", 170);
  w.button(m ? 40 : 100, 205, m ? 190 : 200, 52, "Add product", 22);
  w.input(m ? 260 : 870, 205, m ? 240 : 250, 52, "Category", 22);
  w.button(m ? 40 : 100, 275, m ? 200 : 210, 48, "Delete selected", 21);
  if (m) {
    for (let i = 0; i < 2; i++) {
      const y = 350 + i * 280;
      w.rect(45, y, 462, 245, "#f7f7f7", 2, 15);
      w.image(65, y + 20, 170, 145, 10);
      w.text(255, y + 55, "Product", 25);
      w.text(255, y + 95, "£ Price / stock", 22);
      w.text(255, y + 145, "Edit   Delete", 22);
      w.text(255, y + 190, "Duplicate", 22);
    }
    w.scroll(520, 360, 950);
  } else {
    for (let i = 0; i < 4; i++) {
      const x = 100 + i * 288;
      w.rect(x, 350, 260, 380, "#f7f7f7", 2, 15);
      w.image(x + 20, 370, 220, 200, 10);
      w.text(x + 20, 610, "Product", 25);
      w.text(x + 20, 645, "£ Price / stock", 22);
      w.text(x + 20, 700, "Edit  Delete  Duplicate", 19);
    }
  }
}

function productForm(w, editing) {
  const m = w.mobile, x = m ? 45 : 310, width = m ? 462 : 720;
  w.heading(editing ? "Edit product" : "Add product", 165);
  w.rect(x, 195, width, m ? 750 : 550, "#f7f7f7", 2, 15);
  w.text(x + 20, 235, "Product details", 25);
  const rows = m ? [255, 330, 405, 535, 610, 685] : [255, 325, 395, 485, 555, 625];
  ["Title", "Category", "Description", "Price", "Stock", "Shipping type / units"].forEach((name, i) => {
    w.input(x + 20, rows[i], width - 40, i === 2 ? (m ? 110 : 70) : 52, name, 21);
  });
  if (m) {
    w.check(x + 20, 780, "Featured", 21);
    w.button(x + 20, 830, 190, 48, "Save product", 20);
  } else {
    w.check(x + 20, 705, "Featured", 21);
    w.button(x + width - 215, 690, 190, 48, "Save product", 20);
  }
  if (editing) {
    const uploadY = m ? 980 : 800;
    w.rect(x, uploadY, width, m ? 160 : 130, "#f7f7f7", 2, 15);
    w.text(x + 20, uploadY + 40, "Upload images", 24);
    w.input(x + 20, uploadY + 60, width - 40, 50, "Choose files", 21);
    const imagesY = m ? 1150 : 960;
    w.rect(x, imagesY, width, m ? 250 : 180, "#f7f7f7", 2, 15);
    w.text(x + 20, imagesY + 35, "Existing images", 24);
    w.image(x + 20, imagesY + 50, m ? 160 : 120, m ? 130 : 90, 8);
    w.image(x + (m ? 210 : 160), imagesY + 50, m ? 160 : 120, m ? 130 : 90, 8);
    w.text(x + 20, imagesY + (m ? 220 : 165), "Delete", 20);
    const variantsY = m ? 1440 : 1155;
    w.rect(x, variantsY, width, m ? 260 : 65, "#f7f7f7", 2, 15);
    w.text(x + 20, variantsY + (m ? 35 : 25), "Variants", 24);
    w.text(x + 20, variantsY + (m ? 75 : 55), "Add variant   Edit   Delete", 21);
    if (m) w.scroll(520, 205, 1750);
  } else if (m) {
    w.scroll(520, 205, 930);
  }
  w.back();
}

function staffForm(w, kind) {
  const m = w.mobile, x = m ? 45 : 300, width = m ? 462 : 740;
  w.heading(`Add / edit ${kind}`, 170);
  const fields = kind === "category" ? [["Name", 60], ["Description", 210]] : [["Name", 60], ["Stock", 60], ["Price adjustment", 60]];
  let y = 235;
  fields.forEach(([label, height]) => {
    w.input(x, y, width, height, label);
    y += height + 35;
  });
  w.button(x, y + 10, 170, 55, "Save");
  w.back();
}

function list(w, kind) {
  const m = w.mobile, x = m ? 45 : 110, width = m ? 462 : 1120;
  const titles = { categories: "Categories", orders: "Orders", messages: "Messages", newsletter: "Newsletter" };
  w.heading(titles[kind], 170);
  if (kind === "categories") w.button(x, 205, 220, 52, "Add category", 21);
  if (kind === "messages") w.text(x, 245, "Select all   Clear   Delete selected", 21);
  if (kind === "newsletter") w.button(x, 205, 220, 52, "Download CSV", 21);
  const start = kind === "orders" ? 225 : 285;
  const headings = {
    categories: ["Name", "Slug", "Description", "Actions"],
    orders: ["ID", "Date", "Customer", "Total", "Status"],
    messages: ["Select", "Date", "Name", "Email", "Topic", "Status"],
    newsletter: ["Email", "Signed up", "Actions"],
  }[kind];
  const action = kind === "orders" ? "View" : kind === "messages" ? "Open" : kind === "newsletter" ? "Delete" : "Edit / Delete";
  if (m) {
    for (let i = 0; i < 2; i++) {
      const cardHeight = kind === "messages" ? 300 : 270;
      const y = start + i * (cardHeight + 30);
      w.rect(x, y, width, cardHeight, "#f7f7f7", 2, 16);
      headings.forEach((heading, j) => {
        w.text(x + 18, y + 38 + j * 37, heading, 21);
        w.line(x + 210, y + 32 + j * 37, x + width - 25, y + 32 + j * 37, mid);
      });
      w.text(x + 18, y + cardHeight - 25, action, 21);
    }
    w.scroll(520, start, 950);
  } else {
    w.rect(x, start, width, 360, "#f7f7f7", 2, 14);
    const cell = width / headings.length;
    headings.forEach((heading, i) => w.text(x + 18 + i * cell, start + 40, heading, 22));
    for (let i = 0; i < 3; i++) {
      const y = start + 75 + i * 83;
      w.line(x, y, x + width, y, mid);
      headings.forEach((_, j) => w.line(x + 18 + j * cell, y + 35, x + Math.min((j + 1) * cell - 30, width - 22), y + 35, mid));
    }
    w.text(x + width - 180, start + 335, action, 22);
  }
  w.back();
}

function orderDetail(w) {
  const m = w.mobile, x = m ? 45 : 110, width = m ? 462 : 500;
  w.heading("Order #", 170);
  if (m) {
    ["Customer", "Shipping", "Order info"].forEach((label, i) => {
      const y = 235 + i * 145;
      w.text(x, y, label, 27);
      w.paragraph(x, y + 32, width, 3, 19);
    });
    w.text(x, 690, "Status", 25);
    w.input(x, 710, 240, 52, "Status");
    w.button(x + 255, 710, 160, 52, "Update", 22);
    w.text(x, 815, "Items", 26);
    w.line(x, 840, x + width, 840, mid);
  } else {
    ["Customer", "Shipping"].forEach((label, i) => {
      const y = 245 + i * 165;
      w.text(x, y, label, 28);
      w.paragraph(x, y + 35, width, 3, 22);
    });
    w.text(760, 245, "Order info", 28);
    w.paragraph(760, 280, 430, 4);
    w.text(760, 425, "Status", 25);
    w.input(760, 450, 220, 52, "Status");
    w.button(1000, 450, 150, 52, "Update", 21);
    w.text(x, 610, "Items / quantity", 27);
    w.line(x, 640, 1190, 640, mid);
  }
  w.back();
}

function messageDetail(w) {
  const m = w.mobile, x = m ? 45 : 160, width = m ? 462 : 1020;
  w.heading("Message", 170);
  w.rect(x, 210, width, m ? 690 : 510, "#f7f7f7", 2, 16);
  w.text(x + 25, 255, "From / date / topic", 23);
  w.paragraph(x + 25, 305, width - 50, 4, 23);
  w.text(x + 25, 445, "Reply in email", 23);
  w.input(x + 25, 475, m ? width - 50 : 460, 125, "Admin notes");
  w.check(x + 25, 630, "Mark as replied", 21);
  w.button(x + 25, 670, 120, 45, "Save", 20);
  w.button(x + 165, 670, 140, 45, "Delete", 20);
  w.back();
}

function deletion(w) {
  const m = w.mobile, x = m ? 35 : 300, y = m ? 260 : 220, width = m ? 482 : 740;
  w.modal(x, y, width, m ? 470 : 430, "Confirm deletion");
  w.paragraph(x + 60, y + 150, width - 120, 4, 25);
  w.button(x + width / 2 - 110, y + 290, 220, 50, "Delete", 23);
  w.button(x + width / 2 - 110, y + 355, 220, 50, "Cancel", 23);
}

function project(w) {
  const m = w.mobile;
  if (m) {
    w.heading("Project title", 170);
    w.image(48, 215, 456, 540, 20);
    const textY = 800;
    w.paragraph(48, textY, 250, 4, 28);
    w.paragraph(48, textY + 155, 456, 6, 27);
    const galleryY = 1160;
    w.image(48, galleryY, 456, 250, 20);
    w.image(48, galleryY + 300, 456, 250, 20);
    w.scroll(520, 230, 1760);
    w.back(1850);
  } else {
    w.text(365, 155, "Project title", 42, "middle");
    w.paragraph(120, 230, 300, 4, 28);
    w.paragraph(120, 395, 490, 8, 28);
    w.image(690, 120, 530, 700, 20);
    w.image(120, 875, 530, 295, 20);
    w.image(690, 875, 530, 295, 20);
    w.back(1240);
  }
}

function bio(w) {
  const m = w.mobile, x = m ? 35 : 260, y = m ? 265 : 250, width = m ? 482 : 820;
  w.modal(x, y, width, m ? 410 : 340, "I'm Kim");
  w.text(x + width / 2, y + 145, "Aquarius  Taurus  Virgo", m ? 23 : 27, "middle");
  w.paragraph(x + 65, y + 195, width - 130, 3, 25);
  w.text(x + width / 2, y + (m ? 355 : 300), "Contact", 28, "middle");
}

function communityPortfolio(w) {
  w.blob(165, 235, 380, 380);
  w.blob(795, 235, 380, 380);
  w.blob(370, 110, 600, 575);
  w.text(65, 430, "‹", 70);
  w.text(1275, 430, "›", 70, "end");
  w.text(670, 710, "Project title", 30, "middle");
}

const newViews = [
  ["navigation-expanded", "Expanded navigation", w => nav(w, false), { expanded: true }],
  ["navigation-work", "Work submenu", w => nav(w, true), { expanded: true }],
  ["contact-form", "Contact form", w => contact(w, "default")],
  ["contact-validation", "Contact validation", w => contact(w, "validation")],
  ["contact-success", "Contact success", contactSuccess],
  ["delivery-returns", "Delivery and returns", delivery],
  ["horoscope-detail", "Horoscope detail", horoscope],
  ["project-image-viewer", "Project image viewer", w => imageViewer(w, true)],
  ["sold-out-product", "Sold-out product", w => product(w, "sold")],
  ["added-to-basket", "Added to cart", w => product(w, "added")],
  ["product-image-viewer", "Product image viewer", w => imageViewer(w, false)],
  ["payment-cancelled", "Payment cancelled", w => statusPage(w, "Payment cancelled", "Back")],
  ["confirmation-pending", "Confirmation pending", w => confirmation(w, true)],
  ["checkout-unavailable", "Checkout unavailable", w => basket(w, true)],
  ["email-verification-request", "Verify account email", w => emailState(w, "request")],
  ["email-verification-sent", "Verification email sent", w => emailState(w, "sent")],
  ["email-verification-confirm", "Confirm account email", w => emailState(w, "confirm")],
  ["invalid-verification-reset", "Invalid or expired link", w => emailState(w, "invalid")],
  ["return-enquiry", "Return enquiry", w => contact(w, "return")],
  ["staff-login", "Staff login", staffLogin],
  ["staff-dashboard", "Staff dashboard", dashboard],
  ["staff-products", "Product management", products],
  ["staff-product-create", "Product creation", w => productForm(w, false)],
  ["staff-product-edit", "Product editing", w => productForm(w, true), { long: true }],
  ["staff-categories", "Category management", w => list(w, "categories")],
  ["staff-category-form", "Category creation and editing", w => staffForm(w, "category")],
  ["staff-variant-form", "Variant creation and editing", w => staffForm(w, "variant")],
  ["staff-orders", "Order management", w => list(w, "orders")],
  ["staff-order-detail", "Order details", orderDetail],
  ["staff-messages", "Message management", w => list(w, "messages")],
  ["staff-message-detail", "Message detail", messageDetail],
  ["staff-newsletter", "Newsletter subscribers", w => list(w, "newsletter")],
  ["staff-delete-confirmation", "Deletion confirmation", deletion],
  ["branded-error", "Branded error page", w => {
    w.heading("404", w.mobile ? 430 : 370);
    w.paragraph(w.mobile ? 65 : 390, w.mobile ? 495 : 440, w.mobile ? 422 : 560, 2);
    w.text(w.w / 2, w.mobile ? 590 : 550, "Home", 30, "middle");
  }],
];

const revisedViews = [
  ["04-populated-cart", "Populated cart", w => basket(w)],
  ["05-checkout-success", "Checkout success", w => confirmation(w, false)],
  ["bio-modal", "Bio modal", bio, { modal: true }],
  ["art-project", "Art project", project, { long: true }],
  ["community-project", "Community project", project, { long: true }],
];

async function writeView([name, caption, draw, options = {}], mobile) {
  const wireframe = new Wireframe(mobile, caption, options);
  draw(wireframe);
  const file = path.join(output, `${name}-${mobile ? "mobile" : "desktop"}.webp`);
  await sharp(Buffer.from(wireframe.svg())).webp({ lossless: true, effort: 4 }).toFile(file);
}

async function main() {
  fs.mkdirSync(output, { recursive: true });
  for (const view of [...newViews, ...revisedViews]) {
    await writeView(view, false);
    await writeView(view, true);
  }
  await writeView(["community-portfolio", "Community portfolio", communityPortfolio], false);
  console.log(`Generated ${newViews.length * 2} new and ${revisedViews.length * 2 + 1} revised wireframes.`);
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
