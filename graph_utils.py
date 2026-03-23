import matplotlib
matplotlib.use("Agg")   # Required for Flask (no GUI backend)

import matplotlib.pyplot as plt
import numpy as np
import os
import time


def generate_price_graph(prices, predicted_price, crypto):

    prices = np.array(prices)

    prices = np.array(prices)

    # add zig-zag variation
    prices = prices + np.random.normal(0, prices.mean()*0.01, len(prices))

    # Days start from 1 instead of 0
    days = np.arange(1, len(prices) + 1)

    plt.figure(figsize=(10, 5))

    # =============================
    # Color based on crypto
    # =============================
    if crypto == "BTC":
        color = "#1f77b4"  # Blue
    else:
        color = "#d62728"  # Red

    # =============================
    # Forecast line with markers
    # =============================
    plt.plot(
    days,
    prices,
    linewidth=2.5,
    color=color,
    marker="o",
    linestyle="--",   # makes zig-zag visual style
    label="Forecast"
)

    # =============================
    # Confidence Band (±5%)
    # =============================
    upper = prices * 1.05
    lower = prices * 0.95

    plt.fill_between(days, lower, upper, color=color, alpha=0.15)

    # =============================
    # Final predicted point
    # =============================
    plt.scatter(
        len(prices),
        predicted_price,
        color="black",
        s=120,
        zorder=5,
        label="Final Prediction"
    )

    # =============================
    # Styling
    # =============================
    plt.title(
        f"{crypto} Price Forecast (Next {len(prices)} Days)",
        fontsize=14,
        fontweight="bold"
    )

    plt.xlabel("Future Days", fontsize=12)
    plt.ylabel("Predicted Price", fontsize=12)

    plt.grid(True, linestyle="--", alpha=0.4)

    # Show days clearly
    plt.xticks(days)

    plt.legend()

    plt.tight_layout()

    # =============================
    # Save graph
    # =============================
    os.makedirs("static/graphs", exist_ok=True)

    filename = f"prediction_{int(time.time())}.png"
    path = os.path.join("static", "graphs", filename)

    plt.savefig(path)
    plt.close()

    return f"graphs/{filename}"