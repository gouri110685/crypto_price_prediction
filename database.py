import sqlite3

DATABASE = "database.db"


def get_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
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
    otp TEXT,
    otp_expiry DATETIME,
    status TEXT DEFAULT 'active',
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
    trend TEXT,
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

    

    conn.commit()
    conn.close()