(() => {
  const form = document.getElementById("bulk-message-form");
  if (!form) return;

  const checkboxes = [...document.querySelectorAll('input[name="selected_messages"][form="bulk-message-form"]')];
  const selectAll = document.getElementById("select-all-messages");
  const clear = document.getElementById("clear-message-selection");
  const trigger = document.getElementById("delete-selected-messages");
  const counter = document.getElementById("selected-message-count");
  const dialog = document.getElementById("bulk-delete-dialog");
  const description = document.getElementById("bulk-delete-description");
  const cancel = document.getElementById("cancel-message-delete");
  const confirm = dialog.querySelector('button[type="submit"]');
  const error = document.getElementById("message-selection-error");

  const displayed = () => checkboxes.filter(box => box.closest("tr").getClientRects().length > 0);

  function update() {
    const visible = displayed();
    const selected = checkboxes.filter(box => box.checked).length;
    const visibleSelected = visible.filter(box => box.checked).length;
    counter.textContent = `${selected} message${selected === 1 ? "" : "s"} selected`;
    selectAll.disabled = visible.length === 0;
    selectAll.checked = visible.length > 0 && visibleSelected === visible.length;
    selectAll.indeterminate = visibleSelected > 0 && visibleSelected < visible.length;
    clear.disabled = selected === 0;
    trigger.disabled = selected === 0;
    if (dialog.open) {
      description.textContent = `Delete ${selected} selected message${selected === 1 ? "" : "s"}? This cannot be undone.`;
    }
  }

  selectAll.addEventListener("change", () => {
    displayed().forEach(box => { box.checked = selectAll.checked; });
    update();
  });
  checkboxes.forEach(box => box.addEventListener("change", update));
  clear.addEventListener("click", () => {
    checkboxes.forEach(box => { box.checked = false; });
    update();
  });
  trigger.addEventListener("click", () => {
    if (typeof dialog.showModal !== "function") {
      error.textContent = "Bulk deletion is unavailable in this browser. You can delete messages individually.";
      error.hidden = false;
      return;
    }
    const selected = checkboxes.filter(box => box.checked).length;
    description.textContent = `Delete ${selected} selected message${selected === 1 ? "" : "s"}? This cannot be undone.`;
    dialog.showModal();
    cancel.focus();
  });
  cancel.addEventListener("click", () => dialog.close());
  dialog.addEventListener("keydown", event => {
    if (event.key !== "Tab") return;
    if (event.shiftKey && document.activeElement === confirm) {
      event.preventDefault();
      cancel.focus();
    } else if (!event.shiftKey && document.activeElement === cancel) {
      event.preventDefault();
      confirm.focus();
    }
  });
  dialog.addEventListener("close", () => trigger.focus());
  form.addEventListener("submit", event => {
    if (!dialog.open || !checkboxes.some(box => box.checked)) event.preventDefault();
  });
  form.addEventListener("formdata", event => {
    const selected = checkboxes.filter(box => box.checked).map(box => box.value);
    event.formData.delete("selected_messages");
    event.formData.append("selected_messages", selected.join(","));
  });
  update();
})();
