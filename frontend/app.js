// Chart instances registry (to prevent redraw bugs)
const charts = {
  dauTrend: null,
  revenueTrend: null,
  comparison: null,
  retention: null
};

// Application State
const state = {
  apiBase: window.location.origin,
  geminiKey: localStorage.getItem('gemini_api_key') || '',
  metrics: null
};

// DOM Elements
const elements = {
  // Screens
  screenUpload: document.getElementById('screen-upload'),
  screenLoading: document.getElementById('screen-loading'),
  screenDashboard: document.getElementById('screen-dashboard'),
  screenInsights: document.getElementById('screen-insights'),
  
  // Header / Badges
  dataStatusBadge: document.getElementById('data-status-badge'),
  btnApiSettings: document.getElementById('btn-api-settings'),
  
  // Upload
  uploadZone: document.getElementById('upload-zone'),
  fileInput: document.getElementById('csv-file-input'),
  btnDownloadSample: document.getElementById('btn-download-sample'),
  
  // Loading
  loadingTitle: document.getElementById('loading-title'),
  loadingSubtitle: document.getElementById('loading-subtitle'),
  loadProgress: document.getElementById('load-progress'),
  
  // Dashboard
  btnBackUpload: document.getElementById('btn-back-upload'),
  dashboardMetaText: document.getElementById('dashboard-meta-text'),
  btnGetInsights: document.getElementById('btn-get-insights'),
  
  // KPIs
  kpiDauVal: document.querySelector('#kpi-dau .kpi-value'),
  kpiDauTrend: document.getElementById('kpi-dau-trend'),
  kpiWauVal: document.querySelector('#kpi-wau .kpi-value'),
  kpiWauTrend: document.getElementById('kpi-wau-trend'),
  kpiMauVal: document.querySelector('#kpi-mau .kpi-value'),
  kpiMauTrend: document.getElementById('kpi-mau-trend'),
  kpiRetentionVal: document.querySelector('#kpi-retention .kpi-value'),
  kpiRetentionTrend: document.getElementById('kpi-retention-trend'),
  kpiRevenueVal: document.querySelector('#kpi-revenue .kpi-value'),
  kpiRevenueTrend: document.getElementById('kpi-revenue-trend'),
  kpiRevenueCard: document.getElementById('kpi-revenue'),
  
  // Revenue Chart Container
  revenueChartCard: document.getElementById('revenue-chart-card'),
  revenueEmptyOverlay: document.getElementById('revenue-empty-overlay'),
  
  // Cohort bars
  barD1: document.getElementById('bar-d1'),
  barD7: document.getElementById('bar-d7'),
  barD30: document.getElementById('bar-d30'),
  valD1: document.getElementById('val-d1'),
  valD7: document.getElementById('val-d7'),
  valD30: document.getElementById('val-d30'),
  
  // Insights Screen
  btnBackDashboard: document.getElementById('btn-back-dashboard'),
  mockInsightsBadge: document.getElementById('mock-insights-badge'),
  insightGeneralSummary: document.getElementById('insight-general-summary'),
  decliningContainer: document.getElementById('declining-metrics-container'),
  improvingContainer: document.getElementById('improving-metrics-container'),
  
  // API Key Modal
  apiModal: document.getElementById('api-modal'),
  btnCloseModal: document.getElementById('btn-close-modal'),
  geminiKeyInput: document.getElementById('gemini-key-input'),
  btnSaveKey: document.getElementById('btn-save-key'),
  btnClearKey: document.getElementById('btn-clear-key'),
  
  // Toast
  toast: document.getElementById('toast'),
  toastMessage: document.getElementById('toast-message')
};

// Initialize Application
document.addEventListener('DOMContentLoaded', () => {
  setupEventListeners();
  updateStatusBadge();
});

// Toast Utility
function showToast(message, isError = false) {
  elements.toastMessage.textContent = message;
  if (isError) {
    elements.toast.style.borderColor = 'var(--accent-rose)';
  } else {
    elements.toast.style.borderColor = 'var(--accent-purple)';
  }
  elements.toast.classList.add('show');
  setTimeout(() => {
    elements.toast.classList.remove('show');
  }, 3500);
}

// Update App Header Status Badge
function updateStatusBadge() {
  if (state.metrics) {
    elements.dataStatusBadge.classList.add('active');
    elements.dataStatusBadge.querySelector('.status-text').textContent = 'Dataset Active';
  } else {
    elements.dataStatusBadge.classList.remove('active');
    elements.dataStatusBadge.querySelector('.status-text').textContent = 'No Dataset';
  }
  
  // Check API Key indicator
  if (state.geminiKey) {
    elements.btnApiSettings.style.borderColor = 'var(--accent-purple)';
    elements.btnApiSettings.style.color = 'var(--accent-purple)';
  } else {
    elements.btnApiSettings.style.borderColor = 'var(--border-color)';
    elements.btnApiSettings.style.color = 'var(--text-primary)';
  }
}

// Setup Event Listeners
function setupEventListeners() {
  // Screen Transitions
  elements.btnBackUpload.addEventListener('click', () => showScreen('upload'));
  elements.btnBackDashboard.addEventListener('click', () => showScreen('dashboard'));
  
  // Drag & Drop
  elements.uploadZone.addEventListener('click', () => {
    elements.fileInput.click();
  });
  elements.fileInput.addEventListener('change', (e) => {
    if (e.target.files.length > 0) handleFile(e.target.files[0]);
  });
  
  elements.uploadZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    elements.uploadZone.classList.add('dragover');
  });
  
  elements.uploadZone.addEventListener('dragleave', () => {
    elements.uploadZone.classList.remove('dragover');
  });
  
  elements.uploadZone.addEventListener('drop', (e) => {
    e.preventDefault();
    elements.uploadZone.classList.remove('dragover');
    if (e.dataTransfer.files.length > 0) {
      handleFile(e.dataTransfer.files[0]);
    }
  });

  // Modal actions
  elements.btnApiSettings.addEventListener('click', () => {
    elements.geminiKeyInput.value = state.geminiKey;
    elements.apiModal.classList.add('active');
  });
  
  elements.btnCloseModal.addEventListener('click', () => {
    elements.apiModal.classList.remove('active');
  });
  
  elements.btnSaveKey.addEventListener('click', () => {
    const key = elements.geminiKeyInput.value.trim();
    state.geminiKey = key;
    localStorage.setItem('gemini_api_key', key);
    elements.apiModal.classList.remove('active');
    updateStatusBadge();
    showToast(key ? 'Gemini API Key Saved!' : 'Settings updated.');
  });
  
  elements.btnClearKey.addEventListener('click', () => {
    state.geminiKey = '';
    localStorage.removeItem('gemini_api_key');
    elements.geminiKeyInput.value = '';
    elements.apiModal.classList.remove('active');
    updateStatusBadge();
    showToast('Gemini API Key Cleared.');
  });
  
  // AI Insights triggers
  elements.btnGetInsights.addEventListener('click', triggerGenerateInsights);
}

// Router Utility to toggle pages
function showScreen(screenId) {
  const screens = [elements.screenUpload, elements.screenLoading, elements.screenDashboard, elements.screenInsights];
  screens.forEach(s => s.classList.remove('active'));
  
  if (screenId === 'upload') elements.screenUpload.classList.add('active');
  if (screenId === 'loading') elements.screenLoading.classList.add('active');
  if (screenId === 'dashboard') elements.screenDashboard.classList.add('active');
  if (screenId === 'insights') elements.screenInsights.classList.add('active');
}

// Handle Upload file
function handleFile(file) {
  if (!file.name.endsWith('.csv')) {
    showToast('Please upload a valid CSV file.', true);
    return;
  }
  
  showScreen('loading');
  simulateLoadingProgress(0);
  
  const formData = new FormData();
  formData.append('file', file);
  
  // Start server upload request
  fetch(`${state.apiBase}/api/upload`, {
    method: 'POST',
    body: formData
  })
  .then(response => {
    if (!response.ok) {
      return response.json().then(err => { throw new Error(err.detail || 'Upload failed'); });
    }
    return response.json();
  })
  .then(data => {
    simulateLoadingProgress(50);
    // Fetch newly calculated metrics
    return fetch(`${state.apiBase}/api/metrics`);
  })
  .then(response => response.json())
  .then(metrics => {
    state.metrics = metrics;
    updateStatusBadge();
    simulateLoadingProgress(100, () => {
      populateDashboard(metrics);
      showScreen('dashboard');
      showToast('Analytics computed successfully!');
    });
  })
  .catch(err => {
    showScreen('upload');
    showToast(err.message, true);
  });
}

// Progress animation helper
function simulateLoadingProgress(targetVal, onComplete) {
  let cur = parseFloat(elements.loadProgress.style.width) || 0;
  
  if (targetVal === 0) {
    elements.loadingTitle.textContent = "Parsing Analytics...";
    elements.loadingSubtitle.textContent = "Formatting timestamps and checking schemas...";
    elements.loadProgress.style.width = '10%';
    return;
  }
  
  if (targetVal === 50) {
    elements.loadingTitle.textContent = "Calculating Metrics...";
    elements.loadingSubtitle.textContent = "Aggregating active users and retention matrix cohorts...";
    elements.loadProgress.style.width = '60%';
    return;
  }
  
  if (targetVal === 100) {
    elements.loadingTitle.textContent = "Ready!";
    elements.loadingSubtitle.textContent = "Populating layout charts...";
    elements.loadProgress.style.width = '100%';
    setTimeout(() => {
      elements.loadProgress.style.width = '0%';
      if (onComplete) onComplete();
    }, 400);
  }
}

// Populate Dashboard Cards and Charts
function populateDashboard(metrics) {
  // 1. Meta Context text
  elements.dashboardMetaText.textContent = `CSV: ${metrics.summary.total_records.toLocaleString()} events. Period: ${metrics.summary.start_date} to ${metrics.summary.end_date}`;
  
  // 2. Populate KPIs Card
  populateKpiCard('dau', metrics.kpis.dau);
  populateKpiCard('wau', metrics.kpis.wau);
  populateKpiCard('mau', metrics.kpis.mau);
  populateKpiCard('retention', metrics.kpis.retention, '%');
  
  // Revenue Card toggle
  if (metrics.kpis.revenue_growth.has_revenue) {
    elements.kpiRevenueCard.style.display = 'flex';
    populateKpiCard('revenue', metrics.kpis.revenue_growth, '%');
    elements.revenueChartCard.classList.remove('hidden');
    elements.revenueEmptyOverlay.classList.add('hidden');
  } else {
    elements.kpiRevenueCard.style.display = 'none';
    elements.revenueChartCard.classList.remove('hidden'); // keep card visible but show message
    elements.revenueEmptyOverlay.classList.remove('hidden');
  }
  
  // 3. Populate Cohort Table
  elements.barD1.style.width = `${metrics.cohorts.day_1}%`;
  elements.valD1.textContent = `${metrics.cohorts.day_1}%`;
  
  elements.barD7.style.width = `${metrics.cohorts.day_7}%`;
  elements.valD7.textContent = `${metrics.cohorts.day_7}%`;
  
  elements.barD30.style.width = `${metrics.cohorts.day_30}%`;
  elements.valD30.textContent = `${metrics.cohorts.day_30}%`;
  
  // 4. Render Chart.js items
  renderCharts(metrics);
}

// Individual Card Helper
function populateKpiCard(key, kpi, suffix = '') {
  const valueEl = document.querySelector(`#kpi-${key} .kpi-value`);
  const trendEl = document.getElementById(`kpi-${key}-trend`);
  
  valueEl.textContent = kpi.value.toLocaleString() + suffix;
  
  // Reset classes
  trendEl.className = 'kpi-trend';
  trendEl.classList.add(`trend-${kpi.status}`);
  trendEl.textContent = kpi.status;
}

// Chart.js Generators
function renderCharts(metrics) {
  // Destroy previous charts if they exist
  Object.keys(charts).forEach(key => {
    if (charts[key]) {
      charts[key].destroy();
      charts[key] = null;
    }
  });

  const ctxDau = document.getElementById('chart-dau-trend').getContext('2d');
  const ctxRev = document.getElementById('chart-revenue-trend').getContext('2d');
  const ctxComp = document.getElementById('chart-comparison').getContext('2d');
  const ctxRet = document.getElementById('chart-retention').getContext('2d');
  
  const commonOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        labels: { color: '#94a3b8', font: { family: 'Inter', size: 11 } }
      }
    },
    scales: {
      x: {
        grid: { color: 'rgba(255, 255, 255, 0.04)' },
        ticks: { color: '#64748b', font: { family: 'Inter', size: 10 } }
      },
      y: {
        grid: { color: 'rgba(255, 255, 255, 0.04)' },
        ticks: { color: '#64748b', font: { family: 'Inter', size: 10 } }
      }
    }
  };

  // Chart 1: DAU Trend (Line)
  charts.dauTrend = new Chart(ctxDau, {
    type: 'line',
    data: {
      labels: metrics.trends.dates,
      datasets: [{
        label: 'DAU',
        data: metrics.trends.dau,
        borderColor: '#a855f7',
        backgroundColor: 'rgba(168, 85, 247, 0.08)',
        fill: true,
        tension: 0.3,
        borderWidth: 2,
        pointRadius: 2
      }]
    },
    options: commonOptions
  });

  // Chart 2: Revenue Trend (Line)
  if (metrics.kpis.revenue_growth.has_revenue) {
    charts.revenueTrend = new Chart(ctxRev, {
      type: 'line',
      data: {
        labels: metrics.trends.dates,
        datasets: [{
          label: 'Daily Revenue ($)',
          data: metrics.trends.revenue,
          borderColor: '#10b981',
          backgroundColor: 'rgba(16, 185, 129, 0.08)',
          fill: true,
          tension: 0.3,
          borderWidth: 2,
          pointRadius: 2
        }]
      },
      options: commonOptions
    });
  }

  // Chart 3: DAU vs WAU vs MAU Comparison (Bar/Line Mix)
  charts.comparison = new Chart(ctxComp, {
    type: 'line',
    data: {
      labels: metrics.trends.dates,
      datasets: [
        {
          label: 'MAU',
          data: metrics.trends.mau,
          borderColor: '#ec4899',
          borderWidth: 2,
          pointRadius: 0,
          fill: false,
          tension: 0.1
        },
        {
          label: 'WAU',
          data: metrics.trends.wau,
          borderColor: '#6366f1',
          borderWidth: 2,
          pointRadius: 0,
          fill: false,
          tension: 0.1
        },
        {
          label: 'DAU',
          data: metrics.trends.dau,
          borderColor: '#a855f7',
          borderWidth: 1.5,
          pointRadius: 0,
          fill: false,
          tension: 0.1
        }
      ]
    },
    options: commonOptions
  });

  // Chart 4: Retention vs Churn (Donut)
  charts.retention = new Chart(ctxRet, {
    type: 'doughnut',
    data: {
      labels: ['D7 Retention', 'Churned'],
      datasets: [{
        data: [metrics.retention_donut.retention, metrics.retention_donut.churn],
        backgroundColor: ['#10b981', 'rgba(244, 63, 94, 0.15)'],
        borderColor: ['#0a0a0f', '#0a0a0f'],
        borderWidth: 2
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: '70%',
      plugins: {
        legend: {
          position: 'right',
          labels: { color: '#94a3b8', font: { family: 'Inter', size: 11 } }
        }
      }
    }
  });
}

// Generate Insights Screen
function triggerGenerateInsights() {
  showScreen('loading');
  elements.loadingTitle.textContent = "AI Analyst Reviewing...";
  elements.loadingSubtitle.textContent = "Querying Gemini and running diagnostic experiments...";
  elements.loadProgress.style.width = '35%';
  
  // Headers configuration (Include dynamic api key if available)
  const headers = {};
  if (state.geminiKey) {
    headers['X-Gemini-Key'] = state.geminiKey;
  }
  
  fetch(`${state.apiBase}/api/insights`, {
    headers: headers
  })
  .then(response => {
    elements.loadProgress.style.width = '70%';
    if (!response.ok) {
      throw new Error('Could not fetch AI recommendations.');
    }
    return response.json();
  })
  .then(insights => {
    elements.loadProgress.style.width = '100%';
    setTimeout(() => {
      populateInsights(insights);
      showScreen('insights');
    }, 300);
  })
  .catch(err => {
    showScreen('dashboard');
    showToast(err.message, true);
  });
}

// Render dynamic lists for insights
function populateInsights(insights) {
  // Handle Simulation Mode indicator
  if (insights.is_mock) {
    elements.mockInsightsBadge.classList.remove('hidden');
  } else {
    elements.mockInsightsBadge.classList.add('hidden');
  }
  
  // General summary
  elements.insightGeneralSummary.textContent = insights.general_recommendation;
  
  // Clear lists
  elements.decliningContainer.innerHTML = '';
  elements.improvingContainer.innerHTML = '';
  
  // 1. Declining items
  if (insights.declining && insights.declining.length > 0) {
    insights.declining.forEach(item => {
      const card = createInsightCard(item, 'declining');
      elements.decliningContainer.appendChild(card);
    });
  } else {
    elements.decliningContainer.innerHTML = '<div class="glass-panel insight-item"><p>No declining metrics identified. Excellent job!</p></div>';
  }
  
  // 2. Improving items
  if (insights.improving && insights.improving.length > 0) {
    insights.improving.forEach(item => {
      const card = createInsightCard(item, 'improving');
      elements.improvingContainer.appendChild(card);
    });
  } else {
    elements.improvingContainer.innerHTML = '<div class="glass-panel insight-item"><p>No significant improving trajectories identified. Focus on stabilizing current levels.</p></div>';
  }
}

// Helper to construct dynamic insight panel element
function createInsightCard(item, type) {
  const card = document.createElement('div');
  card.className = 'glass-panel insight-item';
  
  const header = document.createElement('div');
  header.className = 'insight-metric-header';
  
  const title = document.createElement('h4');
  title.textContent = item.metric_name;
  
  const trend = document.createElement('span');
  trend.className = 'insight-trend-text';
  trend.textContent = item.trend;
  
  header.appendChild(title);
  header.appendChild(trend);
  card.appendChild(header);
  
  // Section: Reasons / Positive Drivers
  const bulletsSection = document.createElement('div');
  bulletsSection.className = 'insight-bullets-section';
  
  const subTitle = document.createElement('span');
  subTitle.className = 'insight-section-title';
  subTitle.textContent = type === 'declining' ? 'Possible Reasons' : 'Positive Drivers';
  
  const list = document.createElement('ul');
  list.className = `bullet-list ${type === 'declining' ? 'danger-bullets' : 'success-bullets'}`;
  
  const items = type === 'declining' ? item.possible_reasons : item.positive_drivers;
  items.forEach(bulletText => {
    const li = document.createElement('li');
    li.textContent = bulletText;
    list.appendChild(li);
  });
  
  bulletsSection.appendChild(subTitle);
  bulletsSection.appendChild(list);
  card.appendChild(bulletsSection);
  
  // Section: Recommended Actions / Next Steps
  const actionSection = document.createElement('div');
  actionSection.className = 'insight-bullets-section';
  
  const actionTitle = document.createElement('span');
  actionTitle.className = 'insight-section-title';
  actionTitle.textContent = type === 'declining' ? 'Recommended Actions' : 'Next Steps';
  
  const actionList = document.createElement('ul');
  actionList.className = 'bullet-list';
  
  const actionItems = type === 'declining' ? item.recommended_actions : item.next_steps;
  actionItems.forEach(bulletText => {
    const li = document.createElement('li');
    li.textContent = bulletText;
    actionList.appendChild(li);
  });
  
  actionSection.appendChild(actionTitle);
  actionSection.appendChild(actionList);
  card.appendChild(actionSection);
  
  return card;
}
