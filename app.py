from graph_utils import generate_price_graph
from flask import Flask, render_template, request, session, redirect, flash, url_for
import time
from database import get_connection, create_tables
import numpy as np
import sqlite3
import pandas as pd
import os
import pickle 
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = "admin_secret_key"

# ======================
# CREATE TABLES
# ======================
create_tables()

# ======================
# LOAD DATASET SAFELY
# ======================
latest_price = 0

if os.path.exists("Bitcoin.csv"):
    btc_data = pd.read_csv("Bitcoin.csv")
    latest_price = btc_data["Close"].iloc[-1]

# ======================
# HOME
# ======================
@app.route("/")
def home():
    return render_template("index.html")

# ======================
# ABOUT
# ======================
@app.route("/about")
def about():
    return render_template("about.html")

# ======================
# CONTACT
# ======================
@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        message = request.form["message"]

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "INSERT INTO contact_messages (name, email, message) VALUES (?, ?, ?)",
            (name, email, message)
        )

        conn.commit()
        conn.close()

        flash("Message sent successfully!", "success")
        return redirect("/contact")

    return render_template("contact.html")

# ======================
# USER LOGIN
# ======================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")

        conn = get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM users WHERE email=?", (email,))
        user = cursor.fetchone()
        conn.close()

        if user is None:
            flash("Email not registered", "error")
            return redirect("/login")

        session.clear()
        session["logged_in"] = True
        session["admin"] = False
        session["user_id"] = user["id"]
        session["user_name"] = user["name"]

        return redirect("/predict")

    return render_template("login.html")

# ======================
# REGISTER
# ======================
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if password != confirm_password:
            flash("Passwords do not match", "error")
            return redirect("/register")

        conn = get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute(
                "INSERT INTO users (name, email, username, password) VALUES (?, ?, ?, ?)",
                (name, email, name, password)
            )

            conn.commit()
            conn.close()

            flash("Registration successful!", "success")
            return redirect("/login")

        except sqlite3.IntegrityError:
            flash("Email already registered.", "error")

    return render_template("register.html")

# ======================
# PREDICT PAGE
# ======================
@app.route("/predict", methods=["GET", "POST"])
def predict():

    if not session.get("logged_in"):
        flash("Please login first", "warning")
        return redirect("/login")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT COUNT(*) FROM predictions WHERE user_id=?",
        (session.get("user_id"),)
    )
    count = cursor.fetchone()[0]

    limit_reached = count >= 5

    # ======================
    # CHECK PREMIUM STATUS
    # ======================
    cursor.execute(
        "SELECT is_premium FROM users WHERE id=?",
        (session.get("user_id"),)
    )
    user_data = cursor.fetchone()
    is_premium = user_data[0] if user_data else 0

    conn.close()

    # If limit reached and not premium → redirect to payment
    if limit_reached and not is_premium:
        flash("Free limit reached. Please complete payment.", "error")
        return redirect("/payment")

    prediction = None
    trend = None
    alert_type = None
    input_price = None
    crypto_selected = None
    graph = None
    future_prices = []
    selected_model = "linear"

    if request.method == "POST":

        crypto_selected = request.form["crypto"]
        selected_model = request.form.get("model", "linear")

        if crypto_selected == "BTC":
            linear_model = pickle.load(open("models/linear_bitcoin.pkl", "rb"))
            random_forest_model = pickle.load(open("models/rf_bitcoin.pkl", "rb"))

        elif crypto_selected == "ETH":
            linear_model = pickle.load(open("models/linear_ethereum.pkl", "rb"))
            random_forest_model = pickle.load(open("models/rf_ethereum.pkl", "rb"))

        else:
            flash("Invalid cryptocurrency selected.", "error")
            return redirect("/predict")

        forecast_days = 5

        try:
            input_price = float(request.form["price"])
        except ValueError:
            flash("Please enter valid price", "error")
            return redirect("/predict")

        current_price = input_price

        for _ in range(forecast_days):

            if selected_model == "linear":
                next_price = linear_model.predict(
                    np.array([[current_price]])
                )[0]

            elif selected_model == "random_forest":
                next_price = random_forest_model.predict(
                    np.array([[current_price]])
                )[0]

            else:
                flash("Invalid model selected.", "error")
                return redirect("/predict")

            next_price = round(float(next_price), 2)

            future_prices.append(next_price)
            current_price = next_price

        prediction = future_prices[-1]

        if prediction > input_price:
            trend = "Increase 📈"
            alert_type = "success"
        elif prediction < input_price:
            trend = "Decrease 📉"
            alert_type = "error"
        else:
            trend = "Stable ⚖"
            alert_type = "warning"

        graph = generate_price_graph(
            future_prices,
            prediction,
            crypto_selected
        )

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """INSERT INTO predictions
            (user_id, user_name, crypto, input_price,
             predicted_price, graph)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (
                session.get("user_id"),
                session.get("user_name"),
                crypto_selected,
                input_price,
                prediction,
                graph
            )
        )

        conn.commit()
        conn.close()

    return render_template(
        "predict.html",
        prediction=prediction,
        trend=trend,
        alert_type=alert_type,
        input_price=input_price,
        crypto_selected=crypto_selected,
        graph=graph,
        future_prices=future_prices,
        selected_model=selected_model,
        limit_reached=limit_reached
    )

# ======================
# PAYMENT PAGE
# ======================
@app.route("/payment")
def payment_page():

    if not session.get("logged_in"):
        return redirect("/login")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM payment_settings LIMIT 1")
    settings = cursor.fetchone()

    conn.close()

    return render_template("payment.html", settings=settings)

# ======================
# INITIATE PAYMENT
# ======================
@app.route("/pay/<method>")
def initiate_payment(method):

    if not session.get("logged_in"):
        return redirect("/login")

    user_id = session.get("user_id")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT amount, upi_id FROM payment_settings LIMIT 1")
    amount, upi_id = cursor.fetchone()

    txn_id = f"TXN{int(time.time())}"

    cursor.execute("""
        INSERT INTO payments (user_id, amount, payment_method, transaction_id, status)
        VALUES (?, ?, ?, ?, ?)
    """, (user_id, amount, method, txn_id, "pending"))

    conn.commit()
    conn.close()

    upi_url = f"upi://pay?pa={upi_id}&pn=CryptoPredict&am={amount}&cu=INR&tn={txn_id}"

    return redirect("/payment-success")


# ======================
# ADMIN APPROVE PAYMENT
# ======================
@app.route("/admin/approve_payment/<int:payment_id>")
def approve_payment(payment_id):

    if not session.get("admin"):
        return redirect("/admin/login")

    conn = get_connection()
    cursor = conn.cursor()

    # Check payment exists
    cursor.execute(
        "SELECT user_id, status FROM payments WHERE id=?",
        (payment_id,)
    )
    result = cursor.fetchone()

    if not result:
        conn.close()
        flash("Payment not found.", "error")
        return redirect("/admin")

    user_id, status = result

    if status == "success":
        conn.close()
        flash("Payment already approved.", "warning")
        return redirect("/admin")

    # Set expiry for 30 days
    expiry_date = datetime.now() + timedelta(days=30)

    # Update payment
    cursor.execute(
        "UPDATE payments SET status='success' WHERE id=?",
        (payment_id,)
    )

    # Upgrade user
    cursor.execute(
        "UPDATE users SET is_premium=1, premium_expiry=? WHERE id=?",
        (expiry_date, user_id)
    )

    conn.commit()
    conn.close()

    flash("Payment approved. User upgraded to premium.", "success")
    return redirect("/admin")
# ======================
# ADMIN LOGIN
# ======================
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        if email == "admin@gmail.com" and password == "admin123":
            session.clear()
            session["admin"] = True
            return redirect("/admin")

        flash("Invalid admin credentials", "error")

    return render_template("login.html")

# ======================
# ADMIN DASHBOARD
# ======================
@app.route("/admin")
def admin_dashboard():
    if not session.get("admin"):
        return redirect("/admin/login")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM predictions")
    total_predictions = cursor.fetchone()[0]

    conn.close()

    return render_template(
        "admin_dashboard.html",
        total_users=total_users,
        total_predictions=total_predictions,
        latest_price=latest_price
    )

# ======================
# ADMIN USERS
# ======================
@app.route("/admin/users")
def admin_users():
    if not session.get("admin"):
        return redirect("/admin/login")

    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users")
    users = cursor.fetchall()
    conn.close()

    return render_template("admin_users.html", users=users)

# ======================
# ADMIN PREDICTIONS
# ======================
@app.route("/admin/predictions")
def admin_predictions():
    if not session.get("admin"):
        return redirect("/admin/login")

    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM predictions ORDER BY id DESC")
    predictions = cursor.fetchall()
    conn.close()

    return render_template("admin_predictions.html", predictions=predictions)

# ======================
# ADMIN CONTACT
# ======================
@app.route("/admin/contact")
def admin_contact():
    if not session.get("admin"):
        return redirect("/admin/login")

    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM contact_messages ORDER BY id DESC")
    messages = cursor.fetchall()
    conn.close()

    return render_template("admin_contact.html", messages=messages)

# ======================
# ADMIN PAYMENTS
# ======================
@app.route("/admin/payments")
def admin_payments():

    if not session.get("admin"):
        return redirect("/admin/login")

    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("""
        SELECT payments.*, users.name
        FROM payments
        JOIN users ON payments.user_id = users.id
        ORDER BY payments.id DESC
    """)

    payments = cursor.fetchall()
    conn.close()

    return render_template("admin_payments.html", payments=payments)

# ======================
# LOGOUT
# ======================
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ======================
# RUN
# ======================
if __name__ == "__main__":
    app.run(debug=True)