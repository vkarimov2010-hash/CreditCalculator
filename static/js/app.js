const form = document.getElementById("calc-form");
const amountInput = document.getElementById("amount");
const statusEl = document.getElementById("status");
const monthlyEl = document.getElementById("monthly-payment");
const overpaymentEl = document.getElementById("overpayment");
const totalPaidEl = document.getElementById("total-paid");
const progressFill = document.getElementById("progress-fill");
const tableCard = document.getElementById("table-card");
const tableBody = document.querySelector("#schedule-table tbody");
const chartCanvas = document.getElementById("payment-chart");
const rateGroup = document.getElementById("rate-group");
const installmentToggle = document.getElementById("installment-toggle");
const themeToggle = document.getElementById("theme-toggle");
const addPrepayBtn = document.getElementById("add-prepay");
const showTableBtn = document.getElementById("show-table");
const exportBtn = document.getElementById("export-btn");

let installmentMode = false;
let chart;
let debounceTimer;

const numberFormat = new Intl.NumberFormat("ru-RU", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});
const integerFormat = new Intl.NumberFormat("ru-RU");

function parseNumber(value) {
  if (value === null || value === undefined) return 0;
  const clean = String(value).replace(/\s+/g, "").replace(",", ".");
  const num = Number(clean);
  return Number.isFinite(num) ? num : 0;
}

function formatMoneyInput(el) {
  const raw = parseNumber(el.value);
  if (!raw) {
    el.value = "";
    return;
  }
  el.value = integerFormat.format(raw);
}

function bindMoneyFormatter(el) {
  el.addEventListener("input", () => {
    const caret = el.selectionStart;
    formatMoneyInput(el);
    el.setSelectionRange(el.value.length, el.value.length);
    triggerCalc();
  });
  el.addEventListener("blur", () => formatMoneyInput(el));
}

function setStatus(text, isError = false) {
  statusEl.textContent = text;
  statusEl.classList.toggle("accent", isError);
}

function addPrepayRow(defaults = {}) {
  const container = document.createElement("div");
  container.className = "prepay-row";
  container.innerHTML = `
    <input type="number" class="prepay-month" min="1" step="1" placeholder="Месяц" value="${
      defaults.month ?? ""
    }" title="Месяц досрочного платежа"/>
    <input type="text" class="prepay-amount" inputmode="decimal" placeholder="Сумма" value="${
      defaults.amount ?? ""
    }" title="Сумма досрочного платежа, ₽"/>
    <select class="prepay-mode" title="Уменьшить платёж или срок">
      <option value="reduce_payment">Платёж</option>
      <option value="reduce_term">Срок</option>
    </select>
    <button type="button" class="ghost remove-prepay" title="Удалить">✕</button>
  `;
  container.querySelector(".prepay-mode").value = defaults.strategy ?? "reduce_payment";
  container.querySelector(".remove-prepay").addEventListener("click", () => {
    container.remove();
    triggerCalc();
  });
  container.querySelectorAll("input, select").forEach((el) =>
    el.addEventListener("input", triggerCalc)
  );
  document.getElementById("prepay-list").appendChild(container);
  const amountField = container.querySelector(".prepay-amount");
  bindMoneyFormatter(amountField);
}

function getPrepayments() {
  const rows = Array.from(document.querySelectorAll(".prepay-row"));
  return rows
    .map((row) => {
      const month = Number(row.querySelector(".prepay-month").value);
      const amount = parseNumber(row.querySelector(".prepay-amount").value);
      const strategy = row.querySelector(".prepay-mode").value;
      if (!month || !amount) return null;
      return { month, amount, strategy };
    })
    .filter(Boolean);
}

function currentStrategy() {
  const prepayRows = document.querySelectorAll(".prepay-row");
  const explicit = document.getElementById("prepayment-strategy").value;
  if (prepayRows.length === 0) return explicit;
  // If rows have individual strategy, prefer first non-empty
  const row = getPrepayments()[0];
  return row?.strategy || explicit;
}

async function fetchCalc() {
  const amount = parseNumber(document.getElementById("amount").value);
  const months = Number(document.getElementById("months").value);
  const rate = Number(document.getElementById("rate").value);
  const paymentType = document.querySelector('input[name="payment_type"]:checked').value;
  const prepayments = getPrepayments().map(({ strategy, ...rest }) => rest);
  const strategy = currentStrategy();

  if (!amount || !months || (rate === 0 && !installmentMode ? false : rate < 0)) {
    setStatus("Заполните основные поля", true);
    return;
  }

  setStatus("Считаем…");
  try {
    const res = await fetch("/api/calc", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        amount,
        months,
        rate,
        payment_type: paymentType,
        prepayments,
        prepayment_strategy: strategy,
        installment: installmentMode,
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.error || "Ошибка расчёта");
    }
    renderSummary(data.summary);
    renderProgress(data.summary);
    renderTable(data.schedule);
    renderChart(data.schedule);
    setStatus("Готово");
  } catch (err) {
    setStatus(err.message || "Не удалось выполнить расчёт", true);
  }
}

function triggerCalc() {
  clearTimeout(debounceTimer);
  debounceTimer = setTimeout(fetchCalc, 200);
}

function renderSummary(summary) {
  monthlyEl.textContent = numberFormat.format(summary.monthly_payment || 0);
  overpaymentEl.textContent = numberFormat.format(summary.overpayment || 0);
  totalPaidEl.textContent = numberFormat.format(summary.total_paid || 0);
}

function renderProgress(summary) {
  const over = summary.overpayment || 0;
  const principal = summary.principal || 1;
  const ratio = Math.min(100, Math.round((over / principal) * 100));
  progressFill.style.width = `${ratio}%`;
}

function renderTable(schedule) {
  tableBody.innerHTML = "";
  schedule.forEach((row) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${row.month}</td>
      <td>${numberFormat.format(row.payment)}</td>
      <td>${numberFormat.format(row.interest)}</td>
      <td>${numberFormat.format(row.principal)}</td>
      <td>${numberFormat.format(row.prepayment)}</td>
      <td>${numberFormat.format(row.balance)}</td>
    `;
    tableBody.appendChild(tr);
  });
}

function renderChart(schedule) {
  const labels = schedule.slice(0, 24).map((r) => `М${r.month}`);
  const principals = schedule.slice(0, 24).map((r) => r.principal);
  const interests = schedule.slice(0, 24).map((r) => r.interest);
  if (chart) chart.destroy();
  chart = new Chart(chartCanvas, {
    type: "bar",
    data: {
      labels,
      datasets: [
        {
          label: "Основной долг",
          data: principals,
          backgroundColor: "#4F8BFF",
        },
        {
          label: "Проценты",
          data: interests,
          backgroundColor: "#FF7A3C",
        },
      ],
    },
    options: {
      responsive: true,
      plugins: { legend: { position: "bottom" } },
      scales: { x: { stacked: true }, y: { stacked: true } },
    },
  });
}

function toggleTheme() {
  const isDark = document.body.classList.toggle("dark");
  localStorage.setItem("theme", isDark ? "dark" : "light");
}

function restoreTheme() {
  const saved = localStorage.getItem("theme");
  if (saved === "dark") {
    document.body.classList.add("dark");
  }
}

function toggleInstallment() {
  installmentMode = !installmentMode;
  rateGroup.style.display = installmentMode ? "none" : "flex";
  document.getElementById("rate").value = installmentMode ? 0 : "";
  installmentToggle.classList.toggle("primary", installmentMode);
  triggerCalc();
}

function setupForm() {
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    fetchCalc();
  });
  form.querySelectorAll("input, select").forEach((el) => {
    el.addEventListener("input", triggerCalc);
    el.addEventListener("change", triggerCalc);
  });
  document.querySelectorAll('input[name="payment_type"]').forEach((el) =>
    el.addEventListener("change", triggerCalc)
  );
  addPrepayBtn.addEventListener("click", () => addPrepayRow());
  showTableBtn.addEventListener("click", () => {
    tableCard.hidden = !tableCard.hidden;
  });
  installmentToggle.addEventListener("click", toggleInstallment);
  themeToggle.addEventListener("click", toggleTheme);
  exportBtn.addEventListener("click", exportXlsx);
}

async function exportXlsx() {
  const amount = parseNumber(document.getElementById("amount").value);
  const months = Number(document.getElementById("months").value);
  const rate = Number(document.getElementById("rate").value);
  const paymentType = document.querySelector('input[name="payment_type"]:checked').value;
  const prepayments = getPrepayments().map(({ strategy, ...rest }) => rest);
  const strategy = currentStrategy();

  try {
    const res = await fetch("/api/export", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        amount,
        months,
        rate,
        payment_type: paymentType,
        prepayments,
        prepayment_strategy: strategy,
        installment: installmentMode,
      }),
    });
    if (!res.ok) {
      const data = await res.json();
      throw new Error(data.error || "Не удалось экспортировать");
    }
    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "credit_schedule.xlsx";
    a.click();
    window.URL.revokeObjectURL(url);
  } catch (err) {
    setStatus(err.message || "Не удалось экспортировать", true);
  }
}

function init() {
  restoreTheme();
  addPrepayRow();
  bindMoneyFormatter(amountInput);
  setupForm();
}

init();

