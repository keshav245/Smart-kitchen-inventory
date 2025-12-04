import mysql.connector
from mysql.connector import errorcode

DB = {
    'host': 'localhost',
    'user': 'grocery_user',
    'password': 'GroceryPass@123',
    'database': 'grocery'
}

def connect():
    return mysql.connector.connect(**DB)

def run():
    conn = None
    try:
        conn = connect()
        cur = conn.cursor()
        print("Connected to DB:", DB['database'])

        cur.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(150) UNIQUE
        ) ENGINE=InnoDB
        """)
        print("Ensured table: categories")

        cur.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INT AUTO_INCREMENT PRIMARY KEY,
            category_id INT,
            name VARCHAR(255),
            stock INT DEFAULT 0,
            min_stock INT DEFAULT 0,
            price DECIMAL(10,2) DEFAULT 0.00,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            expiry_date DATE DEFAULT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL,
            UNIQUE(category_id, name)
        ) ENGINE=InnoDB
        """)
        print("Ensured table: products")

        cur.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id INT AUTO_INCREMENT PRIMARY KEY,
            product_id INT,
            message VARCHAR(255),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_resolved TINYINT(1) DEFAULT 0,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
        ) ENGINE=InnoDB
        """)
        print("Ensured table: notifications")

        cur.execute("""
        CREATE TABLE IF NOT EXISTS stock_history (
            id INT AUTO_INCREMENT PRIMARY KEY,
            product_id INT NOT NULL,
            old_stock INT NOT NULL,
            new_stock INT NOT NULL,
            changed_by VARCHAR(100) DEFAULT 'unknown',
            changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
        ) ENGINE=InnoDB
        """)
        print("Ensured table: stock_history")

        conn.commit()
        print("DB fix completed.")
        
    except mysql.connector.Error as e:
        print(f"MySQL Error: {e.errno} - {e.msg}")
    except Exception as e:
        print("Error:", e)
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    run()
