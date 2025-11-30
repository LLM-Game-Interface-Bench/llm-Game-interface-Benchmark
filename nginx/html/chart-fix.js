// 차트 인스턴스 저장
let chartInstances = {};

function destroyExistingCharts() {
    ['successChart', 'agentChart', 'modelChart', 'scatterChart'].forEach(chartId => {
        if (chartInstances[chartId]) {
            chartInstances[chartId].destroy();
            delete chartInstances[chartId];
        }
        // Clear canvas
        const canvas = document.getElementById(chartId);
        if (canvas) {
            const ctx = canvas.getContext('2d');
            ctx.clearRect(0, 0, canvas.width, canvas.height);
        }
    });
}

function createSuccessChart(stats) {
    const ctx = document.getElementById('successChart').getContext('2d');
    
    chartInstances.successChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['High Success (≥80%)', 'Medium Success (50-80%)', 'Low Success (<50%)'],
            datasets: [{
                data: [
                    stats.success_rate.high_success_count,
                    stats.total_episodes - stats.success_rate.high_success_count - stats.success_rate.low_success_count,
                    stats.success_rate.low_success_count
                ],
                backgroundColor: ['#10b981', '#f59e0b', '#ef4444'],
                borderColor: ['#059669', '#d97706', '#dc2626'],
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: { color: '#e2e8f0', font: { size: 12 } }
                }
            }
        }
    });
}

function createAgentChart(stats) {
    const ctx = document.getElementById('agentChart').getContext('2d');
    
    const labels = stats.agent_comparison.map(item => item.type);
    const successData = stats.agent_comparison.map(item => item.avg_success * 100);
    const scoreData = stats.agent_comparison.map(item => item.avg_score);
    
    chartInstances.agentChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Avg Success Rate (%)',
                    data: successData,
                    backgroundColor: '#667eea',
                    borderColor: '#5a67d8',
                    borderWidth: 1,
                    yAxisID: 'y'
                },
                {
                    label: 'Avg Score',
                    data: scoreData,
                    backgroundColor: '#764ba2',
                    borderColor: '#6b46c1',
                    borderWidth: 1,
                    yAxisID: 'y1'
                }
            ]
        },
        options: {
            responsive: true,
            scales: {
                y: {
                    type: 'linear',
                    display: true,
                    position: 'left',
                    ticks: { color: '#e2e8f0' },
                    grid: { color: 'rgba(102, 126, 234, 0.1)' }
                },
                y1: {
                    type: 'linear',
                    display: true,
                    position: 'right',
                    ticks: { color: '#e2e8f0' },
                    grid: { drawOnChartArea: false }
                },
                x: {
                    ticks: { color: '#e2e8f0' },
                    grid: { color: 'rgba(102, 126, 234, 0.1)' }
                }
            },
            plugins: {
                legend: {
                    labels: { color: '#e2e8f0', font: { size: 12 } }
                }
            }
        }
    });
}

function createModelChart(stats) {
    const ctx = document.getElementById('modelChart').getContext('2d');
    
    const topModels = stats.model_performance.slice(0, 5);
    const labels = topModels.map(item => item.model || 'Unknown');
    const successData = topModels.map(item => item.avg_success * 100);
    
    chartInstances.modelChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Average Success Rate (%)',
                data: successData,
                backgroundColor: '#f093fb',
                borderColor: '#e879f9',
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            indexAxis: 'y',
            scales: {
                x: {
                    ticks: { color: '#e2e8f0' },
                    grid: { color: 'rgba(102, 126, 234, 0.1)' }
                },
                y: {
                    ticks: { color: '#e2e8f0' },
                    grid: { color: 'rgba(102, 126, 234, 0.1)' }
                }
            },
            plugins: {
                legend: {
                    labels: { color: '#e2e8f0', font: { size: 12 } }
                }
            }
        }
    });
}

function createScatterChart(stats) {
    const ctx = document.getElementById('scatterChart').getContext('2d');
    
    const scatterData = stats.agent_comparison.map((item, index) => ({
        x: item.avg_time,
        y: item.avg_score,
        label: item.type
    }));
    
    chartInstances.scatterChart = new Chart(ctx, {
        type: 'scatter',
        data: {
            datasets: [{
                label: 'Score vs Generation Time',
                data: scatterData,
                backgroundColor: '#667eea',
                borderColor: '#5a67d8',
                borderWidth: 2,
                pointRadius: 6
            }]
        },
        options: {
            responsive: true,
            scales: {
                x: {
                    title: {
                        display: true,
                        text: 'Generation Time (s)',
                        color: '#e2e8f0'
                    },
                    ticks: { color: '#e2e8f0' },
                    grid: { color: 'rgba(102, 126, 234, 0.1)' }
                },
                y: {
                    title: {
                        display: true,
                        text: 'Average Score',
                        color: '#e2e8f0'
                    },
                    ticks: { color: '#e2e8f0' },
                    grid: { color: 'rgba(102, 126, 234, 0.1)' }
                }
            },
            plugins: {
                legend: {
                    labels: { color: '#e2e8f0', font: { size: 12 } }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const point = context.parsed;
                            return `Score: ${point.y.toFixed(2)}, Time: ${point.x.toFixed(2)}s`;
                        }
                    }
                }
            }
        }
    });
}