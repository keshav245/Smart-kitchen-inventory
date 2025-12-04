import mysql.connector
from inventory import DB

def main():
    conn = None
    try:
        conn = mysql.connector.connect(**DB)
        cur = conn.cursor()
        cur.execute("""
            SELECT COUNT(*) FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA=%s AND TABLE_NAME='products' AND COLUMN_NAME='expiry_date'
        """, (DB['database'],))
        exists = cur.fetchone()[0]
        if exists:
            print("expiry_date column already exists.")
        else:
            cur.execute("ALTER TABLE products ADD COLUMN expiry_date DATE DEFAULT NULL")
            conn.commit()
            print("✅ expiry_date column added.")
    except Exception as e:
        print("ERROR:", e)
    finally:
        if conn:
            conn.close()

if __name__ == '_main_':
    main()