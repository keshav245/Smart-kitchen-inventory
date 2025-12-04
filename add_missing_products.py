from inventory import get_or_create_category, DB
import mysql.connector

products_data = {
    "Fruits": [
        "Banana", "Apple", "Orange", "Grapes", "Mango",
        "Papaya", "Pineapple", "Watermelon", "Pomegranate", "Guava"
    ],
    "Vegetables": [
        "Potato", "Onion", "Tomato", "Carrot", "Cauliflower",
        "Cabbage", "Green Peas", "Lady Finger", "Capsicum", "Spinach"
    ],
    "Dairy": [
        "Milk 1L", "Curd 500g", "Paneer 200g", "Butter 100g", "Cheese Slices",
        "Ghee 500ml", "Lassi", "Buttermilk", "Flavored Milk", "Cream"
    ],
    "Bakery": [
        "White Bread", "Brown Bread", "Pav", "Soft Buns", "Garlic Bread",
        "Muffins", "Cupcakes", "Croissant", "Tea Rusk", "Cakes"
    ],
    "Snacks": [
        "Lays Chips", "Kurkure", "Nachos", "Popcorn", "Bingo",
        "Salted Peanuts", "Bhujia", "Namkeen Mix", "Choco Rolls", "Protein Bar"
    ],
    "Beverages": [
        "Coke 1.25L", "Pepsi", "Sprite", "Frooti", "Real Juice",
        "Red Bull", "Glucon-D", "Cold Coffee", "Iced Tea", "Lemon Juice"
    ],
    "Frozen Foods": [
        "Frozen Paratha", "Frozen Momos", "Frozen Peas", "French Fries", "Chicken Nuggets",
        "Chicken Popcorn", "Ice Cream Cup", "Ice Cream Tub", "Frozen Corn", "Frozen Garlic Bread"
    ],
    "Personal Care": [
        "Shampoo", "Conditioner", "Face Wash", "Body Wash", "Toothpaste",
        "Toothbrush", "Shaving Cream", "Razor", "Perfume", "Talc Powder"
    ],
    "Household Supplies": [
        "Detergent", "Dishwash Liquid", "Room Freshener", "Garbage Bags", "Aluminium Foil",
        "Tissue Paper", "Mop", "Broom", "Scrubber", "Handwash"
    ],
    "Spices & Masala": [
        "Turmeric", "Red Chilli", "Coriander Powder", "Garam Masala", "Cumin Seeds",
        "Black Pepper", "Kasuri Methi", "Chole Masala", "Sambhar Masala", "Kitchen King"
    ],
    "Canned Foods": [
        "Baked Beans", "Sweet Corn", "Mushrooms", "Tomato Puree", "Canned Pineapple",
        "Canned Cherries", "Canned Peas", "Canned Tuna", "Canned Chicken", "Canned Soup"
    ],
    "Baby Care": [
        "Baby Powder", "Baby Lotion", "Diapers", "Baby Shampoo", "Baby Soap",
        "Baby Wipes", "Baby Food", "Baby Oil", "Teether", "Pacifier"
    ],
    "Pet Food": [
        "Pedigree Adult", "Pedigree Puppy", "Whiskas", "Me-O Cat Food", "Dog Treats",
        "Cat Treat Sticks", "Fish Food", "Bird Seeds", "Calcium Bones", "Pet Shampoo"
    ],
    "Cleaning Essentials": [
        "Phenyl", "Harpic", "Dettol", "Glass Cleaner", "Floor Cleaner",
        "Bleach", "Toilet Cleaner", "Washing Powder", "Surface Disinfectant", "Scrub Pads"
    ],
    "Breakfast & Cereals": [
        "Corn Flakes", "Oats", "Chocos", "Muesli", "Poha",
        "Upma Mix", "Idli Batter", "Bread Omelette Mix", "Peanut Butter", "Honey"
    ]
}

def product_exists(conn, category_id, product_name):
    cur = conn.cursor(buffered=True)
    cur.execute("SELECT COUNT(*) FROM products WHERE category_id=%s AND name=%s", (category_id, product_name))
    exists = cur.fetchone()[0] > 0
    cur.close()
    return exists

conn = mysql.connector.connect(**DB)
try:
    for category, plist in products_data.items():
        print(f"\nCategory: {category}")
        # ensure category exists and get id
        cat_id = get_or_create_category(category)

        for pname in plist:
            if product_exists(conn, cat_id, pname):
                print(f"  - SKIP (exists): {pname}")
                continue
            cur = conn.cursor(buffered=True)
            try:
                cur.execute("INSERT INTO products (category_id, name, stock, min_stock) VALUES (%s,%s,%s,%s)",
                            (cat_id, pname, 20, 5))
                conn.commit()
                print(f"  - ADDED: {pname}")
            except Exception as e:
                conn.rollback()
                print(f"  - ERROR adding {pname}: {e}")
            finally:
                cur.close()
finally:
    conn.close()