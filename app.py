from flask_mail import Mail, Message
from graph_utils import generate_price_graph
from flask import Flask, render_template, request, session, redirect, flash, url_for
import time
from database import get_connection, create_tables
import numpy as np
import sqlite3
import pandas as pd
import os
import pickle 
import requests
from datetime import datetime, timedelta
import random
import re
from werkzeug.security import generate_password_hash, check_password_hash

# ======================
# GET LIVE CRYPTO PRICE
# ======================

def get_live_crypto_price(crypto):

    try:

        if crypto == "BTC":
            coin = "bitcoin"

        elif crypto == "ETH":
            coin = "ethereum"

        else:
            return None

        url = f"https://api.coingecko.com/api/v3/simple/price?ids={coin}&vs_currencies=inr"

        headers = {
            "User-Agent": "Mozilla/5.0"
        }

        response = requests.get(url, headers=headers, timeout=10)

        print("STATUS:", response.status_code)
        print("DATA:", response.text)

        if response.status_code != 200:
            return None

        data = response.json()

        return data[coin]["inr"]

    except Exception as e:
        print("Crypto API Error:", e)
        return None
        
app = Flask(__name__)
app.secret_key = "admin_secret_key"

# ==============================
# EMAIL OTP CONFIGURATION
# ==============================
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USE_SSL'] = False
app.config['MAIL_USERNAME'] = 'gouriboga0103@gmail.com'
app.config['MAIL_PASSWORD'] = 'mdysaxlfkfkhfjgu'
mail = Mail(app)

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
        password = request.form.get("password")
        import re
        if not email or not password:
           flash("All fields are required", "error")
           return redirect("/login")

        if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            flash("Invalid email format", "error")
            return redirect("/login")

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        user = cursor.fetchone()
        conn.close()

        if not user:
            flash("Email not registered!", "error")
            return redirect("/login")

        stored_password = user[4]  # password column index

       

        if not stored_password or not check_password_hash(stored_password, password):
            flash("Incorrect password!", "error")
            return redirect("/login")

        session["user_id"] = user[0]
        session["user_name"] = user[1]
        session["logged_in"] = True
        
        flash("Login successful!", "success")
        return redirect("/predict")

    return render_template("login.html")

def send_email_otp(to_email, otp):
    try:
        msg = Message(
            subject="CryptoPredict - Password Reset OTP",
            sender=app.config['MAIL_USERNAME'],
            recipients=[to_email]
        )
        msg.body = f"""
Hello,

Your OTP is: {otp}

Valid for 5 minutes.

If you did not request this, ignore this email.
"""
        mail.send(msg)
        print("OTP email sent successfully to:", to_email)
        return True
    except Exception as e:
        print("Email Error:", e)
        return False
# ===============================
# FORGOT PASSWORD ROUTE
# ===============================

@app.route("/forgot_password", methods=["GET", "POST"])
def forgot_password():

    if request.method == "POST":

        action = request.form.get("action")

        conn = get_connection()
        cursor = conn.cursor()

        # =====================================
        # STEP 1 : SEND OTP
        # =====================================
        if action == "send_otp":

            email = request.form.get("identifier").strip()
            print("Entered email:", email)

            if not email:
                flash("Please enter your email.", "error")
                conn.close()
                return redirect("/forgot_password")

            cursor.execute("SELECT * FROM users WHERE email=?", (email,))
            user = cursor.fetchone()

            if not user:
                conn.close()
                flash("Email not registered!", "error")
                return redirect("/forgot_password")

            # Generate OTP
            otp = str(random.randint(100000, 999999))
            expiry_time = datetime.now() + timedelta(minutes=5)
            

            cursor.execute("""
                UPDATE users
                SET otp=?, otp_expiry=?
                WHERE email=?
            """, (
                otp,
                expiry_time.strftime("%Y-%m-%d %H:%M:%S"),
                email
            ))
            print("Generated OTP:", otp)
            print("Rows updated:", cursor.rowcount)

            conn.commit()
            conn.close()

            # Send email
            if not send_email_otp(email, otp):
                flash("Failed to send OTP email.", "error")
                return redirect("/forgot_password")

            flash("OTP sent successfully! Check your email.", "success")
            return redirect("/forgot_password")

        # =====================================
        # STEP 2 : VERIFY OTP & RESET PASSWORD
        # =====================================
        elif action == "reset_password":

            email = request.form.get("identifier")
            entered_otp = request.form.get("otp")
            new_password = request.form.get("new_password")
            confirm_password = request.form.get("confirm_password")

            if not email:
                flash("Email is required.", "error")
                conn.close()
                return redirect("/forgot_password")

            if not entered_otp:
                flash("Please enter OTP.", "error")
                conn.close()
                return redirect("/forgot_password")

            if not new_password or not confirm_password:
                flash("Please enter new password.", "error")
                conn.close()
                return redirect("/forgot_password")

            if new_password != confirm_password:
                flash("Passwords do not match!", "error")
                conn.close()
                return redirect("/forgot_password")

            # Get stored OTP
            cursor.execute("""
                SELECT otp, otp_expiry
                FROM users
                WHERE email=?
            """, (email,))

            record = cursor.fetchone()

            if not record:
                conn.close()
                flash("Invalid request.", "error")
                return redirect("/forgot_password")

            stored_otp, expiry_str = record

            if not stored_otp or not expiry_str:
                conn.close()
                flash("Please request OTP first.", "error")
                return redirect("/forgot_password")

            expiry_time = datetime.strptime(expiry_str, "%Y-%m-%d %H:%M:%S")

            # Check expiry
            if datetime.now() > expiry_time:
                conn.close()
                flash("OTP expired. Please request a new one.", "error")
                return redirect("/forgot_password")

            # Check OTP
            if entered_otp != stored_otp:
                conn.close()
                flash("Invalid OTP!", "error")
                return redirect("/forgot_password")

            # Hash new password
            hashed_password = generate_password_hash(new_password)

            cursor.execute("""
                UPDATE users
                SET password=?, otp=NULL, otp_expiry=NULL
                WHERE email=?
            """, (hashed_password, email))

            conn.commit()
            conn.close()

            flash("Password reset successful! Please login.", "success")
            return redirect("/login")

        conn.close()

    return render_template("forgot_password.html")
# ======================
# REGISTER
# ======================


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":

        name = request.form.get("name")
        email = request.form.get("email")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")

       

        # Name validation
        if not re.match(r"^[A-Za-z ]+$", name):
            flash("Name must contain only letters!", "error")
            return redirect("/register")

# Email validation
        if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            flash("Invalid email format!", "error")
            return redirect("/register")

# Password length validation
        if len(password) < 6:
           flash("Password must be at least 6 characters!", "error")
           return redirect("/register")

        # 🔒 Check password match
        if password != confirm_password:
            flash("Passwords do not match!", "error")
            return redirect("/register")

        # 🔐 Hash password
        hashed_password = generate_password_hash(password)

        conn = get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                INSERT INTO users (name, email, password)
                VALUES (?, ?, ?)
                
            """, (name, email, hashed_password))

            conn.commit()

        except sqlite3.IntegrityError:
            flash("Email or phone already registered!", "error")
            conn.close()
            return redirect("/register")

        conn.close()

        flash("Registration successful! Please login.", "success")
        return redirect("/login")

    return render_template("register.html")

# ======================
# PREDICT PAGE
# ======================
@app.route("/predict", methods=["GET", "POST"])
def predict():

    if not session.get("user_id"):
        flash("Please login first", "warning")
        return redirect("/login")

    # ======================
    # GET LIVE PRICES
    # ======================
    try:
        live_btc = get_live_crypto_price("BTC")
        live_eth = get_live_crypto_price("ETH")

        print("BTC PRICE:", live_btc)
        print("ETH PRICE:", live_eth)

    except Exception as e:
        print("Crypto API error:", e)
        live_btc = None
        live_eth = None

    prediction = None
    trend = None
    alert_type = None
    input_price = None
    crypto_selected = None
    graph = None
    future_prices = []
    selected_model = "linear"
    history = []

    # ======================
    # LOAD USER HISTORY
    # ======================
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT crypto, predicted_price, trend, graph, created_at
        FROM predictions
        WHERE user_id = ?
        ORDER BY created_at DESC
    """, (session.get("user_id"),))

    history = cursor.fetchall()
    conn.close()

    # ======================
    # RUN PREDICTION
    # ======================
    if request.method == "POST":

        crypto_selected = request.form["crypto"]
        selected_model = request.form.get("model", "linear")

        # ======================
        # LOAD MODELS
        # ======================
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

        # ======================
        # GET LIVE INPUT PRICE
        # ======================
        try:

            if crypto_selected == "BTC":
                input_price = live_btc
            elif crypto_selected == "ETH":
                input_price = live_eth

            if input_price is None:
                flash("Failed to fetch live crypto price.", "error")
                return redirect("/predict")

            input_price = float(input_price)

        except Exception:
           flash("Failed to fetch live price.", "error")
           return redirect("/predict")

        current_price = input_price

        # ======================
        # FUTURE PRICE FORECAST
        # ======================
        for day in range(forecast_days):

            if selected_model == "linear":

                change_percent = linear_model.predict(
                    np.array([[current_price]])
                )[0]

            elif selected_model == "random_forest":

                random_input = current_price + np.random.uniform(-3000, 3000)

                change_percent = random_forest_model.predict(
                    np.array([[random_input]])
                )[0]

                change_percent = change_percent + np.random.uniform(-2, 2)

            else:
                flash("Invalid model selected.", "error")
                return redirect("/predict")

            change_percent = max(min(change_percent, 6), -6)

            next_price = current_price * (1 + change_percent / 100)

            next_price = round(next_price, 2)

            future_prices.append(next_price)

            current_price = next_price

        # ======================
        # FINAL PREDICTION
        # ======================
        prediction = future_prices[-1]

        # ======================
        # DETERMINE TREND
        # ======================
        if prediction > input_price:

            trend = "Increase 📈"
            alert_type = "success"

        elif prediction < input_price:

            trend = "Decrease 📉"
            alert_type = "error"

        else:

            trend = "Stable ⚖"
            alert_type = "warning"

        # ======================
        # GENERATE GRAPH
        # ======================
        graph = generate_price_graph(
            future_prices,
            prediction,
            crypto_selected
        )

        # ======================
        # SAVE PREDICTION
        # ======================
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO predictions
            (user_id, user_name, crypto, input_price, predicted_price, trend, graph, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            session.get("user_id"),
            session.get("user_name"),
            crypto_selected,
            input_price,
            prediction,
            trend,
            graph,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))

        conn.commit()
        conn.close()

        # ======================
        # RELOAD HISTORY
        # ======================
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT crypto, predicted_price, trend, graph, created_at
            FROM predictions
            WHERE user_id = ?
            ORDER BY created_at DESC
        """, (session.get("user_id"),))

        history = cursor.fetchall()
        conn.close()

    # ======================
    # RETURN PAGE
    # ======================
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
        history=history,
        live_btc=live_btc,
        live_eth=live_eth
    )

# ======================
# ADMIN LOGIN
# ======================
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        email = request.form.get("email")
        password = request.form.get("password")

        # simple admin credentials
        if email == "admin@gmail.com" and password == "admin123":

            session.clear()
            session["admin"] = True

            flash("Admin login successful", "success")
            return redirect("/admin")

        flash("Invalid admin credentials", "error")

    return render_template("admin_login.html")
# ======================
# ADMIN DASHBOARD
# ======================
@app.route("/admin")
def admin_dashboard():

    if not session.get("admin"):
        return redirect("/admin/login")

    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM predictions")
    total_predictions = cursor.fetchone()[0]

    conn.close()

    return render_template(
        "admin_dashboard.html",
        total_users=total_users,
        total_predictions=total_predictions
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

    cursor.execute("SELECT id, name, email, status FROM users")
    users = cursor.fetchall()

    conn.close()

    return render_template("admin_users.html", users=users)

@app.route('/admin/delete_user/<int:user_id>')
def delete_user(user_id):

    if not session.get("admin"):
        return redirect("/admin/login")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()

    return redirect("/admin/users")
# ======================
# ADMIN PREDICTIONS
# ======================
from datetime import datetime, timedelta

@app.route("/admin/predictions")
def admin_predictions():

    if not session.get("admin"):
        return redirect("/admin/login")

    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM predictions ORDER BY id DESC")
    predictions = cursor.fetchall()

    # ✅ ADD THE TIME CONVERSION HERE
    predictions = [dict(p) for p in predictions]   # convert sqlite row to dict

    for p in predictions:
        utc = datetime.strptime(p["created_at"], "%Y-%m-%d %H:%M:%S")
        ist = utc + timedelta(hours=5, minutes=30)
        p["ist_time"] = ist.strftime("%Y-%m-%d %H:%M")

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

    cursor.execute("""
SELECT id, name, email, message,
datetime(created_at, '+5 hours', '+30 minutes') AS created_at
FROM contact_messages
ORDER BY id DESC
""")
    messages = cursor.fetchall()
    conn.close()

    return render_template("admin_contact.html", messages=messages)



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