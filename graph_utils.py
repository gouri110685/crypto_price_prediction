import matplotlib
matplotlib.use("Agg")   # ✅ Required for Flask (no GUI backend)

import matplotlib.pyplot as plt
import numpy as np
import os
import time


def generate_price_graph(prices, predicted_price, crypto):

    prices = np.array(prices)
    days = np.arange(len(prices))

    plt.figure(figsize=(10, 5))

    # =============================
    # Color based on crypto
    # =============================
    if crypto == "BTC":
        color = "#1f77b4"  # Blue
    else:
        color = "#d62728"  # Red

    # =============================
    # Smooth forecast line
    # =============================
    plt.plot(days, prices, linewidth=2.5, color=color)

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
        len(prices) - 1,
        predicted_price,
        color="black",
        s=100,
        zorder=5
    )

    # =============================
    # Styling
    # =============================
    plt.title(
        f"{crypto} {len(prices)-1}-Day Future Price Forecast",
        fontsize=14,
        fontweight="bold"
    )

    plt.xlabel("Future Days", fontsize=12)
    plt.ylabel("Predicted Price", fontsize=12)

    plt.grid(True, linestyle="--", alpha=0.4)
    plt.xticks(days)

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