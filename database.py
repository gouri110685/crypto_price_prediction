import sqlite3

DATABASE = "database.db"


def get_connection():
    conn = sqlite3.connect(DATABASE)
    return conn


def create_tables():
    conn = get_connection()
    cursor = conn.cursor()

    # ======================
    # USERS TABLE
    # ======================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT UNIQUE,
        username TEXT,
        password TEXT,
        is_premium INTEGER DEFAULT 0,
        premium_expiry DATETIME
    )
    """)

    # ======================
    # PREDICTIONS TABLE
    # ======================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS predictions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        user_name TEXT,
        crypto TEXT,
        input_price REAL,
        predicted_price REAL,
        graph TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )
    """)

    # ======================
    # CONTACT TABLE
    # ======================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS contact_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT,
        message TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # ======================
    # PAYMENTS TABLE
    # ======================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        amount REAL,
        payment_method TEXT,
        transaction_id TEXT UNIQUE,
        status TEXT,  -- pending / success / failed
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )
    """)

    # ======================
    # PAYMENT SETTINGS TABLE
    # ======================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS payment_settings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        upi_id TEXT,
        phone_number TEXT,
        bank_account TEXT,
        amount REAL
    )
    """)

    # ======================
    # INSERT DEFAULT PAYMENT SETTINGS IF EMPTY
    # ======================
    cursor.execute("SELECT COUNT(*) FROM payment_settings")
    count = cursor.fetchone()[0]

    if count == 0:
        cursor.execute("""
        INSERT INTO payment_settings (upi_id, phone_number, bank_account, amount)
        VALUES (?, ?, ?, ?)
        """, (
            "admin@upi",          # default UPI
            "9876543210",         # default phone
            "1234567890",         # default bank account
            199.0                 # default payment amount
        ))

    conn.commit()
    conn.close()