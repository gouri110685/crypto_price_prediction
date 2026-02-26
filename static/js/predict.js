let chart = null;

function predictPrice() {
    const crypto = document.getElementById("crypto").value;
    const price = parseFloat(document.getElementById("price").value);

    if (!price || price <= 0) {
        alert("Please enter a valid price");
        return;
    }

    fetch("/predict", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            crypto: crypto,
            price: price
        })
    })
    .then(res => res.json())
    .then(data => {
        document.getElementById("result").innerText =
            "Predicted Price: " + data.prediction;

        drawGraph(price, data.prediction, crypto);
    });
}

function drawGraph(inputPrice, predictedPrice, crypto) {

    const ctx = document.getElementById("priceChart").getContext("2d");

    if (chart) {
        chart.destroy();
    }

    // Generate trend-style data (looks like real crypto graph)
    const prices = [
        inputPrice * 0.95,
        inputPrice * 0.97,
        inputPrice * 0.99,
        inputPrice,
        predictedPrice
    ];

    const labels = [
        "Day -4",
        "Day -3",
        "Day -2",
        "Today",
        "Prediction"
    ];

    chart = new Chart(ctx, {
        type: "line",
        data: {
            labels: labels,
            datasets: [{
                label: crypto + " Price Trend",
                data: prices,
                borderColor: "#00c6ff",
                backgroundColor: "rgba(0, 198, 255, 0.35)",
                borderWidth: 3,
                tension: 0.45,
                fill: true,
                pointRadius: 5,
                pointBackgroundColor: "#ffffff",
                pointBorderColor: "#00c6ff"
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    labels: {
                        color: "#ffffff",
                        font: { size: 14 }
                    }
                }
            },
            scales: {
                x: {
                    ticks: { color: "#ffffff" },
                    grid: { color: "rgba(255,255,255,0.1)" }
                },
                y: {
                    ticks: { color: "#ffffff" },
                    grid: { color: "rgba(255,255,255,0.1)" }
                }
            }
        }
    });
}