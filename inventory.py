import os
import random
import mysql.connector
import smtplib
from email.message import EmailMessage
from datetime import date, datetime

# ----- DB CONFIG -----
DB = {
    'host': 'localhost',
    'user': 'grocery_user',
    'password': 'GroceryPass@123',
    'database': 'grocery'
}

def get_conn():
    return mysql.connector.connect(**DB)

# ---------- CATEGORY ----------
def get_or_create_category(name):
    conn = get_conn()
    cur = conn.cursor(buffered=True)
    cur.execute("SELECT id FROM categories WHERE name=%s", (name,))
    row = cur.fetchone()
    if row:
        cid = row[0]
    else:
        cur.execute("INSERT INTO categories (name) VALUES (%s)", (name,))
        conn.commit()
        cid = cur.lastrowid
    cur.close()
    conn.close()
    return cid

def list_categories():
    conn = get_conn()
    cur = conn.cursor(buffered=True)
    cur.execute("SELECT id, name FROM categories ORDER BY name")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

# ---------- PRODUCTS ----------
def add_product(category_name, name, stock=20, min_stock=5, price=None, expiry_date=None):
    """
    expiry_date: None or 'YYYY-MM-DD' or datetime.date
    """
    cat_id = get_or_create_category(category_name)
    if price is None:
        price = round(random.uniform(20, 150), 2)

    ed = None
    if expiry_date:
        if hasattr(expiry_date, 'isoformat'):
            ed = expiry_date.isoformat()
        else:
            ed = str(expiry_date)

    conn = get_conn()
    cur = conn.cursor(buffered=True)
    cur.execute("""
        INSERT INTO products (category_id, name, stock, min_stock, price, expiry_date)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (cat_id, name, int(stock), int(min_stock), float(price), ed))
    conn.commit()
    last = cur.lastrowid
    cur.close()
    conn.close()
    return last

def list_products():
    """
    Returns rows with 8 columns:
    id, name, stock, min_stock, price, category, last_updated, expiry_date
    """
    conn = get_conn()
    cur = conn.cursor(buffered=True)
    cur.execute("""
        SELECT
            p.id,
            p.name,
            IFNULL(p.stock,0) AS stock,
            IFNULL(p.min_stock,0) AS min_stock,
            IFNULL(p.price,0.00) AS price,
            COALESCE(c.name,'') AS category,
            p.last_updated,
            p.expiry_date
        FROM products p
        LEFT JOIN categories c ON p.category_id = c.id
        ORDER BY c.name, p.name
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

def list_products_by_category(category_name):
    conn = get_conn()
    cur = conn.cursor(buffered=True)
    cur.execute("SELECT id FROM categories WHERE name=%s", (category_name,))
    row = cur.fetchone()
    if not row:
        cur.close(); conn.close(); return []
    cid = row[0]
    cur.execute("""
        SELECT id, name, stock, min_stock, price, last_updated, expiry_date
        FROM products WHERE category_id=%s ORDER BY name
    """, (cid,))
    rows = cur.fetchall()
    cur.close(); conn.close()
    return rows

# ---------- NOTIFICATIONS ----------
def unresolved_notification_exists(product_id):
    conn = get_conn()
    cur = conn.cursor(buffered=True)
    cur.execute("SELECT COUNT(*) FROM notifications WHERE product_id=%s AND is_resolved=0", (int(product_id),))
    exists = cur.fetchone()[0] > 0
    cur.close(); conn.close()
    return exists

def create_notification(product_id, message):
    conn = get_conn()
    cur = conn.cursor(buffered=True)
    cur.execute("INSERT INTO notifications (product_id, message) VALUES (%s, %s)", (int(product_id), message))
    conn.commit()
    cur.close(); conn.close()

def list_unresolved_notifications():
    conn = get_conn()
    cur = conn.cursor(buffered=True)
    cur.execute("""
        SELECT n.id, p.id, p.name, n.message, n.created_at
        FROM notifications n
        JOIN products p ON n.product_id = p.id
        WHERE n.is_resolved = 0
        ORDER BY n.created_at DESC
    """)
    rows = cur.fetchall()
    cur.close(); conn.close()
    return rows

def resolve_notification(notification_id):
    conn = get_conn()
    cur = conn.cursor(buffered=True)
    cur.execute("UPDATE notifications SET is_resolved=1 WHERE id=%s", (int(notification_id),))
    conn.commit()
    cur.close(); conn.close()

# ---------- EMAIL (optional) ----------
def send_email_alert(to_email, subject, body):
    SMTP_USER = os.getenv('ALERT_EMAIL')
    SMTP_PASS = os.getenv('ALERT_EMAIL_APP_PASS')
    if not SMTP_USER or not SMTP_PASS:
        print("Email creds not set, skipping email.")
        return False
    msg = EmailMessage()
    msg['From'] = SMTP_USER
    msg['To'] = to_email
    msg['Subject'] = subject
    msg.set_content(body)
    try:
        with smtplib.SMTP('smtp.gmail.com', 587) as s:
            s.starttls()
            s.login(SMTP_USER, SMTP_PASS)
            s.send_message(msg)
        return True
    except Exception as e:
        print("Failed to send email:", e)
        return False

# ---------- STOCK UPDATE (with history) ----------
def update_stock(product_id, new_stock, notify_email=None, changed_by="unknown"):
    # enforce native types
    try:
        product_id = int(product_id)
        new_stock = int(new_stock)
    except Exception as e:
        raise ValueError(f"Invalid numeric input: {e}")

    conn = get_conn()
    cur = conn.cursor(buffered=True, dictionary=True)

    cur.execute("SELECT id, name, stock, min_stock FROM products WHERE id=%s", (product_id,))
    before = cur.fetchone()
    if not before:
        cur.close(); conn.close()
        raise ValueError("Product id not found")

    old_stock = int(before['stock']) if before['stock'] is not None else 0
    new_stock = max(0, new_stock)

    cur.execute("UPDATE products SET stock=%s WHERE id=%s", (new_stock, product_id))
    conn.commit()

    # save history (if table exists)
    try:
        cur.execute("""
            INSERT INTO stock_history (product_id, old_stock, new_stock, changed_by)
            VALUES (%s, %s, %s, %s)
        """, (product_id, old_stock, new_stock, changed_by))
        conn.commit()
    except Exception:
        conn.rollback()

    # re-check
    cur.execute("SELECT id, name, stock, min_stock FROM products WHERE id=%s", (product_id,))
    row = cur.fetchone()
    cur.close()
    conn.close()

    if row and row['stock'] < row['min_stock']:
        msg = f"Low stock: {row['name']} — only {row['stock']} left (min {row['min_stock']})"
        if not unresolved_notification_exists(product_id):
            create_notification(product_id, msg)
            if notify_email:
                send_email_alert(notify_email, "Low Stock Alert", msg)
        return True, msg
    return False, None

# ---------- STOCK HISTORY ----------
def get_stock_history(product_id, limit=200):
    conn = get_conn()
    cur = conn.cursor(buffered=True)
    cur.execute("""
        SELECT h.id, h.product_id, p.name, h.old_stock, h.new_stock, h.changed_by, h.changed_at
        FROM stock_history h
        JOIN products p ON p.id = h.product_id
        WHERE h.product_id = %s
        ORDER BY h.changed_at DESC
        LIMIT %s
    """, (int(product_id), int(limit)))
    rows = cur.fetchall()
    cur.close(); conn.close()
    return rows

def get_all_history(limit=500):
    conn = get_conn()
    cur = conn.cursor(buffered=True)
    cur.execute("""
        SELECT h.id, h.product_id, p.name, h.old_stock, h.new_stock, h.changed_by, h.changed_at
        FROM stock_history h
        JOIN products p ON p.id = h.product_id
        ORDER BY h.changed_at DESC
        LIMIT %s
    """, (int(limit),))
    rows = cur.fetchall()
    cur.close(); conn.close()
    return rows

# ---------- EXPIRY helpers ----------
def set_product_expiry(product_id, expiry_date):
    if hasattr(expiry_date, 'isoformat'):
        ed = expiry_date.isoformat()
    else:
        ed = str(expiry_date)
    conn = get_conn()
    cur = conn.cursor(buffered=True)
    cur.execute("UPDATE products SET expiry_date=%s WHERE id=%s", (ed, int(product_id)))
    conn.commit()
    cur.close(); conn.close()

def clear_product_expiry(product_id):
    conn = get_conn()
    cur = conn.cursor(buffered=True)
    cur.execute("UPDATE products SET expiry_date=NULL WHERE id=%s", (int(product_id),))
    conn.commit()
    cur.close(); conn.close()

def get_products_with_expiry_range(date_from=None, date_to=None):
    conn = get_conn()
    cur = conn.cursor(buffered=True)
    if date_from and date_to:
        df = date_from.isoformat() if hasattr(date_from,'isoformat') else str(date_from)
        dt = date_to.isoformat() if hasattr(date_to,'isoformat') else str(date_to)
        cur.execute("""
            SELECT p.id, p.name, p.stock, p.min_stock, p.price, c.name, p.last_updated, p.expiry_date
            FROM products p
            LEFT JOIN categories c ON p.category_id=c.id
            WHERE p.expiry_date BETWEEN %s AND %s
            ORDER BY p.expiry_date ASC
        """, (df, dt))
    elif date_from:
        df = date_from.isoformat() if hasattr(date_from,'isoformat') else str(date_from)
        cur.execute("""
            SELECT p.id, p.name, p.stock, p.min_stock, p.price, c.name, p.last_updated, p.expiry_date
            FROM products p
            LEFT JOIN categories c ON p.category_id=c.id
            WHERE p.expiry_date >= %s
            ORDER BY p.expiry_date ASC
        """, (df,))
    elif date_to:
        dt = date_to.isoformat() if hasattr(date_to,'isoformat') else str(date_to)
        cur.execute("""
            SELECT p.id, p.name, p.stock, p.min_stock, p.price, c.name, p.last_updated, p.expiry_date
            FROM products p
            LEFT JOIN categories c ON p.category_id=c.id
            WHERE p.expiry_date <= %s
            ORDER BY p.expiry_date ASC
        """, (dt,))
    else:
        cur.execute("""
            SELECT p.id, p.name, p.stock, p.min_stock, p.price, c.name, p.last_updated, p.expiry_date
            FROM products p
            LEFT JOIN categories c ON p.category_id=c.id
            ORDER BY p.expiry_date IS NULL, p.expiry_date ASC
        """)
    rows = cur.fetchall()
    cur.close(); conn.close()
    return rows

# ---------- EXPORT ----------
def export_products_to_csv(path):
    import csv
    rows = list_products()
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['id','name','stock','min_stock','price','category','last_updated','expiry_date'])
        for r in rows:
            w.writerow(r)
    return path

# ---------- UTILS ----------
def get_latest_update_time():
    conn = get_conn()
    cur = conn.cursor(buffered=True)
    cur.execute("SELECT MAX(last_updated) FROM products")
    t = cur.fetchone()[0]
    cur.close(); conn.close()