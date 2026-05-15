from flask import Flask, render_template, request, redirect, session
import sqlite3
import random

app = Flask(__name__)
app.secret_key = "secret123"

# ---------------- DATABASE ----------------
def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()

    # USERS
    conn.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        password TEXT,
        role TEXT
    )''')

    # RESTAURANTS
    conn.execute('''CREATE TABLE IF NOT EXISTS restaurant (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        location TEXT,
        rating REAL
    )''')

    # FOOD
    conn.execute('''CREATE TABLE IF NOT EXISTS food (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        price INTEGER,
        category TEXT,
        image TEXT,
        restaurant_id INTEGER
    )''')

    # ORDERS
    conn.execute('''CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        total INTEGER
    )''')

    # ---------------- RESTAURANTS ----------------
    if conn.execute("SELECT COUNT(*) FROM restaurant").fetchone()[0] == 0:
        restaurants = [
            ("Dominos", "India", 4.3),
            ("KFC", "India", 4.1),
            ("Mehfil", "India", 4.5),
            ("Bawarchi", "India", 4.4),
            ("Pizza Hut", "India", 4.2),
        ]
        conn.executemany(
            "INSERT INTO restaurant (name, location, rating) VALUES (?, ?, ?)",
            restaurants
        )

    # ---------------- FOOD WITH REAL IMAGES ----------------
    if conn.execute("SELECT COUNT(*) FROM food").fetchone()[0] == 0:

        image_map = {
            "Pizza": "https://images.unsplash.com/photo-1600891964599-f61ba0e24092",
            "Burger": "https://images.unsplash.com/photo-1550547660-d9450f859349",
            "Biryani": "https://images.unsplash.com/photo-1604908177522-0407d1d38a3b",
            "Pasta": "https://images.unsplash.com/photo-1546549032-9571cd6b27df",
            "Noodles": "https://images.unsplash.com/photo-1585032226651-759b368d7246",
            "Fried Rice": "https://images.unsplash.com/photo-1603133872878-684f208fb84b",
            "Sandwich": "https://images.unsplash.com/photo-1553909489-cd47e0ef937f",
            "Roll": "https://images.unsplash.com/photo-1606755962773-d324e2d53f7c",
            "Ice Cream": "https://images.unsplash.com/photo-1505253213348-cd54c92b37e6"
        }

        foods = []

        for i in range(120):
            food_type = random.choice(list(image_map.keys()))
            name = f"{food_type} {i}"
            price = random.randint(100, 400)
            category = random.choice(["Veg", "Non-Veg"])
            image = image_map[food_type]
            restaurant_id = random.randint(1, 5)

            foods.append((name, price, category, image, restaurant_id))

        conn.executemany(
            "INSERT INTO food (name, price, category, image, restaurant_id) VALUES (?, ?, ?, ?, ?)",
            foods
        )

    conn.commit()
    conn.close()

# ---------------- ROUTES ----------------

@app.route("/")
def home():
    return redirect("/login")

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        conn = get_db()
        conn.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            (request.form["username"], request.form["password"], "user")
        )
        conn.commit()
        return redirect("/login")
    return render_template("register.html")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (request.form["username"], request.form["password"])
        ).fetchone()

        if user:
            session["user_id"] = user["id"]
            return redirect("/dashboard")

        return "Invalid credentials"

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")

    conn = get_db()
    restaurants = conn.execute("SELECT * FROM restaurant").fetchall()

    return render_template("dashboard.html", restaurants=restaurants)

@app.route("/restaurant/<int:id>")
def restaurant_page(id):
    if "user_id" not in session:
        return redirect("/login")

    conn = get_db()

    restaurant = conn.execute(
        "SELECT * FROM restaurant WHERE id=?", (id,)
    ).fetchone()

    food = conn.execute(
        "SELECT * FROM food WHERE restaurant_id=?", (id,)
    ).fetchall()

    return render_template("restaurant.html", restaurant=restaurant, food=food)

@app.route("/add_to_cart/<int:id>")
def add_to_cart(id):
    conn = get_db()
    item = conn.execute("SELECT * FROM food WHERE id=?", (id,)).fetchone()

    if "cart" not in session:
        session["cart"] = {}

    cart = session["cart"]
    id = str(id)

    if id in cart:
        cart[id]["qty"] += 1
    else:
        cart[id] = {
            "name": item["name"],
            "price": item["price"],
            "qty": 1
        }

    session["cart"] = cart
    return redirect("/restaurant/" + str(item["restaurant_id"]))

@app.route("/cart")
def cart():
    cart = session.get("cart", {})
    total = sum(i["price"] * i["qty"] for i in cart.values())
    return render_template("cart.html", cart=cart, total=total)

@app.route("/remove/<id>")
def remove(id):
    cart = session.get("cart", {})
    if id in cart:
        del cart[id]
    session["cart"] = cart
    return redirect("/cart")

@app.route("/payment")
def payment():
    total = sum(i["price"] * i["qty"] for i in session.get("cart", {}).values())
    return render_template("payment.html", total=total)

@app.route("/order")
def order():
    total = sum(i["price"] * i["qty"] for i in session.get("cart", {}).values())

    conn = get_db()
    conn.execute(
        "INSERT INTO orders (user_id, total) VALUES (?, ?)",
        (session["user_id"], total)
    )
    conn.commit()

    session["cart"] = {}

    return render_template("success.html", total=total)

@app.route("/orders")
def orders():
    conn = get_db()
    data = conn.execute(
        "SELECT * FROM orders WHERE user_id=?",
        (session["user_id"],)
    ).fetchall()

    return render_template("orders.html", orders=data)

# ---------------- RUN ----------------
if __name__ == "__main__":
    init_db()
    app.run(debug=True)