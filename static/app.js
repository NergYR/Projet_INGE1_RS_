function syncDepartmentSelect(form) {
  const regionSelect = form.querySelector("[data-region-select]");
  const departmentSelect = form.querySelector("[data-departement-select]");
  if (!regionSelect || !departmentSelect) return;

  const regionId = regionSelect.value;
  const currentValue = departmentSelect.value;
  let currentValueStillVisible = false;

  Array.from(departmentSelect.options).forEach((option) => {
    if (!option.value) {
      option.hidden = false;
      return;
    }

    const visible = !regionId || option.dataset.regionId === regionId;
    option.hidden = !visible;
    if (visible && option.value === currentValue) {
      currentValueStillVisible = true;
    }
  });

  if (currentValue && !currentValueStillVisible) {
    departmentSelect.value = "";
  }
}

document.querySelectorAll("[data-filter-form]").forEach((form) => {
  syncDepartmentSelect(form);
  const regionSelect = form.querySelector("[data-region-select]");
  if (regionSelect) {
    regionSelect.addEventListener("change", () => syncDepartmentSelect(form));
  }
});
