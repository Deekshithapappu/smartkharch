const API_BASE = ''; // Same origin
let pieChartInstance = null;
let barChartInstance = null;
let currentExpenses = [];
let categoriesMap = {};

// Initialize App
document.addEventListener('DOMContentLoaded', async () => {
  await loadCategories();
  initTabs();
  initFormInteractions();
  initDateAndMonthSelectors();
  initDragAndDrop();
  initSearch();
});

// --- Load categories from backend ---
async function loadCategories() {
  try {
    const res = await fetch(`${API_BASE}/api/categories`);
    if (res.ok) {
      categoriesMap = await res.json();
    }
  } catch (err) {
    console.warn('Failed to load categories, using defaults');
  }
}

function getCategoryEmoji(slug) {
  if (categoriesMap[slug]) return categoriesMap[slug].emoji;
  // Fallback map
  const fallback = {
    'food-dining': '🍔', 'transport': '🚗', 'shopping': '🛒',
    'recharges-bills': '📱', 'rent-housing': '🏠', 'health-medical': '💊',
    'entertainment': '🎬', 'education': '📚', 'transfers': '💸',
    'emi-loan': '🏦', 'utilities': '⚡', 'subscriptions': '☕', 'others': '🎁'
  };
  return fallback[slug] || '✨';
}

function getCategoryColor(slug) {
  if (categoriesMap[slug]) return categoriesMap[slug].color;
  return '#B2BEC3';
}

function getCategoryName(slug) {
  if (categoriesMap[slug]) return categoriesMap[slug].name;
  return slug;
}

// --- Tab Navigation ---
function initTabs() {
  const navItems = document.querySelectorAll('.nav-item');
  const tabContents = document.querySelectorAll('.tab-content');

  navItems.forEach(item => {
    item.addEventListener('click', () => {
      navItems.forEach(nav => nav.classList.remove('active'));
      tabContents.forEach(tab => tab.classList.remove('active'));

      item.classList.add('active');
      const targetId = item.getAttribute('data-target');
      document.getElementById(targetId).classList.add('active');

      if (targetId === 'tab-dash') loadDashboardData();
      if (targetId === 'tab-history') loadHistoryData();
    });
  });
}

// --- Form & Input Interactions ---
function initFormInteractions() {
  // Category selection
  const categoryCards = document.querySelectorAll('.category-card');
  const categoryInput = document.getElementById('expenseCategory');

  categoryCards.forEach(card => {
    card.addEventListener('click', () => {
      categoryCards.forEach(c => c.classList.remove('selected'));
      card.classList.add('selected');
      categoryInput.value = card.getAttribute('data-val');
    });
  });

  // Payment Mode selection
  const modePills = document.querySelectorAll('.mode-pill');
  const modeInput = document.getElementById('expenseMode');

  modePills.forEach(pill => {
    pill.addEventListener('click', () => {
      modePills.forEach(p => p.classList.remove('selected'));
      pill.classList.add('selected');
      modeInput.value = pill.getAttribute('data-val');
    });
  });

  // Form Submit
  document.getElementById('addExpenseForm').addEventListener('submit', addExpense);
  document.getElementById('editExpenseForm').addEventListener('submit', saveEditExpense);
  document.getElementById('btnDeleteExpense').addEventListener('click', deleteExpense);
}

// --- Date & Selectors ---
function initDateAndMonthSelectors() {
  const today = new Date().toISOString().split('T')[0];
  document.getElementById('expenseDate').value = today;

  const monthSelector = document.getElementById('globalMonthSelector');
  // Clear existing options
  monthSelector.innerHTML = '';
  const d = new Date();

  for (let i = 0; i < 6; i++) {
    const dTemp = new Date(d.getFullYear(), d.getMonth() - i, 1);
    const monthStr = dTemp.toLocaleString('default', { month: 'short' });
    const yearStr = dTemp.getFullYear();
    const val = `${monthStr}-${yearStr}`;

    const opt = document.createElement('option');
    opt.value = val;
    opt.textContent = `${monthStr} ${yearStr}`;
    monthSelector.appendChild(opt);
  }

  monthSelector.addEventListener('change', () => {
    const activeTab = document.querySelector('.nav-item.active').getAttribute('data-target');
    if (activeTab === 'tab-dash') loadDashboardData();
    if (activeTab === 'tab-history') loadHistoryData();
  });
}

// --- Search ---
function initSearch() {
  const searchInput = document.getElementById('searchHistory');
  searchInput.addEventListener('input', (e) => {
    const query = e.target.value.toLowerCase();
    if (!query) {
      renderHistoryList(currentExpenses);
      return;
    }
    const filtered = currentExpenses.filter(exp =>
      (exp.Payee || '').toLowerCase().includes(query) ||
      (exp.Note || '').toLowerCase().includes(query) ||
      (exp.Category || '').toLowerCase().includes(query)
    );
    renderHistoryList(filtered);
  });
}

// --- Helper: Get selected month/year ---
function getSelectedMonthYear() {
  const val = document.getElementById('globalMonthSelector').value;
  if (!val) {
    const d = new Date();
    return {
      month: d.toLocaleString('default', { month: 'short' }),
      year: String(d.getFullYear())
    };
  }
  const parts = val.split('-');
  return { month: parts[0], year: parts[1] };
}

// --- Core API Functions ---

async function addExpense(e) {
  e.preventDefault();

  const dateVal = document.getElementById('expenseDate').value;
  const dateObj = new Date(dateVal);
  const monthStr = dateObj.toLocaleString('default', { month: 'short' });
  const yearStr = String(dateObj.getFullYear());
  const timeStr = new Date().toLocaleTimeString('en-IN', { hour12: false });

  const payload = {
    Amount: parseFloat(document.getElementById('expenseAmount').value),
    Payee: document.getElementById('expensePayee').value,
    Category: document.getElementById('expenseCategory').value || 'others',
    PaymentMode: document.getElementById('expenseMode').value || 'UPI',
    Date: dateVal,
    Time: timeStr,
    Note: document.getElementById('expenseNote').value || '',
    month: monthStr,
    year: yearStr
  };

  try {
    const res = await fetch(`${API_BASE}/api/expense`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Failed to save expense');
    }

    showToast('Expense saved successfully! 💰', 'success');
    document.getElementById('addExpenseForm').reset();
    // Reset UI state
    const today = new Date().toISOString().split('T')[0];
    document.getElementById('expenseDate').value = today;
    document.querySelectorAll('.category-card').forEach(c => c.classList.remove('selected'));
    document.getElementById('expenseCategory').value = '';
    document.querySelectorAll('.mode-pill').forEach(p => p.classList.remove('selected'));
    document.querySelector('.mode-pill[data-val="UPI"]').classList.add('selected');
    document.getElementById('expenseMode').value = 'UPI';
  } catch (err) {
    showToast(err.message, 'error');
  }
}

async function loadDashboardData() {
  const { month, year } = getSelectedMonthYear();

  try {
    // Load summary
    const summaryRes = await fetch(`${API_BASE}/api/summary?month=${month}&year=${year}`);
    const summary = summaryRes.ok ? await summaryRes.json() : {};

    // Load expenses for daily chart
    const expRes = await fetch(`${API_BASE}/api/expenses?month=${month}&year=${year}`);
    const expenses = expRes.ok ? await expRes.json() : [];

    // Calculate total
    const total = Object.values(summary).reduce((a, b) => a + b, 0);
    animateCounter(document.getElementById('dashboardTotal'), total);

    // Pie chart — category breakdown
    const catLabels = [];
    const catData = [];
    const catColors = [];
    for (const [slug, amount] of Object.entries(summary)) {
      catLabels.push(getCategoryName(slug));
      catData.push(amount);
      catColors.push(getCategoryColor(slug));
    }

    if (catLabels.length > 0) {
      renderPieChart({ labels: catLabels, data: catData, colors: catColors });
    }

    // Bar chart — daily spending
    const dailyMap = {};
    expenses.forEach(exp => {
      const day = exp.Date ? exp.Date.split('-').pop() || exp.Date : 'Unknown';
      dailyMap[day] = (dailyMap[day] || 0) + (parseFloat(exp.Amount) || 0);
    });

    const sortedDays = Object.keys(dailyMap).sort();
    if (sortedDays.length > 0) {
      renderBarChart({ labels: sortedDays, data: sortedDays.map(d => dailyMap[d]) });
    }

    // Top expenses
    const sorted = [...expenses].sort((a, b) => (b.Amount || 0) - (a.Amount || 0));
    const top5 = sorted.slice(0, 5);
    renderTopExpenses(top5);

  } catch (err) {
    console.error('Dashboard error:', err);
    // Show empty state
    animateCounter(document.getElementById('dashboardTotal'), 0);
  }
}

function renderTopExpenses(expenses) {
  const container = document.getElementById('topExpensesList');
  if (!expenses || expenses.length === 0) {
    container.innerHTML = '<p class="text-muted">No expenses yet. Start tracking!</p>';
    return;
  }
  container.innerHTML = expenses.map(exp => `
    <div class="expense-item" style="cursor: default;">
      <div class="expense-info">
        <div class="expense-icon">${getCategoryEmoji(exp.Category)}</div>
        <div class="expense-details">
          <h4>${exp.Payee || 'Unknown'}</h4>
          <p><span class="badge">${getCategoryName(exp.Category)}</span></p>
        </div>
      </div>
      <div class="expense-amount">
        <div class="amount text-danger">${formatCurrency(parseFloat(exp.Amount) || 0)}</div>
        <div class="date">${formatDate(exp.Date)}</div>
      </div>
    </div>
  `).join('');
}

async function loadHistoryData() {
  const { month, year } = getSelectedMonthYear();
  const list = document.getElementById('historyList');
  list.innerHTML = '<p class="text-muted">Loading...</p>';

  try {
    const res = await fetch(`${API_BASE}/api/expenses?month=${month}&year=${year}`);
    if (!res.ok) throw new Error('Failed to load expenses');

    currentExpenses = await res.json();
    renderHistoryList(currentExpenses);
  } catch (err) {
    list.innerHTML = '<p class="text-muted">No expenses found for this month.</p>';
    currentExpenses = [];
  }
}

function renderHistoryList(expenses) {
  const list = document.getElementById('historyList');
  list.innerHTML = '';

  if (!expenses || expenses.length === 0) {
    list.innerHTML = '<p class="text-muted">No expenses found. Start tracking! 🎯</p>';
    return;
  }

  expenses.forEach(exp => {
    const div = document.createElement('div');
    div.className = 'expense-item';
    div.onclick = () => openEditModal(exp.id);

    div.innerHTML = `
      <div class="expense-info">
        <div class="expense-icon">${getCategoryEmoji(exp.Category)}</div>
        <div class="expense-details">
          <h4>${exp.Payee || 'Unknown'}</h4>
          <p><span class="badge">${getCategoryName(exp.Category)}</span>${exp.Note ? ' · ' + exp.Note : ''}</p>
        </div>
      </div>
      <div class="expense-amount">
        <div class="amount text-danger">${formatCurrency(parseFloat(exp.Amount) || 0)}</div>
        <div class="date">${formatDate(exp.Date)}</div>
      </div>
    `;
    list.appendChild(div);
  });
}

// --- Charts ---
function renderPieChart(dataObj) {
  const ctx = document.getElementById('pieChart').getContext('2d');
  if (pieChartInstance) pieChartInstance.destroy();

  Chart.defaults.color = '#64748B';
  Chart.defaults.font.family = "'Plus Jakarta Sans', sans-serif";

  pieChartInstance = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: dataObj.labels,
      datasets: [{
        data: dataObj.data,
        backgroundColor: dataObj.colors || ['#FF6B6B', '#4ECDC4', '#45B7D1', '#FDCB6E', '#6C5CE7', '#FF8A5C', '#A29BFE'],
        borderWidth: 0,
        hoverOffset: 8
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: '65%',
      plugins: {
        legend: {
          position: 'right',
          labels: { padding: 12, usePointStyle: true, pointStyleWidth: 8 }
        },
        tooltip: {
          callbacks: {
            label: (context) => {
              const total = context.dataset.data.reduce((a, b) => a + b, 0);
              const pct = ((context.parsed / total) * 100).toFixed(1);
              return ` ${context.label}: ${formatCurrency(context.parsed)} (${pct}%)`;
            }
          }
        }
      }
    }
  });
}

function renderBarChart(dataObj) {
  const ctx = document.getElementById('barChart').getContext('2d');
  if (barChartInstance) barChartInstance.destroy();

  barChartInstance = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: dataObj.labels,
      datasets: [{
        label: 'Daily Spent',
        data: dataObj.data,
        backgroundColor: 'rgba(108, 92, 231, 0.7)',
        borderColor: '#6C5CE7',
        borderWidth: 1,
        borderRadius: 6,
        borderSkipped: false
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: {
          display: true,
          grid: { color: 'rgba(255,255,255,0.05)' },
          ticks: {
            callback: (value) => '₹' + value.toLocaleString('en-IN')
          }
        },
        x: {
          grid: { display: false }
        }
      },
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (context) => ` Spent: ${formatCurrency(context.parsed.y)}`
          }
        }
      }
    }
  });
}

// --- UI Helpers ---

function animateCounter(elem, target) {
  let start = 0;
  const duration = 1000;
  const increment = target / (duration / 16);

  if (target === 0) {
    elem.textContent = '₹0.00';
    return;
  }

  const timer = setInterval(() => {
    start += increment;
    if (start >= target) {
      clearInterval(timer);
      start = target;
    }
    elem.textContent = formatCurrency(start);
  }, 16);
}

function formatCurrency(amount) {
  if (isNaN(amount)) return '₹0.00';
  return '₹' + amount.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function formatDate(dateStr) {
  if (!dateStr) return '';
  try {
    const d = new Date(dateStr);
    if (isNaN(d.getTime())) return dateStr;
    return d.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' });
  } catch {
    return dateStr;
  }
}

function showToast(msg, type = 'success') {
  const container = document.getElementById('toast-container');
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  const icon = type === 'success' ? '✅' : type === 'error' ? '❌' : '⚠️';
  toast.innerHTML = `<span>${icon}</span> ${msg}`;

  container.appendChild(toast);

  setTimeout(() => {
    toast.classList.add('hiding');
    setTimeout(() => toast.remove(), 300);
  }, 3000);
}

// --- Modals ---
function openEditModal(id) {
  const exp = currentExpenses.find(e => e.id === String(id));
  if (!exp) return;

  document.getElementById('editExpenseId').value = exp.id;
  document.getElementById('editAmount').value = exp.Amount || 0;
  document.getElementById('editPayee').value = exp.Payee || '';

  document.getElementById('editModal').classList.add('active');
}

function closeEditModal() {
  document.getElementById('editModal').classList.remove('active');
}

async function saveEditExpense(e) {
  e.preventDefault();

  const { month, year } = getSelectedMonthYear();
  const id = document.getElementById('editExpenseId').value;
  const payload = {
    Amount: parseFloat(document.getElementById('editAmount').value),
    Payee: document.getElementById('editPayee').value
  };

  try {
    const res = await fetch(`${API_BASE}/api/expense/${id}?month=${month}&year=${year}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });

    if (!res.ok) throw new Error('Failed to update');

    closeEditModal();
    showToast('Expense updated ✏️', 'success');
    loadHistoryData();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

async function deleteExpense() {
  if (!confirm('Are you sure you want to delete this expense?')) return;

  const { month, year } = getSelectedMonthYear();
  const id = document.getElementById('editExpenseId').value;

  try {
    const res = await fetch(`${API_BASE}/api/expense/${id}?month=${month}&year=${year}`, {
      method: 'DELETE'
    });

    if (!res.ok) throw new Error('Failed to delete');

    closeEditModal();
    showToast('Expense deleted 🗑️', 'success');
    loadHistoryData();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

async function downloadExcel() {
  showToast('Downloading Excel file...', 'success');
  try {
    const res = await fetch(`${API_BASE}/api/download`);
    if (!res.ok) throw new Error('No data to download');

    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'expenses.xlsx';
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  } catch (err) {
    showToast(err.message, 'error');
  }
}

// --- Drag & Drop ---
function initDragAndDrop() {
  const zone = document.getElementById('csvDropZone');
  const input = document.getElementById('csvFileInput');

  zone.addEventListener('click', () => input.click());

  zone.addEventListener('dragover', e => {
    e.preventDefault();
    zone.classList.add('dragover');
  });

  zone.addEventListener('dragleave', e => {
    e.preventDefault();
    zone.classList.remove('dragover');
  });

  zone.addEventListener('drop', e => {
    e.preventDefault();
    zone.classList.remove('dragover');
    if (e.dataTransfer.files.length) {
      handleFileUpload(e.dataTransfer.files[0]);
    }
  });

  input.addEventListener('change', e => {
    if (e.target.files.length) {
      handleFileUpload(e.target.files[0]);
    }
  });
}

async function handleFileUpload(file) {
  if (!file.name.endsWith('.csv')) {
    showToast('Only CSV files are allowed', 'error');
    return;
  }

  showToast(`Importing ${file.name}...`, 'success');

  try {
    const formData = new FormData();
    formData.append('file', file);

    const res = await fetch(`${API_BASE}/api/import-csv`, {
      method: 'POST',
      body: formData
    });

    if (!res.ok) throw new Error('Failed to parse CSV');

    const data = await res.json();
    const transactions = data.transactions || [];

    if (transactions.length === 0) {
      showToast('No transactions found in CSV', 'warning');
      return;
    }

    // Auto-import all transactions
    let imported = 0;
    for (const txn of transactions) {
      try {
        const payload = {
          Amount: txn.amount || 0,
          Payee: txn.payee || txn.description || 'Unknown',
          Category: txn.category || 'others',
          PaymentMode: 'UPI',
          Date: txn.date || new Date().toISOString().split('T')[0],
          Time: '',
          Note: txn.description || '',
          month: new Date(txn.date).toLocaleString('default', { month: 'short' }),
          year: String(new Date(txn.date).getFullYear())
        };

        await fetch(`${API_BASE}/api/expense`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload)
        });
        imported++;
      } catch (err) {
        console.error('Failed to import transaction:', err);
      }
    }

    showToast(`✅ Imported ${imported} of ${transactions.length} transactions!`, 'success');
    loadHistoryData();
  } catch (err) {
    showToast('Failed to import CSV: ' + err.message, 'error');
  }
}

// --- AI Advisor ---
async function analyzeMonth() {
  const btn = document.getElementById('btnAnalyze');
  btn.innerHTML = '✨ Analyzing...';
  btn.disabled = true;

  const { month, year } = getSelectedMonthYear();

  try {
    const res = await fetch(`${API_BASE}/api/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ month, year })
    });

    if (!res.ok) throw new Error('Analysis failed');

    const analysis = await res.json();

    document.getElementById('aiReportCard').style.display = 'block';
    const content = document.getElementById('aiReportContent');

    // Build report HTML from analysis response
    let reportHtml = '';

    if (analysis.analysis) {
      // Gemini AI response — render as formatted text
      reportHtml = `
        <div class="ai-section">
          <h4>🤖 AI Analysis</h4>
          <div style="white-space: pre-wrap; line-height: 1.7;">${analysis.analysis}</div>
        </div>
      `;
    }

    if (analysis.breakdown) {
      reportHtml += '<div class="ai-section"><h4>📊 Spending Breakdown</h4>';
      for (const [cat, info] of Object.entries(analysis.breakdown)) {
        const emoji = getCategoryEmoji(cat);
        const name = getCategoryName(cat);
        const amount = typeof info === 'object' ? info.total : info;
        reportHtml += `<p>${emoji} <strong>${name}</strong>: ${formatCurrency(amount)}</p>`;
      }
      reportHtml += '</div>';
    }

    if (analysis.alerts && analysis.alerts.length > 0) {
      reportHtml += '<div class="ai-section"><h4>⚠️ Alerts</h4>';
      analysis.alerts.forEach(alert => {
        reportHtml += `<p>• ${alert}</p>`;
      });
      reportHtml += '</div>';
    }

    if (analysis.tips && analysis.tips.length > 0) {
      reportHtml += '<div class="ai-section"><h4>💡 Savings Tips</h4>';
      analysis.tips.forEach(tip => {
        reportHtml += `<p>• ${tip}</p>`;
      });
      reportHtml += '</div>';
    }

    if (analysis.savings_potential) {
      reportHtml += `
        <div class="ai-section">
          <h4>💰 Savings Potential</h4>
          <p class="text-success" style="font-size: 1.3rem; font-weight: 600;">
            ${typeof analysis.savings_potential === 'number' ? formatCurrency(analysis.savings_potential) : analysis.savings_potential}
          </p>
        </div>
      `;
    }

    if (!reportHtml) {
      reportHtml = '<p class="text-muted">No data available for analysis. Add some expenses first!</p>';
    }

    // Typewriter reveal effect
    content.style.opacity = '0';
    content.innerHTML = reportHtml;
    content.style.transition = 'opacity 0.5s ease';
    setTimeout(() => { content.style.opacity = '1'; }, 50);

  } catch (err) {
    showToast('Analysis failed: ' + err.message, 'error');
    document.getElementById('aiReportCard').style.display = 'none';
  } finally {
    btn.innerHTML = '✨ Analyze My Expenses';
    btn.disabled = false;
  }
}
