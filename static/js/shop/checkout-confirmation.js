(() => {
  const dialog = document.querySelector(".checkout-confirmation");
  if (!dialog || typeof dialog.showModal !== "function") return;

  dialog.removeAttribute("open");
  dialog.showModal();
  dialog.querySelector("#confirmation-title").focus();
  dialog.addEventListener("cancel", (event) => {
    event.preventDefault();
    window.location.assign(dialog.querySelector(".confirmation-continue").href);
  });
})();
