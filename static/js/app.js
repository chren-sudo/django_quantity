(() => {
  const sidebar = document.getElementById("sidebar");
  const menuButton = document.getElementById("menuButton");
  if (menuButton && sidebar) menuButton.addEventListener("click", () => sidebar.classList.toggle("open"));

  const scoreIds = ["id_moral_score", "id_culture_score", "id_health_score", "id_practice_score", "id_other_score"];
  const total = document.getElementById("liveTotal");
  const bar = document.getElementById("totalBar");
  if (total) {
    const updateTotal = () => {
      const value = scoreIds.reduce((sum, id) => sum + (parseFloat(document.getElementById(id)?.value) || 0), 0);
      total.textContent = value.toFixed(0);
      if (bar) bar.style.width = `${Math.min(100, (value / 115) * 100)}%`;
    };
    scoreIds.forEach(id => document.getElementById(id)?.addEventListener("input", updateTotal));
    updateTotal();
  }

  document.querySelectorAll(".detail-toggle").forEach(button => {
    button.addEventListener("click", () => {
      const detailRow = document.getElementById(button.getAttribute("aria-controls"));
      if (!detailRow) return;
      const shouldOpen = button.getAttribute("aria-expanded") !== "true";
      detailRow.hidden = !shouldOpen;
      button.setAttribute("aria-expanded", String(shouldOpen));
      button.querySelector("span").textContent = shouldOpen ? "收起" : "详情";
    });
  });

  document.querySelectorAll(".material-file-input").forEach(input => {
    input.addEventListener("change", () => {
      const filename = input.closest(".material-picker")?.querySelector("[data-file-name]");
      if (filename) filename.textContent = input.files?.[0]?.name || "点击浏览本机文件";
    });
  });

  document.querySelectorAll("[data-select-all]").forEach(toggle => {
    const form = toggle.closest("form");
    const boxes = form ? [...form.querySelectorAll('input[name="selected"]')] : [];
    const count = form?.querySelector("[data-selected-count]");
    const refresh = () => {
      const selected = boxes.filter(box => box.checked).length;
      if (count) count.textContent = selected ? `已选择 ${selected} 条申请` : "请选择当前页申请";
      toggle.checked = boxes.length > 0 && selected === boxes.length;
      toggle.indeterminate = selected > 0 && selected < boxes.length;
    };
    toggle.addEventListener("change", () => {
      boxes.forEach(box => { box.checked = toggle.checked; });
      refresh();
    });
    boxes.forEach(box => box.addEventListener("change", refresh));
    refresh();
  });
})();
