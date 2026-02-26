let chart = null;

// store history
let labels = [];
let prices = [];

function predictPrice() {
    let price = Number(document.getElementById("price").value);
    let crypto = document.getElementById("crypto").value;

    fetch("/predict", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            price: price,
            crypto: crypto
        })
    })
    .then(response => response.json())
    .then(data => {
        document.getElementById("result").innerText =
            "Predicted Price (" + crypto + "): " + data.prediction;

        updateChart(price, data.prediction, crypto);
    });
}

function updateChart(inputPrice, predictedPrice, crypto) {

    // push new points
    labels.push("Input");
    prices.push(inputPrice);

    labels.push("Predicted");
    prices.push(predictedPrice);

    const ctx = document.getElementById("priceChart").getContext("2d");

    if (chart !== null) {
        chart.destroy();
    }

    chart = new Chart(ctx, {
        type: "line",
        data: {
            labels: labels,
            datasets: [{
                label: crypto + " Price Trend",
                data: prices,
                borderWidth: 2,
                tension: 0.4,
                fill: false
            }]
        },
        options: {
            responsive: false,
            scales: {
                y: {
                    beginAtZero: false
                }
            }
        }
    });
}