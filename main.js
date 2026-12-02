// Small front-end touches for the shop.
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll('input[type="number"]').forEach((field) => {
    field.addEventListener("change", () => {
      const min = Number(field.min || 0);
      const max = field.max ? Number(field.max) : Infinity;
      let value = Number(field.value);
      if (!Number.isFinite(value)) value = min;
      field.value = Math.min(max, Math.max(min, value));
    });
  });
});
