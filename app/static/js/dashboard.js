// Global configuration for Chart.js to match the Indigo theme
Chart.defaults.color = '#94a3b8';
Chart.defaults.borderColor = 'rgba(255, 255, 255, 0.05)';
Chart.defaults.font.family = "'Plus Jakarta Sans', 'Inter', sans-serif";

let cpuChart, distributionChart, miniTrendChart, miniCpuChart, miniRamChart, miniGpuChart;
let maxDataPoints = 30;
let labels = [];
let cpuDataActual = [];
let cpuDataPred = [];

/**
 * Initialize all dashboard charts
 */
function initCharts() {
    const commonOptions = {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
            y: { beginAtZero: true, max: 100, grid: { color: 'rgba(255,255,255,0.03)' }, ticks: { color: '#64748b' } },
            x: { grid: { display: false }, ticks: { color: '#475569', maxTicksLimit: 8 } }
        },
        elements: { line: { tension: 0.4 }, point: { radius: 0, hoverRadius: 6 } }
    };

    const miniOptions = {
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: { x: { display: false }, y: { display: false, min: 0, max: 100 } },
        elements: { line: { tension: 0.4 }, point: { radius: 0 } }
    };

    // 1. Main Predictive Telemetry Chart (CPU Actual vs Predicted)
    const ctxCpu = document.getElementById('cpuChart').getContext('2d');
    cpuChart = new Chart(ctxCpu, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Actual CPU',
                    borderColor: '#06b6d4', // Cyan
                    borderWidth: 3,
                    data: cpuDataActual,
                    fill: true,
                    backgroundColor: 'rgba(6, 182, 212, 0.05)'
                },
                {
                    label: 'Predicted CPU',
                    borderColor: '#8b5cf6', // Purple
                    borderWidth: 2,
                    borderDash: [5, 5],
                    data: cpuDataPred,
                    fill: false
                }
            ]
        },
        options: commonOptions
    });

    // 2. Resource Distribution (Doughnut)
    const ctxDist = document.getElementById('distributionChart').getContext('2d');
    distributionChart = new Chart(ctxDist, {
        type: 'doughnut',
        data: {
            labels: ['CPU', 'RAM', 'GPU'],
            datasets: [{
                data: [33, 33, 34],
                backgroundColor: ['#06b6d4', '#8b5cf6', '#fb7185'],
                borderWidth: 0,
                hoverOffset: 15
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: '80%',
            plugins: { 
                legend: { display: false },
                tooltip: { cornerRadius: 8, padding: 12 }
            }
        }
    });

    // 3. Mini Trend (System Health)
    const ctxMini = document.getElementById('miniTrendChart').getContext('2d');
    miniTrendChart = new Chart(ctxMini, {
        type: 'line',
        data: {
            labels: Array(15).fill(''),
            datasets: [{
                data: Array(15).fill(50),
                borderColor: '#06b6d4',
                borderWidth: 2,
                pointRadius: 0,
                tension: 0.4,
                fill: true,
                backgroundColor: 'rgba(6, 182, 212, 0.1)'
            }]
        },
        options: miniOptions
    });

    // 4. Forecast Mini Charts
    miniCpuChart = new Chart(document.getElementById('miniCpuChart').getContext('2d'), {
        type: 'line',
        data: { labels: Array(15).fill(''), datasets: [{ data: Array(15).fill(0), borderColor: '#06b6d4', borderWidth: 2, fill: false }] },
        options: miniOptions
    });
    miniRamChart = new Chart(document.getElementById('miniRamChart').getContext('2d'), {
        type: 'line',
        data: { labels: Array(15).fill(''), datasets: [{ data: Array(15).fill(0), borderColor: '#8b5cf6', borderWidth: 2, fill: false }] },
        options: miniOptions
    });
    miniGpuChart = new Chart(document.getElementById('miniGpuChart').getContext('2d'), {
        type: 'line',
        data: { labels: Array(15).fill(''), datasets: [{ data: Array(15).fill(0), borderColor: '#fb7185', borderWidth: 2, fill: false }] },
        options: miniOptions
    });
}

/**
 * Main Loop: Fetch Telemetry -> Fetch Prediction -> Update UI
 */
async function liveRefreshLoop() {
    try {
        // 1. Get Live Telemetry
        const telemetryResponse = await fetch('/real_time_data');
        if (!telemetryResponse.ok) throw new Error("Telemetry fetch failed");
        const telemetry = await telemetryResponse.json();

        // 2. Get AI Prediction for this Telemetry
        const predictionResponse = await fetch('/predict', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ 
                cpu: telemetry.cpu, 
                ram: telemetry.ram, 
                gpu: telemetry.gpu,
                features: telemetry.features // Use the backend-provided features for accuracy
            })
        });
        if (!predictionResponse.ok) throw new Error("Prediction fetch failed");
        const pred = await predictionResponse.json();

        // 3. Update Text/Badges
        updateTextMetrics(telemetry, pred);
        
        // 4. Update Charts
        updateCharts(telemetry, pred);

    } catch (error) {
        console.error("Dashboard Sync Error:", error);
    }
}

function updateTextMetrics(t, p) {
    // Prediction Values (Using backend keys: next_cpu, next_ram, next_gpu)
    document.getElementById('pred-cpu').innerText = Math.round(p.next_cpu) + '%';
    document.getElementById('pred-ram').innerText = Math.round(p.next_ram) + '%';
    document.getElementById('pred-gpu').innerText = Math.round(p.next_gpu) + '%';
    
    // Legend Percentages
    document.getElementById('dist-cpu').innerText = Math.round(t.cpu) + '%';
    document.getElementById('dist-ram').innerText = Math.round(t.ram) + '%';
    document.getElementById('dist-gpu').innerText = Math.round(t.gpu) + '%';

    // System Health Stress
    const stress = (t.cpu + t.ram + t.gpu) / 3;
    const stressEl = document.getElementById('stress-val');
    const healthEl = document.getElementById('total-stress');
    
    if (stressEl) stressEl.innerText = Math.round(stress);
    if (healthEl) {
        healthEl.innerText = stress > 80 ? 'CRITICAL' : (stress > 55 ? 'WARNING' : 'OPTIMAL');
        healthEl.className = 'fw-bold mt-2 ' + (stress > 80 ? 'text-danger' : (stress > 55 ? 'text-warning' : 'text-primary'));
    }

    // Sync physical sliders so they match the "Live" data
    const cpuIn = document.getElementById('cpuInput');
    const ramIn = document.getElementById('ramInput');
    const gpuIn = document.getElementById('gpuInput');
    
    if (cpuIn) { cpuIn.value = Math.round(t.cpu); document.getElementById('cpuVal').innerText = Math.round(t.cpu) + '%'; }
    if (ramIn) { ramIn.value = Math.round(t.ram); document.getElementById('ramVal').innerText = Math.round(t.ram) + '%'; }
    if (gpuIn) { gpuIn.value = Math.round(t.gpu); document.getElementById('gpuVal').innerText = Math.round(t.gpu) + '%'; }
}

function updateCharts(t, p) {
    const now = t.timestamp || new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    
    // 1. Update Main Line Chart Arrays
    if (labels.length >= maxDataPoints) {
        labels.shift();
        cpuDataActual.shift();
        cpuDataPred.shift();
    }
    labels.push(now);
    cpuDataActual.push(t.cpu);
    cpuDataPred.push(p.next_cpu);
    
    if (cpuChart) cpuChart.update('none');

    // 2. Update Doughnut
    if (distributionChart) {
        distributionChart.data.datasets[0].data = [t.cpu, t.ram, t.gpu];
        distributionChart.update();
    }

    // 3. Update Health Trend
    if (miniTrendChart) {
        const stress = (t.cpu + t.ram + t.gpu) / 3;
        miniTrendChart.data.datasets[0].data.shift();
        miniTrendChart.data.datasets[0].data.push(stress);
        miniTrendChart.update();
    }

    // 4. Update Forecast Minis
    const updateMini = (chart, val) => {
        if (!chart) return;
        chart.data.datasets[0].data.shift();
        chart.data.datasets[0].data.push(val);
        chart.update('none');
    };
    updateMini(miniCpuChart, p.next_cpu);
    updateMini(miniRamChart, p.next_ram);
    updateMini(miniGpuChart, p.next_gpu);
}

// Time Range Handlers
document.querySelectorAll('.btn-group .btn').forEach(btn => {
    btn.addEventListener('click', (e) => {
        // Update active state UI
        document.querySelectorAll('.btn-group .btn').forEach(b => b.classList.remove('active'));
        e.target.classList.add('active');

        // Change max data points based on selection
        const range = e.target.innerText.toLowerCase();
        if (range === '1m') maxDataPoints = 40;
        else if (range === '5m') maxDataPoints = 200;
        else maxDataPoints = 30; // Live mode default

        console.log("Time range shifted to:", range, "| Max points:", maxDataPoints);
    });
});

// Bootstrapper
document.addEventListener("DOMContentLoaded", () => {
    initCharts();
    liveRefreshLoop();
    setInterval(() => {
        const container = document.getElementById('dashboard-container');
        if (container && container.dataset.mode === 'live') {
            liveRefreshLoop();
        }
    }, 1500);
});
