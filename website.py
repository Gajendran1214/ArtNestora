from flask import Flask, render_template, request, redirect, session, url_for, flash
import sqlite3

app = Flask(__name__)
app.secret_key = "gaja-painting-pro-secret"
@app.route("/robots.txt")
def robot():
    return "User-agent: *\nAllow: /\n", 200, {"Content-Type": "text/plain"}
CATEGORIES = ["Human Art","Stone Art","Blood Art","Pencil Art","Oil Painting",
"Paint Art","Modern Art","Watercolor Art","Acrylic Art","Charcoal Art",
"Digital Art","Abstract Art","Portrait Art","Landscape Art","Mural Art",
"Glass Art","Wood Art","Metal Art","Sand Art","Rangoli Art"]

IMAGES = {
"Human Art":"https://images.unsplash.com/photo-1541961017774-22349e4a1262?w=800",
"Stone Art":"https://images.unsplash.com/photo-1518709268805-4e9042af9f23?w=800",
"Blood Art":"https://images.unsplash.com/photo-1549289524-06cf8837ace5?w=800",
"Pencil Art":"https://images.unsplash.com/photo-1513364776144-60967b0f800f?w=800",
"Oil Painting":"https://images.unsplash.com/photo-1579783902614-a3fb3927b6a5?w=800",
"Paint Art":"https://images.unsplash.com/photo-1460661419201-fd4cecdf8a8b?w=800",
"Modern Art":"https://images.unsplash.com/photo-1547891654-e66ed7ebb968?w=800",
"Watercolor Art":"https://images.unsplash.com/photo-1549887534-1541e9326642?w=800",
"Acrylic Art":"https://images.unsplash.com/photo-1536924940846-227afb31e2a5?w=800",
"Charcoal Art":"https://images.unsplash.com/photo-1502691876148-a84978e59af8?w=800",
"Digital Art":"https://images.unsplash.com/photo-1561070791-2526d30994b5?w=800",
"Abstract Art":"https://images.unsplash.com/photo-1541701494587-cb58502866ab?w=800",
"Portrait Art":"https://images.unsplash.com/photo-1531746020798-e6953c6e8e04?w=800",
"Landscape Art":"https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800",
"Mural Art":"https://images.unsplash.com/photo-1499781350541-7783f6c6a0c8?w=800",
"Glass Art":"https://images.unsplash.com/photo-1513519245088-0e12902e5a38?w=800",
"Wood Art":"https://images.unsplash.com/photo-1601058268499-e52658b8bb88?w=800",
"Metal Art":"https://images.unsplash.com/photo-1533105045747-b9d71a0958f7?w=800",
"Sand Art":"https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=800",
"Rangoli Art":"https://images.unsplash.com/photo-1604608672516-f1b9b1d37076?w=800"}

def db():
    con = sqlite3.connect("painting.db"); con.row_factory = sqlite3.Row; return con

def init_db():
    con = db()
    con.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT,
      name TEXT,email TEXT UNIQUE,password TEXT,role TEXT,status TEXT);
    CREATE TABLE IF NOT EXISTS paintings(id INTEGER PRIMARY KEY AUTOINCREMENT,
      name TEXT,artist TEXT,price INTEGER,description TEXT,category TEXT,image TEXT);
    CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_email TEXT,painting_name TEXT,price INTEGER,payment TEXT,status TEXT);
    CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY AUTOINCREMENT,
      sender TEXT,message TEXT);""")
    if not con.execute("SELECT * FROM users WHERE email='admin@painting.com'").fetchone():
        con.execute("INSERT INTO users(name,email,password,role,status) VALUES(?,?,?,?,?)",
                    ("Admin","admin@painting.com","admin123","admin","approved"))
    if con.execute("SELECT COUNT(*) FROM paintings").fetchone()[0] == 0:
        artists = ["Gaja","Gopi","Romeo","Anitha","Kavin"]
        for i, cat in enumerate(CATEGORIES):
            con.execute("INSERT INTO paintings(name,artist,price,description,category,image) VALUES(?,?,?,?,?,?)",
                (cat+" Masterpiece", artists[i%len(artists)], 1500+i*250,
                 "Beautiful hand-made "+cat+" artwork for your home.", cat, IMAGES[cat]))
    con.commit(); con.close()

@app.route("/")
def home():
    con=db(); paintings=con.execute("SELECT * FROM paintings ORDER BY id DESC LIMIT 8").fetchall(); con.close()
    return render_template("home.html", paintings=paintings, categories=CATEGORIES)

@app.route("/gallery")
def gallery():
    cat=request.args.get("category",""); q=request.args.get("q","")
    con=db()
    paintings=con.execute("SELECT * FROM paintings WHERE category LIKE ? AND (name LIKE ? OR artist LIKE ?)",
        ("%"+cat+"%","%"+q+"%","%"+q+"%")).fetchall(); con.close()
    return render_template("gallery.html",paintings=paintings,categories=CATEGORIES,cat=cat,q=q)

@app.route("/register",methods=["GET","POST"])
def register():
    if request.method=="POST":
        role=request.form["role"]
        status="pending" if role=="artist" else "approved"
        con=db()
        try:
            con.execute("INSERT INTO users(name,email,password,role,status) VALUES(?,?,?,?,?)",
                (request.form["name"],request.form["email"],request.form["password"],role,status))
            con.commit()
        except sqlite3.IntegrityError:
            return "Email already registered"
        con.close()
        if role=="artist":
            return render_template("message.html",title="Verification Pending",
                text="Artist account admin verification-ku poirukku. Admin approve pannadhum dhaan login panna mudiyum.")
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/login",methods=["GET","POST"])
def login():
    if request.method=="POST":
        con=db(); user=con.execute("SELECT * FROM users WHERE email=? AND password=?",
            (request.form["email"],request.form["password"])).fetchone(); con.close()
        if not user: return "Wrong email or password"
        if user["status"]!="approved":
            return render_template("message.html",title="Waiting for Admin Approval",
                text="Ungal artist account innum admin approve pannala. Konjam wait pannunga.")
        session.update(user=user["name"],email=user["email"],role=user["role"])
        return redirect(url_for("admin") if user["role"]=="admin" else url_for("gallery"))
    return render_template("login.html")

@app.route("/logout")
def logout(): session.clear(); return redirect(url_for("home"))

@app.route("/admin")
def admin():
    if session.get("role")!="admin": return redirect(url_for("login"))
    con=db()
    pending=con.execute("SELECT * FROM users WHERE role='artist' AND status='pending'").fetchall()
    users=con.execute("SELECT * FROM users").fetchall()
    orders=con.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    paintings=con.execute("SELECT * FROM paintings").fetchall(); con.close()
    return render_template("admin.html",pending=pending,users=users,orders=orders,paintings=paintings)

@app.route("/admin/approve/<int:user_id>")
def approve(user_id):
    if session.get("role")!="admin": return redirect(url_for("login"))
    con=db(); con.execute("UPDATE users SET status='approved' WHERE id=?",(user_id,)); con.commit(); con.close()
    return redirect(url_for("admin"))

@app.route("/admin/reject/<int:user_id>")
def reject(user_id):
    if session.get("role")!="admin": return redirect(url_for("login"))
    con=db(); con.execute("UPDATE users SET status='rejected' WHERE id=?",(user_id,)); con.commit(); con.close()
    return redirect(url_for("admin"))

@app.route("/add-painting",methods=["GET","POST"])
def add_painting():
    if session.get("role") not in ("artist","admin"): return redirect(url_for("login"))
    if request.method=="POST":
        cat=request.form["category"]
        image=request.form["image"] or IMAGES.get(cat,"")
        con=db(); con.execute("INSERT INTO paintings(name,artist,price,description,category,image) VALUES(?,?,?,?,?,?)",
            (request.form["name"],session["user"],int(request.form["price"]),
             request.form["description"],cat,image)); con.commit(); con.close()
        return redirect(url_for("gallery"))
    return render_template("add_painting.html",categories=CATEGORIES)

@app.route("/cart/add/<int:painting_id>")
def cart_add(painting_id):
    cart=session.get("cart",[]); cart.append(painting_id); session["cart"]=cart
    return redirect(url_for("cart"))

@app.route("/cart")
def cart():
    ids=session.get("cart",[]); con=db(); items=[]; total=0
    for i in ids:
        p=con.execute("SELECT * FROM paintings WHERE id=?",(i,)).fetchone()
        if p: items.append(p); total+=p["price"]
    con.close(); return render_template("cart.html",items=items,total=total)

@app.route("/checkout",methods=["GET","POST"])
def checkout():
    if not session.get("user"): return redirect(url_for("login"))
    ids=session.get("cart",[]); con=db(); items=[]; total=0
    for i in ids:
        p=con.execute("SELECT * FROM paintings WHERE id=?",(i,)).fetchone()
        if p: items.append(p); total+=p["price"]
    if request.method=="POST":
        for p in items:
            con.execute("INSERT INTO orders(user_email,painting_name,price,payment,status) VALUES(?,?,?,?,?)",
                (session["email"],p["name"],p["price"],request.form["payment"],"paid"))
        con.commit(); session["cart"]=[]
        con.close(); return render_template("message.html",title="Payment Success",
            text="Order confirm aayiduchu. Thank you for buying art!")
    con.close(); return render_template("checkout.html",items=items,total=total)

@app.route("/my-orders")
def my_orders():
    if not session.get("user"): return redirect(url_for("login"))
    con=db(); orders=con.execute("SELECT * FROM orders WHERE user_email=?",(session["email"],)).fetchall(); con.close()
    return render_template("orders.html",orders=orders)

@app.route("/live")
def live(): return render_template("live.html")

@app.route("/chat",methods=["GET","POST"])
def chat():
    if not session.get("user"): return redirect(url_for("login"))
    con=db()
    if request.method=="POST":
        con.execute("INSERT INTO messages(sender,message) VALUES(?,?)",(session["user"],request.form["message"])); con.commit()
    messages=con.execute("SELECT * FROM messages ORDER BY id DESC").fetchall(); con.close()
    return render_template("chat.html",messages=messages)

if __name__=="__main__":
    init_db(); app.run(debug=True)
