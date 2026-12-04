function createChart(chartID, labels, totals) {
    new Chart(document.getElementById(chartID), {
        type: "line",
        data: {
            labels: labels,
            datasets: [{
                label: "Cumulative spending (£)",
                data: totals,
                borderColor: "rgb(54, 162, 235)",
                tension: 0.2
            }]
        },
        options: {
            responsive: true,
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        callback: value => `£${Number(value).toFixed(2)}`
                    }
                }
            }
        }
    });
}