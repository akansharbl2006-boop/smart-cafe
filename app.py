from flask import Flask, render_template, request, jsonify
import mysql.connector

app = Flask(__name__)
app.secret_key = "smart_cafe_secret"

def get_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="smart cafe"
    )

# Default Menu Items agar table khali ho
def init_menu():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM menuitems")
    if cursor.fetchone()[0] == 0:
        items = [
            ("Cheese Pizza", "Main Course", 199.00, "Available"),
            ("Classic Burger", "Snacks", 99.00, "Available"),
            ("Grilled Sandwich", "Snacks", 79.00, "Available"),
            ("Hot Cappuccino", "Beverages", 59.00, "Available"),
            ("French Fries", "Snacks", 89.00, "Available"),
            ("Oreo Milkshake", "Beverages", 119.00, "Available")
        ]
        cursor.executemany(
            "INSERT INTO menuitems (itemname, category, price, status) VALUES (%s, %s, %s, %s)",
            items
        )
        conn.commit()
    cursor.close()
    conn.close()

@app.route("/")
def home():
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM menuitems WHERE status='Available'")
    menu = cursor.fetchall()

    cursor.execute("SELECT * FROM orders ORDER BY orderid DESC")
    orders = cursor.fetchall()

    cursor.execute("SELECT COUNT(*) AS total_orders, COALESCE(SUM(totalamount), 0) AS revenue FROM orders")
    stats = cursor.fetchone()

    cursor.execute("SELECT COUNT(*) AS total_customers FROM customers")
    cust_stats = cursor.fetchone()

    cursor.close()
    conn.close()
    return render_template("index.html", menu=menu, orders=orders, stats=stats, cust_stats=cust_stats)

@app.route("/place-order", methods=["POST"])
def place_order():
    data = request.get_json()
    name = data.get("customerName")
    phone = data.get("phone")
    table_no = data.get("tableNumber", 1)
    cart = data.get("cart", [])
    total = data.get("total", 0)

    if not name or not phone or not cart:
        return jsonify({"status": "error", "message": "Please fill all details and add items!"}), 400

    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO customers (customername, phone) VALUES (%s, %s)", (name, phone))
        cursor.execute(
            "INSERT INTO orders (tablenumber, customername, totalamount, orderstatus) VALUES (%s, %s, %s, %s)",
            (table_no, name, total, "Pending")
        )
        order_id = cursor.lastrowid

        for item in cart:
            cursor.execute(
                "INSERT INTO orderitems (orderid, itemid, quantity, price) VALUES (%s, %s, %s, %s)",
                (order_id, item["id"], item["qty"], item["price"] * item["qty"])
            )
        conn.commit()
        return jsonify({"status": "success", "order_id": order_id})
    except Exception as e:
        conn.rollback()
        return jsonify({"status": "error", "message": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

@app.route("/update-status", methods=["POST"])
def update_status():
    data = request.get_json()
    order_id = data.get("order_id")
    new_status = data.get("status")

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE orders SET orderstatus = %s WHERE orderid = %s", (new_status, order_id))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"status": "success"})

if __name__ == "__main__":
    init_menu()
    app.run(debug=True)