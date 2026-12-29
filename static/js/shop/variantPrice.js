function updateVariantPrice() {
  const select = document.getElementById("variantSelect");
  const price = document.getElementById("productPrice");
  if (!select || !price) return;

  const option = select.selectedOptions[0];
  if (option && !option.disabled) price.textContent = option.dataset.price;
}

const variantSelect = document.getElementById("variantSelect");
if (variantSelect) {
  variantSelect.addEventListener("change", updateVariantPrice);
  window.addEventListener("pageshow", updateVariantPrice);
  updateVariantPrice();
}
