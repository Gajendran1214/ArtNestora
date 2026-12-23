from flask import Flask, render_template, request, redirect, session, url_for, jsonify
import sqlite3, os, hmac, hashlib, base64, json, urllib.request, urllib.error
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "gaja-artnestora-secret")

CATEGORIES = [
"Pencil Art","Pen & Ink Art","Charcoal Art","Watercolor Art","Oil Painting","Acrylic Art",
"Gouache Art","Pastel Art","Portrait Art","Custom Portrait","Landscape Art","Abstract Art",
"Modern Art","Contemporary Art","Digital Art","Pixel Art","3D Art","Human / Figure Art",
"Stone Art","Wood Art","Metal Art","Glass Art","Sand Art","Shadow Art","Blood Art","Rangoli Art",
"Mural / Wall Art","Graffiti / Street Art","Tattoo Design","Mehendi Art","Calligraphy Art",
"Caricature Art","Cartoon / Anime Art","Miniature Art","Resin Art","Clay / Pottery Art",
"Paper Quilling Art","Origami Art","Fabric / Textile Art","Embroidery Art","Warli Art",
"Madhubani Art","Tanjore Painting","Kalamkari Art","Phad Painting","Gond Art",
"Pattachitra Art","Indian Miniature Painting","Tribal Art","Folk Art",
"Religious / Spiritual Art","Nature Art","Animal Art","Architecture Art","Still Life Art",
"Fantasy Art","Surreal Art","Pop Art","Traditional Art","Paint Art"]

# Short plain-English meaning of every art type, shown to customers.
CATEGORY_DESCRIPTIONS = {
"Pencil Art": "Drawings made with a pencil, in light and dark shades.",
"Pen & Ink Art": "Drawings made with pen and ink, using fine lines and dots.",
"Charcoal Art": "Drawings made with charcoal, soft black with deep shadows.",
"Watercolor Art": "Paintings made with water-based colours that look light and transparent.",
"Oil Painting": "Paintings made with oil colours, rich and long-lasting.",
"Acrylic Art": "Paintings made with fast-drying acrylic colours, bright and bold.",
"Gouache Art": "Paintings made with thick water colours that cover fully, like poster colour.",
"Pastel Art": "Soft, powdery colour sticks used to draw smooth, gentle pictures.",
"Portrait Art": "Artwork of a person's face and expression.",
"Custom Portrait": "A portrait made specially for you from your own photo.",
"Landscape Art": "Pictures of nature and places, like hills, rivers and villages.",
"Abstract Art": "Art with shapes and colours that does not copy real things.",
"Modern Art": "New-style art that breaks old rules and tries fresh ideas.",
"Contemporary Art": "Art made in today's style by living artists.",
"Digital Art": "Art created on a computer, tablet or phone.",
"Pixel Art": "Pictures made from many small square dots, like old video games.",
"3D Art": "Art that looks like it has depth and comes out of the picture.",
"Human / Figure Art": "Artwork of the human body, pose and movement.",
"Stone Art": "Art made with stone, carved or painted on stone.",
"Wood Art": "Art made with wood, carved or painted on wood.",
"Metal Art": "Art made with metal, shaped, carved or welded.",
"Glass Art": "Art made with glass, painted, cut or shaped.",
"Sand Art": "Art made with sand, using coloured sand to form pictures.",
"Shadow Art": "Sunlight focused through a lens to burn and draw pictures on wood.",
"Blood Art": "Art made using blood as the colour, a rare and bold style.",
"Rangoli Art": "Colourful floor designs made with coloured powder, a festive Indian art.",
"Mural / Wall Art": "Big paintings made directly on a wall.",
"Graffiti / Street Art": "Bold spray-paint art made on walls and streets.",
"Tattoo Design": "Designs created to be tattooed on the skin.",
"Mehendi Art": "Henna designs drawn on hands and feet for weddings and festivals.",
"Calligraphy Art": "Beautiful, artistic handwriting and lettering.",
"Caricature Art": "Funny drawings that make a person's features look bigger for humour.",
"Cartoon / Anime Art": "Cartoon and Japanese anime style characters and scenes.",
"Miniature Art": "Very small, detailed paintings made with fine brush work.",
"Resin Art": "Glossy art made by pouring liquid resin that hardens like glass.",
"Clay / Pottery Art": "Art made with clay, shaped by hand and baked hard.",
"Paper Quilling Art": "Art made by rolling and shaping thin strips of paper.",
"Origami Art": "Art made by folding paper into shapes, without cutting or glue.",
"Fabric / Textile Art": "Art made on cloth, painted, printed or stitched.",
"Embroidery Art": "Pictures and designs stitched on cloth with needle and thread.",
"Warli Art": "Tribal art from Maharashtra with simple white figures on mud walls.",
"Madhubani Art": "Colourful folk painting from Bihar with fine lines and nature themes.",
"Tanjore Painting": "Rich South Indian painting with gold foil and bright colours, often of gods.",
"Kalamkari Art": "Hand-painted or block-printed cloth art from Andhra Pradesh.",
"Phad Painting": "Long scroll paintings from Rajasthan that tell folk stories.",
"Gond Art": "Tribal art from central India with dots, trees and animals.",
"Pattachitra Art": "Detailed cloth painting from Odisha and West Bengal with mythological stories.",
"Indian Miniature Painting": "Small, detailed traditional Indian paintings of kings, courts and stories.",
"Tribal Art": "Art of tribal communities, showing their life, nature and beliefs.",
"Folk Art": "Traditional art of village people, simple and full of local culture.",
"Religious / Spiritual Art": "Art of gods, temples and spiritual themes.",
"Nature Art": "Pictures of trees, flowers, mountains and the natural world.",
"Animal Art": "Pictures of animals, birds and pets.",
"Architecture Art": "Pictures of buildings, temples, houses and city views.",
"Still Life Art": "Pictures of objects like fruits, flowers and vessels kept in one place.",
"Fantasy Art": "Imaginary worlds with magic, dragons and dream-like scenes.",
"Surreal Art": "Dream-like art where strange things appear in impossible ways.",
"Pop Art": "Bright, bold art inspired by ads, comics and famous faces.",
"Traditional Art": "Art made in old, classic styles passed down for generations.",
"Paint Art": "General paintings made with paint in any style.",
}

DEFAULT_IMAGE = "https://images.unsplash.com/photo-1541961017774-22349e4a1262?w=800"
ORDER_FLOW = ["Placed","Confirmed","Packed","Shipped","Delivered"]
RETURN_WINDOW_DAYS = 7
COMMISSION_PERCENT = 20  # ArtNestora commission: 20% of the painting price, 80% to the artist

def db():
    con = sqlite3.connect(os.path.join(os.path.dirname(os.path.abspath(__file__)), "painting.db"))
    con.row_factory = sqlite3.Row
    return con

def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# Every table/column the current code queries. init_db() creates missing
# tables and adds missing columns, so an old ArtKart-era painting.db
# (older schema) is upgraded in place instead of crashing newer routes.
SCHEMA = {
  "users": [("name","TEXT"),("email","TEXT UNIQUE"),("password","TEXT"),("role","TEXT"),
    ("status","TEXT"),("phone","TEXT"),("city_state","TEXT"),("portfolio_url","TEXT"),
    ("sample1","TEXT"),("sample2","TEXT"),("sample3","TEXT"),("progress_photo","TEXT"),
    ("experience","TEXT"),("art_categories","TEXT"),("admin_note","TEXT"),
    ("verification_submitted","TEXT"),("verified_at","TEXT")],
  "paintings": [("name","TEXT"),("artist","TEXT"),("artist_email","TEXT"),("price","INTEGER"),
    ("mrp","INTEGER"),("description","TEXT"),("category","TEXT"),("image","TEXT"),
    ("size","TEXT"),("medium","TEXT"),("art_type","TEXT DEFAULT 'ready'"),
    ("rating","REAL DEFAULT 0"),("delivery_days","INTEGER DEFAULT 5"),("created","TEXT")],
  "orders": [("order_code","TEXT"),("user_email","TEXT"),("name","TEXT"),("phone","TEXT"),
    ("email","TEXT"),("address","TEXT"),("city","TEXT"),("state","TEXT"),("pincode","TEXT"),
    ("landmark","TEXT"),("instructions","TEXT"),("subtotal","INTEGER"),
    ("delivery_charge","INTEGER"),("total","INTEGER"),("payment_method","TEXT"),
    ("payment_status","TEXT"),("status","TEXT"),("razorpay_order_id","TEXT"),
    ("created","TEXT"),("delivered_at","TEXT")],
  "order_items": [("order_id","INTEGER"),("painting_id","INTEGER"),("painting_name","TEXT"),
    ("artist","TEXT"),("price","INTEGER"),("qty","INTEGER"),("art_type","TEXT"),
    ("artist_email","TEXT"),("commission_percent","INTEGER DEFAULT 20"),
    ("commission_amount","INTEGER DEFAULT 0"),("artist_amount","INTEGER DEFAULT 0"),
    ("payout_status","TEXT DEFAULT 'Pending'")],
  "returns": [("order_id","INTEGER"),("user_email","TEXT"),("reason","TEXT"),
    ("details","TEXT"),("photo_url","TEXT"),("status","TEXT DEFAULT 'Requested'"),
    ("created","TEXT")],
  "live_sessions": [("artist","TEXT"),("artist_email","TEXT"),("title","TEXT"),
    ("description","TEXT"),("session_time","TEXT"),("stream_link","TEXT"),("created","TEXT")],
  "messages": [("sender","TEXT"),("message","TEXT"),("session_id","INTEGER"),("created","TEXT")],
  "custom_requests": [("user_email","TEXT"),("painting_id","INTEGER"),("artist","TEXT"),
    ("details","TEXT"),("size","TEXT"),("budget","INTEGER"),
    ("status","TEXT DEFAULT 'Requested'"),("created","TEXT")],
}

def init_db():
    con = db()
    for table, columns in SCHEMA.items():
        cols_sql = ",".join(f"{col} {typ}" for col, typ in columns)
        con.execute(f"CREATE TABLE IF NOT EXISTS {table}"
                    f"(id INTEGER PRIMARY KEY AUTOINCREMENT,{cols_sql})")
        existing = [r[1] for r in con.execute(f"PRAGMA table_info({table})")]
        for col, typ in columns:
            if col not in existing:
                # SQLite cannot add a UNIQUE column with ALTER TABLE.
                con.execute(f"ALTER TABLE {table} ADD COLUMN {col} {typ.replace(' UNIQUE','')}")
    # Backfill legacy rows so NULLs from an old schema never break pages.
    con.execute("UPDATE users SET status='approved' WHERE status IS NULL OR status=''")
    con.execute("UPDATE users SET role='customer' WHERE role IS NULL OR role=''")
    con.execute("UPDATE paintings SET price=COALESCE(price,0), mrp=COALESCE(mrp,price,0),"
                " art_type=COALESCE(NULLIF(art_type,''),'ready'), rating=COALESCE(rating,0),"
                " delivery_days=COALESCE(delivery_days,5)")
    order_cols = [r[1] for r in con.execute("PRAGMA table_info(orders)")]
    if "price" in order_cols:  # legacy ArtKart orders had a single price column
        con.execute("UPDATE orders SET total=COALESCE(total,price,0),"
                    " subtotal=COALESCE(subtotal,price,0)")
    if "payment" in order_cols:
        con.execute("UPDATE orders SET payment_method=COALESCE(NULLIF(payment_method,''),payment)")
    con.execute("UPDATE orders SET status=COALESCE(NULLIF(status,''),'Placed'),"
                " subtotal=COALESCE(subtotal,0), delivery_charge=COALESCE(delivery_charge,0),"
                " total=COALESCE(total,0),"
                " order_code=COALESCE(NULLIF(order_code,''),'AN-OLD-' || id)")
    con.execute("UPDATE order_items SET price=COALESCE(price,0), qty=COALESCE(qty,1),"
                " commission_percent=COALESCE(commission_percent,20),"
                " commission_amount=COALESCE(commission_amount,0),"
                " artist_amount=COALESCE(artist_amount,0),"
                " payout_status=COALESCE(NULLIF(payout_status,''),'Pending')")
    con.execute("UPDATE returns SET status=COALESCE(NULLIF(status,''),'Requested')")
    con.execute("UPDATE custom_requests SET status=COALESCE(NULLIF(status,''),'Requested'),"
                " budget=COALESCE(budget,0)")
    for idx, table, col in [("idx_users_email","users","email"),
                            ("idx_orders_code","orders","order_code")]:
        try:
            con.execute(f"CREATE UNIQUE INDEX IF NOT EXISTS {idx} ON {table}({col})")
        except sqlite3.IntegrityError:
            pass  # legacy duplicates: keep the app running rather than crash on boot
    if not con.execute("SELECT * FROM users WHERE email='admin@painting.com'").fetchone():
        con.execute("INSERT INTO users(name,email,password,role,status) VALUES(?,?,?,?,?)",
                    ("Admin","admin@painting.com","admin123","admin","approved"))
    con.commit(); con.close()

@app.context_processor
def inject():
    cart = session.get("cart", {})
    return {"categories": CATEGORIES, "category_descriptions": CATEGORY_DESCRIPTIONS,
            "cart_count": sum(cart.values())}

def cart_items():
    con = db(); items = []; subtotal = 0
    for pid, qty in session.get("cart", {}).items():
        p = con.execute("SELECT * FROM paintings WHERE id=?", (pid,)).fetchone()
        if p:
            items.append({"p": p, "qty": qty, "line": p["price"] * qty})
            subtotal += p["price"] * qty
    con.close()
    delivery = 0 if subtotal == 0 or subtotal >= 999 else 79
    return items, subtotal, delivery, subtotal + delivery

@app.before_request
def require_account_first():
    # The account screen must appear first when the app opens.
    public = {"login","register","artist_verification","return_policy","robots","sitemap","static","payment_verify"}
    if request.endpoint in public or session.get("user"):
        return None
    return redirect(url_for("login", next=request.path))

@app.route("/")
def home():
    con = db()
    paintings = con.execute("SELECT * FROM paintings ORDER BY id DESC LIMIT 12").fetchall()
    sessions = con.execute("SELECT * FROM live_sessions ORDER BY session_time LIMIT 4").fetchall()
    con.close()
    return render_template("home.html", paintings=paintings, sessions=sessions)

@app.route("/gallery")
def gallery():
    cat = request.args.get("category",""); q = request.args.get("q","")
    sort = request.args.get("sort","new"); max_price = request.args.get("max_price","")
    sql = "SELECT * FROM paintings WHERE category LIKE ? AND (name LIKE ? OR artist LIKE ? OR category LIKE ?)"
    args = ["%"+cat+"%","%"+q+"%","%"+q+"%","%"+q+"%"]
    if max_price.isdigit():
        sql += " AND price<=?"; args.append(int(max_price))
    sql += {"price_low":" ORDER BY price ASC","price_high":" ORDER BY price DESC",
            "rating":" ORDER BY rating DESC"}.get(sort, " ORDER BY id DESC")
    con = db(); paintings = con.execute(sql, args).fetchall(); con.close()
    return render_template("gallery.html", paintings=paintings, cat=cat, q=q, sort=sort, max_price=max_price)

@app.route("/product/<int:painting_id>")
def product(painting_id):
    con = db()
    p = con.execute("SELECT * FROM paintings WHERE id=?", (painting_id,)).fetchone()
    related = []
    if p:
        related = con.execute("SELECT * FROM paintings WHERE category=? AND id!=? LIMIT 4",
                              (p["category"], painting_id)).fetchall()
    artist_user = None; delivered_orders = 0
    if p:
        artist_user = con.execute("SELECT * FROM users WHERE email=?", (p["artist_email"],)).fetchone()
        delivered_orders = con.execute("""SELECT COUNT(DISTINCT o.id) c FROM orders o
            JOIN order_items oi ON oi.order_id=o.id JOIN paintings pp ON pp.id=oi.painting_id
            WHERE pp.artist_email=? AND o.status='Delivered'""", (p["artist_email"],)).fetchone()["c"]
    con.close()
    if not p: return "Painting not found", 404
    delivery_date = (datetime.now() + timedelta(days=p["delivery_days"] or 5)).strftime("%d %b %Y")
    return render_template("product.html", p=p, related=related, delivery_date=delivery_date, artist_user=artist_user, delivered_orders=delivered_orders)

@app.route("/pincode-check")
def pincode_check():
    pin = request.args.get("pincode","")
    if len(pin) == 6 and pin.isdigit():
        return jsonify(ok=True, message=f"Delivery available to {pin}. Estimated 3-7 days.")
    return jsonify(ok=False, message="Enter a correct 6-digit pincode.")

# ---------- Auth ----------
@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        role = request.form["role"]
        status = "pending" if role == "artist" else "approved"
        f = request.form
        if role == "artist":
            required = ["phone","city_state","sample1","sample2","sample3","progress_photo","experience","art_categories"]
            if any(not f.get(x,"").strip() for x in required) or not f.get("original_declaration") or not f.get("commission_agreement"):
                return render_template("message.html", title="Artist Verification Details Missing",
                    text="An artist account requires a phone number, city/state, 3 sample painting photo links, a progress photo, experience, art categories, the original work declaration, and agreement to the 20% ArtNestora commission.")
            urls = [f.get(x,"").strip() for x in ["sample1","sample2","sample3","progress_photo"]]
            if any(not (u.startswith("https://") or u.startswith("http://")) for u in urls):
                return render_template("message.html", title="Photo Link Wrong",
                    text="Please provide valid http/https image links for the sample and progress photos.")
        con = db()
        try:
            con.execute("""INSERT INTO users(name,email,password,role,status,phone,city_state,
                portfolio_url,sample1,sample2,sample3,progress_photo,experience,art_categories,
                verification_submitted) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (f["name"], f["email"].strip().lower(), f["password"], role, status,
                 f.get("phone",""), f.get("city_state",""), f.get("portfolio_url",""),
                 f.get("sample1",""), f.get("sample2",""), f.get("sample3",""),
                 f.get("progress_photo",""), f.get("experience",""), f.get("art_categories",""),
                 now() if role=="artist" else "")); con.commit()
        except sqlite3.IntegrityError:
            con.close(); return render_template("message.html", title="Already Registered",
                text="This email is already registered. Please log in, or use the artist verification update page.")
        con.close()
        if role == "artist":
            return render_template("message.html", title="Verification Pending",
                text="Your artist verification has been sent to the admin. You can log in only after the admin checks your sample paintings, progress photo, and portfolio, and approves your account.")
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/artist-verification", methods=["GET","POST"])
def artist_verification():
    if request.method == "POST":
        f = request.form
        con = db()
        user = con.execute("SELECT * FROM users WHERE email=? AND password=? AND role='artist'",
            (f["email"].strip().lower(), f["password"])).fetchone()
        if not user:
            con.close(); return render_template("message.html", title="Wrong Details",
                text="Please enter the correct artist email and password.")
        if user["status"] == "approved":
            con.close(); return render_template("message.html", title="Already Approved",
                text="Your artist account is already approved. Please log in.")
        required = ["phone","city_state","sample1","sample2","sample3","progress_photo","experience","art_categories"]
        if any(not f.get(x,"").strip() for x in required) or not f.get("original_declaration"):
            con.close(); return render_template("message.html", title="Details Missing",
                text="All verification details and the original work declaration are required.")
        con.execute("""UPDATE users SET status='pending',phone=?,city_state=?,portfolio_url=?,
            sample1=?,sample2=?,sample3=?,progress_photo=?,experience=?,art_categories=?,
            verification_submitted=? WHERE id=?""",
            (f["phone"],f["city_state"],f.get("portfolio_url",""),f["sample1"],f["sample2"],
             f["sample3"],f["progress_photo"],f["experience"],f["art_categories"],now(),user["id"]))
        con.commit(); con.close()
        return render_template("message.html", title="Verification Resubmitted",
            text="Your new proof has been sent to the admin. You will know the decision after it is checked.")
    return render_template("artist_verification.html")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        con = db(); user = con.execute("SELECT * FROM users WHERE email=? AND password=?",
            (request.form["email"].strip().lower(), request.form["password"])).fetchone(); con.close()
        if not user:
            return render_template("message.html", title="Wrong Details", text="Wrong email or password.")
        if user["status"] != "approved":
            msgs = {
              "pending": ("Waiting for Admin Approval", "Your artist verification has not been checked by the admin yet. Please wait a little while."),
              "more_proof": ("More Proof Needed", "The admin needs more proof. Please submit new sample and progress photos on the Artist Verification page."),
              "rejected": ("Artist Account Rejected", "Your artist account was not approved. You can submit again on the verification page with correct original proof.")}
            title, text = msgs.get(user["status"], msgs["pending"])
            if user["admin_note"]: text += " Admin note: " + user["admin_note"]
            return render_template("message.html", title=title, text=text)
        session.update(user=user["name"], email=user["email"], role=user["role"])
        nxt = request.args.get("next","")
        if nxt.startswith("/") and not nxt.startswith("//"):
            return redirect(nxt)
        return redirect(url_for("admin") if user["role"]=="admin" else url_for("home"))
    return render_template("login.html")

@app.route("/logout")
def logout(): session.clear(); return redirect(url_for("home"))

# ---------- Admin ----------
@app.route("/admin")
def admin():
    if session.get("role") != "admin": return redirect(url_for("login"))
    con = db()
    data = {
      "pending": con.execute("SELECT * FROM users WHERE role='artist' AND status IN ('pending','more_proof') ORDER BY id DESC").fetchall(),
      "users": con.execute("SELECT * FROM users").fetchall(),
      "orders": con.execute("SELECT * FROM orders ORDER BY id DESC").fetchall(),
      "paintings": con.execute("SELECT * FROM paintings ORDER BY id DESC").fetchall(),
      "returns": con.execute("SELECT r.*,o.order_code FROM returns r JOIN orders o ON o.id=r.order_id ORDER BY r.id DESC").fetchall(),
      "custom": con.execute("SELECT * FROM custom_requests ORDER BY id DESC").fetchall(),
      "commission_total": con.execute("""SELECT COALESCE(SUM(oi.commission_amount),0) t FROM order_items oi
          JOIN orders o ON o.id=oi.order_id WHERE o.status!='Cancelled'""").fetchone()["t"],
      "payout_pending": con.execute("""SELECT COALESCE(SUM(oi.artist_amount),0) t FROM order_items oi
          JOIN orders o ON o.id=oi.order_id WHERE o.status='Delivered' AND oi.payout_status='Pending'""").fetchone()["t"],
      "payouts": con.execute("""SELECT oi.*,o.order_code,o.status order_status FROM order_items oi
          JOIN orders o ON o.id=oi.order_id WHERE o.status!='Cancelled' ORDER BY oi.id DESC""").fetchall()}
    con.close()
    return render_template("admin.html", flow=ORDER_FLOW, commission_percent=COMMISSION_PERCENT, **data)

@app.route("/admin/create-admin", methods=["POST"])
def admin_create_admin():
    # There is no admin option in public registration. Only an existing admin can create a new admin.
    if session.get("role") != "admin": return redirect(url_for("login"))
    con = db()
    try:
        con.execute("INSERT INTO users(name,email,password,role,status,verified_at) VALUES(?,?,?,?,?,?)",
            (request.form["name"], request.form["email"].strip().lower(), request.form["password"],
             "admin", "approved", now())); con.commit()
        msg = "The new admin account has been created."
    except sqlite3.IntegrityError:
        msg = "This email is already registered."
    con.close()
    return render_template("message.html", title="Admin Account", text=msg)

@app.route("/admin/change-password", methods=["POST"])
def admin_change_password():
    if session.get("role") != "admin": return redirect(url_for("login"))
    con = db()
    user = con.execute("SELECT * FROM users WHERE email=? AND password=?",
        (session["email"], request.form["current_password"])).fetchone()
    if not user:
        con.close(); return render_template("message.html", title="Wrong Password", text="Please enter your current password correctly.")
    if len(request.form["new_password"]) < 8:
        con.close(); return render_template("message.html", title="Password Short", text="The new password must be at least 8 characters long.")
    con.execute("UPDATE users SET password=? WHERE id=?", (request.form["new_password"], user["id"]))
    con.commit(); con.close()
    return render_template("message.html", title="Password Changed", text="Your admin password has been changed. Please keep your new password safe.")

@app.route("/admin/artist/<int:user_id>/<decision>", methods=["POST"])
def admin_artist_decision(user_id, decision):
    if session.get("role") != "admin": return redirect(url_for("login"))
    status = {"approve":"approved","reject":"rejected","more-proof":"more_proof"}.get(decision)
    if not status: return redirect(url_for("admin"))
    con = db()
    con.execute("UPDATE users SET status=?,admin_note=?,verified_at=? WHERE id=? AND role='artist'",
        (status, request.form.get("admin_note",""), now() if status=="approved" else "", user_id))
    con.commit(); con.close()
    return redirect(url_for("admin"))

@app.route("/admin/approve/<int:user_id>")
def approve(user_id):
    if session.get("role") != "admin": return redirect(url_for("login"))
    con = db(); con.execute("UPDATE users SET status='approved',verified_at=? WHERE id=?", (now(), user_id)); con.commit(); con.close()
    return redirect(url_for("admin"))

@app.route("/admin/reject/<int:user_id>")
def reject(user_id):
    if session.get("role") != "admin": return redirect(url_for("login"))
    con = db(); con.execute("UPDATE users SET status='rejected' WHERE id=?", (user_id,)); con.commit(); con.close()
    return redirect(url_for("admin"))

@app.route("/admin/order-status/<int:order_id>", methods=["POST"])
def admin_order_status(order_id):
    if session.get("role") != "admin": return redirect(url_for("login"))
    status = request.form["status"]
    con = db()
    if status == "Delivered":
        con.execute("UPDATE orders SET status=?,delivered_at=? WHERE id=?", (status, now(), order_id))
    else:
        con.execute("UPDATE orders SET status=? WHERE id=?", (status, order_id))
    con.commit(); con.close()
    return redirect(url_for("admin"))

@app.route("/admin/return/<int:return_id>/<decision>")
def admin_return(return_id, decision):
    if session.get("role") != "admin": return redirect(url_for("login"))
    status = "Approved" if decision == "approve" else "Rejected"
    con = db(); con.execute("UPDATE returns SET status=? WHERE id=?", (status, return_id)); con.commit(); con.close()
    return redirect(url_for("admin"))

@app.route("/admin/payout/<int:item_id>/paid", methods=["POST"])
def admin_payout_paid(item_id):
    if session.get("role") != "admin": return redirect(url_for("login"))
    con = db()
    con.execute("""UPDATE order_items SET payout_status='Paid' WHERE id=? AND order_id IN
        (SELECT id FROM orders WHERE status='Delivered')""", (item_id,))
    con.commit(); con.close()
    return redirect(url_for("admin"))

# ---------- Artist ----------
@app.route("/add-painting", methods=["GET","POST"])
def add_painting():
    if session.get("role") not in ("artist","admin"): return redirect(url_for("login"))
    if request.method == "POST":
        price = int(request.form["price"]); mrp = int(request.form.get("mrp") or price)
        con = db()
        cur = con.execute("""INSERT INTO paintings(name,artist,artist_email,price,mrp,description,
            category,image,size,medium,art_type,delivery_days,created) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (request.form["name"], session["user"], session["email"], price, max(mrp,price),
             request.form["description"], request.form["category"],
             request.form["image"] or DEFAULT_IMAGE, request.form.get("size",""),
             request.form.get("medium",""), request.form.get("art_type","ready"),
             int(request.form.get("delivery_days") or 5), now()))
        con.commit(); pid = cur.lastrowid; con.close()
        return redirect(url_for("product", painting_id=pid))
    return render_template("add_painting.html", commission_percent=COMMISSION_PERCENT)

@app.route("/artist-earnings")
def artist_earnings():
    if session.get("role") not in ("artist","admin"): return redirect(url_for("login"))
    con = db()
    rows = con.execute("""SELECT oi.*,o.order_code,o.status order_status,o.created FROM order_items oi
        JOIN orders o ON o.id=oi.order_id WHERE oi.artist_email=? AND o.status!='Cancelled'
        ORDER BY oi.id DESC""", (session["email"],)).fetchall()
    totals = {
      "sales": sum(r["price"]*r["qty"] for r in rows),
      "commission": sum(r["commission_amount"] or 0 for r in rows),
      "artist": sum(r["artist_amount"] or 0 for r in rows),
      "pending": sum(r["artist_amount"] or 0 for r in rows if r["order_status"]=="Delivered" and r["payout_status"]=="Pending"),
      "paid": sum(r["artist_amount"] or 0 for r in rows if r["payout_status"]=="Paid")}
    con.close()
    return render_template("artist_earnings.html", rows=rows, totals=totals,
                           commission_percent=COMMISSION_PERCENT)

# ---------- Cart / Checkout ----------
@app.route("/cart/add/<int:painting_id>", methods=["GET","POST"])
def cart_add(painting_id):
    qty = int(request.form.get("qty",1)) if request.method=="POST" else 1
    cart = session.get("cart", {}); cart[str(painting_id)] = cart.get(str(painting_id),0) + max(qty,1)
    session["cart"] = cart
    if request.form.get("buy_now"): return redirect(url_for("checkout"))
    return redirect(url_for("cart"))

@app.route("/cart/remove/<int:painting_id>")
def cart_remove(painting_id):
    cart = session.get("cart", {}); cart.pop(str(painting_id), None); session["cart"] = cart
    return redirect(url_for("cart"))

@app.route("/cart")
def cart():
    items, subtotal, delivery, total = cart_items()
    return render_template("cart.html", items=items, subtotal=subtotal, delivery=delivery, total=total)

def razorpay_create_order(amount_rupees, receipt):
    key = os.environ.get("RAZORPAY_KEY_ID"); secret = os.environ.get("RAZORPAY_KEY_SECRET")
    if not key or not secret: return None
    body = json.dumps({"amount": amount_rupees*100, "currency":"INR", "receipt": receipt}).encode()
    req = urllib.request.Request("https://api.razorpay.com/v1/orders", data=body,
        headers={"Content-Type":"application/json",
                 "Authorization":"Basic " + base64.b64encode(f"{key}:{secret}".encode()).decode()})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())

@app.route("/checkout", methods=["GET","POST"])
def checkout():
    if not session.get("user"): return redirect(url_for("login"))
    items, subtotal, delivery, total = cart_items()
    if request.method == "POST":
        if not items: return redirect(url_for("cart"))
        f = request.form
        if len(f.get("pincode","")) != 6 or not f["pincode"].isdigit():
            return render_template("message.html", title="Pincode Wrong", text="Please enter a correct 6-digit pincode.")
        method = f.get("payment","cod")
        code = "AN" + datetime.now().strftime("%y%m%d%H%M%S")
        con = db()
        cur = con.execute("""INSERT INTO orders(order_code,user_email,name,phone,email,address,city,
            state,pincode,landmark,instructions,subtotal,delivery_charge,total,payment_method,
            payment_status,status,created) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (code, session["email"], f["name"], f["phone"], f["email"], f["address"], f["city"],
             f["state"], f["pincode"], f.get("landmark",""), f.get("instructions",""),
             subtotal, delivery, total, method,
             "Pending" if method=="online" else "COD - pay on delivery", "Placed", now()))
        oid = cur.lastrowid
        for it in items:
            p = it["p"]
            line_total = p["price"] * it["qty"]
            commission = round(line_total * COMMISSION_PERCENT / 100)
            artist_amount = line_total - commission
            con.execute("""INSERT INTO order_items(order_id,painting_id,painting_name,artist,price,qty,art_type,
                artist_email,commission_percent,commission_amount,artist_amount,payout_status)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (oid, p["id"], p["name"], p["artist"], p["price"], it["qty"], p["art_type"],
                         p["artist_email"], COMMISSION_PERCENT, commission, artist_amount, "Pending"))
        con.commit(); con.close(); session["cart"] = {}
        if method == "online":
            try:
                rzp = razorpay_create_order(total, code)
            except Exception:
                rzp = None
            if rzp:
                con = db(); con.execute("UPDATE orders SET razorpay_order_id=? WHERE id=?", (rzp["id"], oid))
                con.commit(); con.close()
                return render_template("pay.html", order_code=code, total=total,
                    key_id=os.environ["RAZORPAY_KEY_ID"], razorpay_order_id=rzp["id"],
                    name=f["name"], email=f["email"], phone=f["phone"])
            # No keys -> clearly labelled demo, never collect card details ourselves
            con = db(); con.execute("UPDATE orders SET payment_status='Demo payment (no Razorpay keys)',status='Confirmed' WHERE id=?", (oid,))
            con.commit(); con.close()
            return render_template("order_success.html", code=code, total=total, demo=True)
        return render_template("order_success.html", code=code, total=total, demo=False)
    return render_template("checkout.html", items=items, subtotal=subtotal, delivery=delivery, total=total,
                           razorpay_ready=bool(os.environ.get("RAZORPAY_KEY_ID") and os.environ.get("RAZORPAY_KEY_SECRET")))

@app.route("/payment/verify", methods=["POST"])
def payment_verify():
    secret = os.environ.get("RAZORPAY_KEY_SECRET","")
    oid = request.form.get("razorpay_order_id",""); pid = request.form.get("razorpay_payment_id","")
    sig = request.form.get("razorpay_signature","")
    expected = hmac.new(secret.encode(), f"{oid}|{pid}".encode(), hashlib.sha256).hexdigest()
    con = db()
    order = con.execute("SELECT * FROM orders WHERE razorpay_order_id=?", (oid,)).fetchone()
    if order and hmac.compare_digest(expected, sig):
        con.execute("UPDATE orders SET payment_status='Paid via Razorpay',status='Confirmed' WHERE id=?", (order["id"],))
        con.commit(); con.close()
        return render_template("order_success.html", code=order["order_code"], total=order["total"], demo=False)
    con.close()
    return render_template("message.html", title="Payment Verification Failed",
        text="Payment could not be verified. If money was charged, please contact support with your order ID and we will process a refund.")

@app.route("/my-orders")
def my_orders():
    if not session.get("user"): return redirect(url_for("login"))
    con = db()
    orders = con.execute("SELECT * FROM orders WHERE user_email=? ORDER BY id DESC", (session["email"],)).fetchall()
    result = []
    for o in orders:
        items = con.execute("SELECT * FROM order_items WHERE order_id=?", (o["id"],)).fetchall()
        ret = con.execute("SELECT * FROM returns WHERE order_id=? ORDER BY id DESC", (o["id"],)).fetchone()
        result.append({"o": o, "items": items, "return": ret,
                       "step": ORDER_FLOW.index(o["status"]) if o["status"] in ORDER_FLOW else -1})
    con.close()
    return render_template("orders.html", orders=result, flow=ORDER_FLOW)

@app.route("/order/cancel/<int:order_id>", methods=["POST"])
def cancel_order(order_id):
    if not session.get("user"): return redirect(url_for("login"))
    con = db()
    o = con.execute("SELECT * FROM orders WHERE id=? AND user_email=?", (order_id, session["email"])).fetchone()
    if o and o["status"] in ("Placed","Confirmed","Packed"):
        con.execute("UPDATE orders SET status='Cancelled' WHERE id=?", (order_id,)); con.commit()
    con.close(); return redirect(url_for("my_orders"))

# ---------- Returns ----------
@app.route("/return-policy")
def return_policy(): return render_template("return_policy.html")

@app.route("/return/<int:order_id>", methods=["GET","POST"])
def return_request(order_id):
    if not session.get("user"): return redirect(url_for("login"))
    con = db()
    o = con.execute("SELECT * FROM orders WHERE id=? AND user_email=?", (order_id, session["email"])).fetchone()
    if not o: con.close(); return "Order not found", 404
    items = con.execute("SELECT * FROM order_items WHERE order_id=?", (order_id,)).fetchall()
    has_custom = any(i["art_type"]=="custom" for i in items)
    within = False
    if o["delivered_at"]:
        try: within = datetime.now() - datetime.strptime(o["delivered_at"], "%Y-%m-%d %H:%M:%S") <= timedelta(days=RETURN_WINDOW_DAYS)
        except ValueError: pass
    eligible = o["status"]=="Delivered" and within
    if request.method == "POST":
        reason = request.form["reason"]
        if not eligible:
            con.close(); return render_template("message.html", title="Return Not Eligible",
                text=f"Returns and claims can be made only within {RETURN_WINDOW_DAYS} days of delivery.")
        if has_custom and reason not in ("damaged","wrong_item","not_as_described"):
            con.close(); return render_template("message.html", title="Custom Art Return Policy",
                text="Custom/personalised art cannot be returned for a change of mind. Claims are allowed only for damaged, wrong, or not-as-described items.")
        con.execute("INSERT INTO returns(order_id,user_email,reason,details,photo_url,created) VALUES(?,?,?,?,?,?)",
            (order_id, session["email"], reason, request.form.get("details",""),
             request.form.get("photo_url",""), now()))
        con.commit(); con.close()
        return render_template("message.html", title="Return Request Sent",
            text="Your request has been sent to the admin and will be approved or rejected after checking. You can see the status in My Orders.")
    con.close()
    return render_template("return_form.html", o=o, items=items, has_custom=has_custom, eligible=eligible)

# ---------- Custom order ----------
@app.route("/custom-order/<int:painting_id>", methods=["GET","POST"])
def custom_order(painting_id):
    if not session.get("user"): return redirect(url_for("login"))
    con = db(); p = con.execute("SELECT * FROM paintings WHERE id=?", (painting_id,)).fetchone()
    if not p: con.close(); return "Painting not found", 404
    if request.method == "POST":
        con.execute("INSERT INTO custom_requests(user_email,painting_id,artist,details,size,budget,created) VALUES(?,?,?,?,?,?,?)",
            (session["email"], painting_id, p["artist"], request.form["details"],
             request.form.get("size",""), int(request.form.get("budget") or 0), now()))
        con.commit(); con.close()
        return render_template("message.html", title="Custom Request Sent",
            text=f"Your custom request has been sent to {p['artist']}. The order starts only after the artist confirms the price. Please see the return policy for custom art.")
    con.close(); return render_template("custom_order.html", p=p)

# ---------- Live sessions + chat ----------
@app.route("/live")
def live():
    con = db(); sessions = con.execute("SELECT * FROM live_sessions ORDER BY session_time").fetchall(); con.close()
    return render_template("live.html", sessions=sessions, now_str=datetime.now().strftime("%Y-%m-%dT%H:%M"))

@app.route("/live/create", methods=["GET","POST"])
def live_create():
    if session.get("role") not in ("artist","admin"): return redirect(url_for("login"))
    if request.method == "POST":
        con = db()
        cur = con.execute("INSERT INTO live_sessions(artist,artist_email,title,description,session_time,stream_link,created) VALUES(?,?,?,?,?,?,?)",
            (session["user"], session["email"], request.form["title"], request.form.get("description",""),
             request.form["session_time"], request.form.get("stream_link",""), now()))
        con.commit(); sid = cur.lastrowid; con.close()
        return redirect(url_for("live_join", session_id=sid))
    return render_template("live_create.html")

@app.route("/live/<int:session_id>", methods=["GET","POST"])
def live_join(session_id):
    con = db(); s = con.execute("SELECT * FROM live_sessions WHERE id=?", (session_id,)).fetchone()
    if not s: con.close(); return "Session not found", 404
    if request.method == "POST":
        if not session.get("user"): con.close(); return redirect(url_for("login"))
        con.execute("INSERT INTO messages(sender,message,session_id,created) VALUES(?,?,?,?)",
                    (session["user"], request.form["message"], session_id, now())); con.commit()
        con.close(); return redirect(url_for("live_join", session_id=session_id))
    messages = con.execute("SELECT * FROM messages WHERE session_id=? ORDER BY id", (session_id,)).fetchall()
    con.close()
    return render_template("live_join.html", s=s, messages=messages)

@app.route("/chat", methods=["GET","POST"])
def chat():
    if not session.get("user"): return redirect(url_for("login"))
    con = db()
    if request.method == "POST":
        con.execute("INSERT INTO messages(sender,message,session_id,created) VALUES(?,?,NULL,?)",
                    (session["user"], request.form["message"], now())); con.commit()
        con.close(); return redirect(url_for("chat"))
    messages = con.execute("SELECT * FROM messages WHERE session_id IS NULL ORDER BY id DESC LIMIT 100").fetchall()
    con.close(); return render_template("chat.html", messages=messages)

# ---------- SEO ----------
@app.route("/robots.txt")
def robots():
    return "User-agent: *\nAllow: /\n", 200, {"Content-Type":"text/plain"}

@app.route("/sitemap.xml")
def sitemap():
    con = db(); paintings = con.execute("SELECT id FROM paintings").fetchall(); con.close()
    pages = ["/","/gallery","/live","/return-policy","/login","/register"] + \
            [f"/product/{p['id']}" for p in paintings]
    xml = '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
    for p in pages: xml += f"<url><loc>{request.url_root.rstrip('/')}{p}</loc></url>"
    return xml + "</urlset>", 200, {"Content-Type":"application/xml"}

init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",5000)))
