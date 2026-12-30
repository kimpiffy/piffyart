(() => {
  const dialog = document.getElementById("staff-delete-dialog");
  if (!dialog || typeof dialog.showModal !== "function" || !HTMLFormElement.prototype.requestSubmit) return;

  const description = document.getElementById("staff-delete-description");
  const warning = document.getElementById("staff-delete-warning");
  const cancel = document.getElementById("staff-delete-cancel");
  const confirm = document.getElementById("staff-delete-confirm");
  let trigger = null;
  let form = null;
  let submitting = false;

  document.addEventListener("submit", event => {
    const button = event.submitter;
    if (submitting || !button || (!button.hasAttribute("data-delete-description") && !button.hasAttribute("data-delete-bulk"))) return;
    event.preventDefault();
    let text = button.dataset.deleteDescription;
    if (button.hasAttribute("data-delete-bulk")) {
      const count = event.target.querySelectorAll('input[name="selected_products[]"]:checked').length;
      const error = document.getElementById("product-selection-error");
      error.hidden = count > 0;
      if (!count) {
        error.focus();
        return;
      }
      text = `Delete ${count} selected product${count === 1 ? "" : "s"}?`;
    }
    trigger = button;
    form = event.target;
    description.textContent = text;
    warning.textContent = button.dataset.deleteWarning;
    dialog.showModal();
    cancel.focus();
  });

  cancel.addEventListener("click", () => dialog.close());
  dialog.addEventListener("keydown", event => {
    if (event.key !== "Tab") return;
    if (event.shiftKey && document.activeElement === cancel) {
      event.preventDefault();
      confirm.focus();
    } else if (!event.shiftKey && document.activeElement === confirm) {
      event.preventDefault();
      cancel.focus();
    }
  });
  dialog.addEventListener("close", () => {
    if (trigger && trigger.isConnected) trigger.focus();
  });
  confirm.addEventListener("click", () => {
    if (!form || !trigger) return;
    const input = document.createElement("input");
    input.type = "hidden";
    input.name = "confirm_delete";
    input.value = "yes";
    form.append(input);
    submitting = true;
    dialog.close();
    form.requestSubmit(trigger);
    submitting = false;
    input.remove();
  });
})();
