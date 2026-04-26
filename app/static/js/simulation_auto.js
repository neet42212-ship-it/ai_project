function renderInstantGraphs(data) {
    console.log("Starting instant render for", data.length, "data points.");
    
    // Extract labels (index) and metrics
    const labels = data.map((_, index) => index + 1);
    const cpuData = data.map(row => row.CPU);
    const ramData = data.map(row => row.RAM);
    const gpuData = data.map(row => row.GPU);

    // Chart Options
    const getOptions = (color) => ({
        responsive: true,
        maintainAspectRatio: false,
        scales: {
            y: {
                beginAtZero: true,
                max: 100,
                grid: { color: 'rgba(255, 255, 255, 0.03)' },
                ticks: { color: '#64748b', font: { family: 'Plus Jakarta Sans' } }
            },
            x: {
                grid: { display: false },
                ticks: { color: '#475569', maxTicksLimit: 12, font: { family: 'Plus Jakarta Sans' } }
            }
        },
        plugins: {
            legend: { display: false },
            tooltip: {
                backgroundColor: '#0f172a',
                titleColor: '#fff',
                bodyColor: '#94a3b8',
                borderColor: 'rgba(255, 255, 255, 0.1)',
                borderWidth: 1,
                padding: 12,
                cornerRadius: 8,
                displayColors: false
            }
        },
        elements: {
            line: { tension: 0.4, borderCapStyle: 'round' },
            point: { radius: 0, hoverRadius: 6, backgroundColor: color }
        }
    });

    // 1. CPU Chart (Secondary - Cyan)
    new Chart(document.getElementById('cpuChart').getContext('2d'), {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                data: cpuData,
                borderColor: '#06b6d4',
                backgroundColor: createGradient('cpuChart', 'rgba(6, 182, 212, 0.15)', 'rgba(6, 182, 212, 0)'),
                borderWidth: 3,
                fill: true
            }]
        },
        options: getOptions('#06b6d4')
    });

    // 2. RAM Chart (Primary - Purple)
    new Chart(document.getElementById('ramChart').getContext('2d'), {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                data: ramData,
                borderColor: '#8b5cf6',
                backgroundColor: createGradient('ramChart', 'rgba(139, 92, 246, 0.15)', 'rgba(139, 92, 246, 0)'),
                borderWidth: 3,
                fill: true
            }]
        },
        options: getOptions('#8b5cf6')
    });

    // 3. GPU Chart (Accent - Rose)
    new Chart(document.getElementById('gpuChart').getContext('2d'), {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                data: gpuData,
                borderColor: '#fb7185',
                backgroundColor: createGradient('gpuChart', 'rgba(251, 113, 133, 0.15)', 'rgba(251, 113, 133, 0)'),
                borderWidth: 3,
                fill: true
            }]
        },
        options: getOptions('#fb7185')
    });
}

function createGradient(canvasId, colorStart, colorEnd) {
    const ctx = document.getElementById(canvasId).getContext('2d');
    const gradient = ctx.createLinearGradient(0, 0, 0, 400);
    gradient.addColorStop(0, colorStart);
    gradient.addColorStop(1, colorEnd);
    return gradient;
}

// Global hook for automatic trigger
window.addEventListener('load', () => {
    if (typeof uploadedData !== 'undefined' && uploadedData && uploadedData.length > 0) {
        renderInstantGraphs(uploadedData);
    }
});
