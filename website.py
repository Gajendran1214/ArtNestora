from flask import Flask, render_template, request, redirect, session, url_for, jsonify
import sqlite3, os, hmac, hashlib, base64, json, urllib.request, urllib.error, io
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "gaja-artnestora-secret")
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024  # several photos in one form

CATEGORIES = [
"3D Art","Abstract Art","Acrylic Art","Animal Art",
"Architecture Art","Blood Art","Calligraphy Art","Caricature Art",
"Cartoon / Anime Art","Charcoal Art","Clay / Pottery Art","Contemporary Art",
"Custom Portrait","Digital Art","Embroidery Art","Fabric / Textile Art",
"Fantasy Art","Folk Art","Glass Art","Gond Art",
"Gouache Art","Graffiti / Street Art","Human / Figure Art","Indian Miniature Painting",
"Kalamkari Art","Landscape Art","Madhubani Art","Mehendi Art",
"Metal Art","Miniature Art","Modern Art","Mural / Wall Art",
"Nature Art","Oil Painting","Origami Art","Paint Art",
"Paper Quilling Art","Pastel Art","Pattachitra Art","Pen & Ink Art",
"Pencil Art","Phad Painting","Pixel Art","Pop Art",
"Portrait Art","Rangoli Art","Religious / Spiritual Art","Resin Art",
"Sand Art","Shadow Art","Still Life Art","Stone Art",
"Surreal Art","Tanjore Painting","Tattoo Design","Traditional Art",
"Tribal Art","Warli Art","Watercolor Art","Wood Art",]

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

# One sample image per art type for the home-page category tiles.
# Seeded picsum URLs are stable per category; the tile label/gradient
# still shows if an image cannot load.
def _category_slug(name):
    slug = "".join(ch.lower() if ch.isalnum() else "-" for ch in name)
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug.strip("-")

CATEGORY_IMAGES = {
    c: "https://picsum.photos/seed/artnestora-%s/400/300" % _category_slug(c)
    for c in CATEGORIES
}

DEFAULT_IMAGE = "https://images.unsplash.com/photo-1541961017774-22349e4a1262?w=800"
ORDER_FLOW = ["Placed","Confirmed","Packed","Shipped","Delivered"]
RETURN_WINDOW_DAYS = 7
COMMISSION_PERCENT = 20  # ArtNestora commission: 20% of the painting price, 80% to the artist
FREE_DELIVERY_THRESHOLD = 5999  # Free delivery on the first order of Rs.5,999 and above
DELIVERY_CHARGE = 79

class _Row(tuple):
    # Tuple row that also supports r["column"] like sqlite3.Row.
    def __new__(cls, columns, values):
        row = super().__new__(cls, values)
        row._columns = columns
        return row
    def __getitem__(self, key):
        if isinstance(key, str):
            return super().__getitem__(self._columns.index(key))
        return super().__getitem__(key)
    def keys(self):
        return list(self._columns)

class _Cursor:
    def __init__(self, cur):
        self._cur = cur
        self.lastrowid = getattr(cur, "lastrowid", None)
        desc = getattr(cur, "description", None) or []
        self._columns = [d[0] for d in desc]
    def fetchone(self):
        row = self._cur.fetchone()
        return _Row(self._columns, row) if row is not None else None
    def fetchall(self):
        return [_Row(self._columns, row) for row in self._cur.fetchall()]
    def __iter__(self):
        return iter(self.fetchall())

class _Connection:
    def __init__(self, con):
        self._con = con
    def execute(self, sql, params=()):
        return _Cursor(self._con.execute(sql, params))
    def commit(self):
        self._con.commit()
    def close(self):
        self._con.close()

class _HttpCursor:
    def __init__(self, columns, rows, lastrowid=None):
        self._columns=columns; self._rows=rows; self.lastrowid=lastrowid
    def fetchone(self):
        return _Row(self._columns, self._rows[0]) if self._rows else None
    def fetchall(self):
        return [_Row(self._columns, r) for r in self._rows]
    def __iter__(self):
        return iter(self.fetchall())

def _arg(v):
    if v is None: return {"type":"null"}
    if isinstance(v,bool): return {"type":"integer","value":str(int(v))}
    if isinstance(v,int): return {"type":"integer","value":str(v)}
    if isinstance(v,float): return {"type":"float","value":v}
    if isinstance(v,bytes): return {"type":"blob","base64":base64.b64encode(v).decode()}
    return {"type":"text","value":str(v)}

def _val(v):
    t=v.get("type")
    if t=="null": return None
    if t=="integer": return int(v["value"])
    if t=="float": return float(v["value"])
    if t=="blob": return base64.b64decode(v["base64"])
    return v.get("value")

class _HttpConnection:
    # Turso over HTTPS (no native libsql module, which crashed the
    # free Render worker). Each execute is one pipeline request.
    def __init__(self, url, token):
        self._url=url.replace("libsql://","https://",1).rstrip("/")+"/v2/pipeline"
        self._token=token
    def execute(self, sql, params=()):
        body=json.dumps({"requests":[
            {"type":"execute","stmt":{"sql":sql,"args":[_arg(v) for v in params]}},
            {"type":"close"}]}).encode()
        req=urllib.request.Request(self._url, data=body, headers={
            "Authorization":"Bearer "+self._token,
            "Content-Type":"application/json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            data=json.load(r)
        first=data["results"][0]
        if first.get("type")=="error":
            raise sqlite3.OperationalError(first["error"].get("message","Turso error"))
        result=first["response"]["result"]
        cols=[c["name"] for c in result.get("cols",[])]
        rows=[tuple(_val(v) for v in row) for row in result.get("rows",[])]
        last=result.get("last_insert_rowid")
        return _HttpCursor(cols, rows, int(last) if last is not None else None)
    def commit(self):
        pass
    def close(self):
        pass

def db():
    # Permanent hosted database (Turso/libSQL) when configured in Render
    # Environment; otherwise the local SQLite file for development.
    url = os.environ.get("TURSO_DATABASE_URL", "").strip()
    token = os.environ.get("TURSO_AUTH_TOKEN", "").strip()
    if url and token:
        return _HttpConnection(url, token)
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
    ("sample1_date","TEXT"),("sample2_date","TEXT"),("sample3_date","TEXT"),
    ("profile_photo","TEXT"),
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
    ("coupon_code","TEXT"),("discount","INTEGER DEFAULT 0"),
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
  "wishlist": [("user_email","TEXT"),("painting_id","INTEGER"),("created","TEXT")],
  "notifications": [("user_email","TEXT"),("title","TEXT"),("body","TEXT"),
    ("link","TEXT"),("is_read","INTEGER DEFAULT 0"),("created","TEXT")],
  "addresses": [("user_email","TEXT"),("name","TEXT"),("phone","TEXT"),
    ("address","TEXT"),("city","TEXT"),("state","TEXT"),("pincode","TEXT"),
    ("landmark","TEXT"),("created","TEXT")],
  "reviews": [("user_email","TEXT"),("painting_id","INTEGER"),("order_id","INTEGER"),
    ("rating","INTEGER"),("review","TEXT"),("created","TEXT")],
  "coupons": [("code","TEXT UNIQUE"),("percent","INTEGER"),("min_order","INTEGER DEFAULT 0"),
    ("active","INTEGER DEFAULT 1"),("created","TEXT")],
  "recently_viewed": [("user_email","TEXT"),("painting_id","INTEGER"),("viewed_at","TEXT")],
}

def _ensure_admin(con):
    admin_email = os.environ.get("ADMIN_EMAIL", "admin@painting.com").strip().lower()
    admin_password = os.environ.get("ADMIN_PASSWORD", "")
    if admin_password:
        row = con.execute("SELECT id FROM users WHERE email=?", (admin_email,)).fetchone()
        if row:
            con.execute("UPDATE users SET password=?, role='admin', status='approved' WHERE id=?",
                        (admin_password, row[0]))
        else:
            con.execute("INSERT INTO users(name,email,password,role,status) VALUES(?,?,?,?,?)",
                        ("Admin", admin_email, admin_password, "admin", "approved"))
    elif not con.execute("SELECT id FROM users WHERE email='admin@painting.com'").fetchone():
        con.execute("INSERT INTO users(name,email,password,role,status) VALUES(?,?,?,?,?)",
                    ("Admin","admin@painting.com","admin123","admin","approved"))

def init_db():
    con = db()
    try:
        con.execute("SELECT id FROM users LIMIT 1").fetchone()
        _ensure_admin(con); con.commit(); con.close(); return
    except Exception:
        pass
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
    con.execute("UPDATE notifications SET is_read=COALESCE(is_read,0)")
    con.execute("UPDATE coupons SET percent=COALESCE(percent,0), min_order=COALESCE(min_order,0),"
                " active=COALESCE(active,1)")
    con.execute("UPDATE orders SET discount=COALESCE(discount,0)")
    for idx, table, col in [("idx_users_email","users","email"),
                            ("idx_orders_code","orders","order_code")]:
        try:
            con.execute(f"CREATE UNIQUE INDEX IF NOT EXISTS {idx} ON {table}({col})")
        except sqlite3.IntegrityError:
            pass  # legacy duplicates: keep the app running rather than crash on boot
    # Admin account. The SQLite file in the repo is reset on every Render
    # deploy, so a password changed in the app is lost on redeploy. Setting
    # ADMIN_PASSWORD (and optionally ADMIN_EMAIL) in the Render Environment
    # makes the admin login permanent: on every boot the admin user is
    # ensured with exactly that password. Never log the password.
    admin_email = os.environ.get("ADMIN_EMAIL", "admin@painting.com").strip().lower()
    admin_password = os.environ.get("ADMIN_PASSWORD", "")
    if admin_password:
        row = con.execute("SELECT id FROM users WHERE email=?", (admin_email,)).fetchone()
        if row:
            con.execute("UPDATE users SET password=?, role='admin', status='approved'"
                        " WHERE id=?", (admin_password, row[0]))
        else:
            con.execute("INSERT INTO users(name,email,password,role,status) VALUES(?,?,?,?,?)",
                        ("Admin", admin_email, admin_password, "admin", "approved"))
    elif not con.execute("SELECT * FROM users WHERE email='admin@painting.com'").fetchone():
        con.execute("INSERT INTO users(name,email,password,role,status) VALUES(?,?,?,?,?)",
                    ("Admin","admin@painting.com","admin123","admin","approved"))
    # Backfill: artists already waiting for approval before admin
    # notifications existed still alert every admin once (deduplicated by
    # checking for an existing notification naming that artist).
    admins = [r[0] for r in con.execute(
        "SELECT email FROM users WHERE role='admin' AND email IS NOT NULL AND email<>''")]
    if admins:
        for artist in con.execute(
                "SELECT name,email FROM users WHERE role='artist'"
                " AND status IN ('pending','more_proof')").fetchall():
            title = (f"New artist verification: {artist[0]} ({artist[1]})"
                     " is waiting for approval")
            for admin_addr in admins:
                exists = con.execute(
                    "SELECT 1 FROM notifications WHERE user_email=? AND title=?",
                    (admin_addr, title)).fetchone()
                if not exists:
                    con.execute(
                        "INSERT INTO notifications(user_email,title,body,link,is_read,created)"
                        " VALUES(?,?,?,?,0,?)",
                        (admin_addr, title,
                         "Open the Admin Dashboard to check the sample paintings and approve or reject this artist.",
                         "/admin", now()))
    con.commit(); con.close()

PAINTING_SELECT = """SELECT p.*, COALESCE(r.avg_rating,0) AS avg_rating,
    COALESCE(r.review_count,0) AS review_count FROM paintings p
    LEFT JOIN (SELECT painting_id, AVG(rating) AS avg_rating, COUNT(*) AS review_count
               FROM reviews GROUP BY painting_id) r ON r.painting_id=p.id"""

def notify(con, email, title, body="", link=""):
    if email:
        con.execute("INSERT INTO notifications(user_email,title,body,link,is_read,created)"
                    " VALUES(?,?,?,?,0,?)", (email, title, body, link, now()))

def notify_admins(con, title, body="", link="/admin"):
    for a in con.execute("SELECT email FROM users WHERE role='admin'").fetchall():
        notify(con, a["email"], title, body, link)

@app.context_processor
def inject():
    cart = session.get("cart", {})
    wishlist_count = unread = 0; wishlist_ids = set(); profile_photo = ""
    if session.get("email"):
        con = db()
        me = con.execute("SELECT profile_photo FROM users WHERE email=?",
                         (session["email"],)).fetchone()
        profile_photo = (me["profile_photo"] or "") if me else ""
        rows = con.execute("SELECT painting_id FROM wishlist WHERE user_email=?",
                           (session["email"],)).fetchall()
        wishlist_ids = {r["painting_id"] for r in rows}; wishlist_count = len(rows)
        unread = con.execute("SELECT COUNT(*) c FROM notifications WHERE user_email=? AND is_read=0",
                             (session["email"],)).fetchone()["c"]
        con.close()
    return {"categories": CATEGORIES, "category_descriptions": CATEGORY_DESCRIPTIONS,
            "category_images": CATEGORY_IMAGES,
            "cart_count": sum(cart.values()), "wishlist_count": wishlist_count,
            "wishlist_ids": wishlist_ids, "unread_notifications": unread,
            "current_profile_photo": profile_photo}

def cart_items():
    con = db(); items = []; subtotal = 0
    for pid, qty in session.get("cart", {}).items():
        p = con.execute("SELECT * FROM paintings WHERE id=?", (pid,)).fetchone()
        if p:
            items.append({"p": p, "qty": qty, "line": p["price"] * qty})
            subtotal += p["price"] * qty
    first_order = True
    if session.get("email"):
        first_order = con.execute(
            "SELECT COUNT(*) c FROM orders WHERE user_email=? AND status!='Cancelled'",
            (session["email"],)).fetchone()["c"] == 0
    con.close()
    delivery = 0 if subtotal == 0 or (first_order and subtotal >= FREE_DELIVERY_THRESHOLD) else DELIVERY_CHARGE
    return items, subtotal, delivery, subtotal + delivery

@app.before_request
def require_account_first():
    # Opening Alerts clears the unread badge on that same page.
    if request.endpoint == "notifications" and session.get("email"):
        con = db()
        con.execute("UPDATE notifications SET is_read=1 WHERE user_email=?", (session["email"],))
        con.commit(); con.close()
    # The account screen must appear first when the app opens.
    public = {"login","register","artist_verification","return_policy","robots","sitemap","static","payment_verify","help"}
    if request.endpoint in public or session.get("user"):
        return None
    return redirect(url_for("login", next=request.path))

@app.route("/")
def home():
    con = db()
    paintings = con.execute(PAINTING_SELECT + " ORDER BY p.id DESC LIMIT 12").fetchall()
    sessions = con.execute("SELECT * FROM live_sessions ORDER BY session_time LIMIT 4").fetchall()
    recent = []
    if session.get("email"):
        recent = con.execute(PAINTING_SELECT.replace("FROM paintings p", """FROM recently_viewed rv
            JOIN paintings p ON p.id=rv.painting_id""") +
            " WHERE rv.user_email=? ORDER BY rv.viewed_at DESC, rv.id DESC LIMIT 8",
            (session["email"],)).fetchall()
    con.close()
    return render_template("home.html", paintings=paintings, sessions=sessions, recent=recent)

@app.route("/gallery")
def gallery():
    cat = request.args.get("category",""); q = request.args.get("q","")
    sort = request.args.get("sort","new"); max_price = request.args.get("max_price","")
    min_price = request.args.get("min_price",""); art_type = request.args.get("art_type","")
    # Category clicks show every painting in that exact category; the only
    # search box is the header search (q), there is no gallery search/filter UI.
    if cat in CATEGORIES:
        sql = PAINTING_SELECT + (" WHERE p.category=? AND (p.name LIKE ? OR p.artist LIKE ?"
                                 " OR p.category LIKE ?)")
        args = [cat,"%"+q+"%","%"+q+"%","%"+q+"%"]
    else:
        sql = PAINTING_SELECT + (" WHERE p.category LIKE ? AND (p.name LIKE ? OR p.artist LIKE ?"
                                 " OR p.category LIKE ?)")
        args = ["%"+cat+"%","%"+q+"%","%"+q+"%","%"+q+"%"]
    if min_price.isdigit():
        sql += " AND p.price>=?"; args.append(int(min_price))
    if max_price.isdigit():
        sql += " AND p.price<=?"; args.append(int(max_price))
    if art_type in ("ready","custom"):
        sql += " AND p.art_type=?"; args.append(art_type)
    sql += {"price_low":" ORDER BY p.price ASC","price_high":" ORDER BY p.price DESC",
            "rating":" ORDER BY avg_rating DESC, review_count DESC"}.get(sort, " ORDER BY p.id DESC")
    con = db(); paintings = con.execute(sql, args).fetchall(); con.close()
    return render_template("gallery.html", paintings=paintings, cat=cat, q=q, sort=sort,
                           max_price=max_price, min_price=min_price, art_type=art_type)

@app.route("/product/<int:painting_id>")
def product(painting_id):
    con = db()
    p = con.execute(PAINTING_SELECT + " WHERE p.id=?", (painting_id,)).fetchone()
    related = []; reviews = []; can_review = False; my_review = None
    if p:
        related = con.execute(PAINTING_SELECT + " WHERE p.category=? AND p.id!=? LIMIT 4",
                              (p["category"], painting_id)).fetchall()
        reviews = con.execute("SELECT r.*, u.name reviewer FROM reviews r"
            " LEFT JOIN users u ON u.email=r.user_email WHERE r.painting_id=? ORDER BY r.id DESC",
            (painting_id,)).fetchall()
        if session.get("email"):
            con.execute("DELETE FROM recently_viewed WHERE user_email=? AND painting_id=?",
                        (session["email"], painting_id))
            con.execute("INSERT INTO recently_viewed(user_email,painting_id,viewed_at) VALUES(?,?,?)",
                        (session["email"], painting_id, now()))
            can_review = bool(con.execute("""SELECT 1 FROM orders o JOIN order_items oi
                ON oi.order_id=o.id WHERE o.user_email=? AND oi.painting_id=?
                AND o.status='Delivered'""", (session["email"], painting_id)).fetchone())
            my_review = con.execute("SELECT * FROM reviews WHERE user_email=? AND painting_id=?",
                                    (session["email"], painting_id)).fetchone()
            con.commit()
    artist_user = None; delivered_orders = 0
    if p:
        artist_user = con.execute("SELECT * FROM users WHERE email=?", (p["artist_email"],)).fetchone()
        delivered_orders = con.execute("""SELECT COUNT(DISTINCT o.id) c FROM orders o
            JOIN order_items oi ON oi.order_id=o.id JOIN paintings pp ON pp.id=oi.painting_id
            WHERE pp.artist_email=? AND o.status='Delivered'""", (p["artist_email"],)).fetchone()["c"]
    con.close()
    if not p: return "Painting not found", 404
    delivery_date = (datetime.now() + timedelta(days=p["delivery_days"] or 5)).strftime("%d %b %Y")
    return render_template("product.html", p=p, related=related, delivery_date=delivery_date,
                           artist_user=artist_user, delivered_orders=delivered_orders,
                           reviews=reviews, can_review=can_review, my_review=my_review)

@app.route("/pincode-check")
def pincode_check():
    pin = request.args.get("pincode","")
    if len(pin) == 6 and pin.isdigit():
        return jsonify(ok=True, message=f"Delivery available to {pin}. Estimated 3-7 days.")
    return jsonify(ok=False, message="Enter a correct 6-digit pincode.")

@app.route("/api/search-suggestions")
def search_suggestions():
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify(categories=[], paintings=[])
    ql = q.lower()
    prefix = [c for c in CATEGORIES if c.lower().startswith(ql)]
    contains = [c for c in CATEGORIES if ql in c.lower() and c not in prefix]
    cat_results = [{"name": c, "description": CATEGORY_DESCRIPTIONS.get(c, ""),
                    "url": "/gallery?category=" + c.replace(" ", "%20").replace("&", "%26").replace("/", "%2F")}
                   for c in (prefix + contains)[:8]]
    like_q = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    con = db()
    rows = con.execute(
        "SELECT id, name, artist, category FROM paintings WHERE name LIKE ? ESCAPE '\\' "
        "ORDER BY CASE WHEN lower(name) LIKE ? ESCAPE '\\' THEN 0 ELSE 1 END, name COLLATE NOCASE LIMIT 6",
        ("%" + like_q + "%", like_q.lower() + "%")).fetchall()
    con.close()
    painting_results = [{"id": r["id"], "name": r["name"], "artist": r["artist"] or "",
                         "category": r["category"] or "", "url": f"/product/{r['id']}"} for r in rows]
    return jsonify(categories=cat_results, paintings=painting_results)


# ---------- Photo uploads (no image links) ----------
# Uploaded photos are resized and stored as data URLs in the existing
# TEXT columns, so they survive in the database (no file storage needed
# on Render's free tier, where the disk resets on deploy).
MAX_PHOTO_BYTES = 10 * 1024 * 1024       # per photo, before resizing
MAX_PHOTO_BYTES_NO_PILLOW = 2 * 1024 * 1024
ALLOWED_PHOTO_FORMATS = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}

def _photo_magic(data):
    if data[:3] == b"\xff\xd8\xff": return "JPEG"
    if data[:8] == b"\x89PNG\r\n\x1a\n": return "PNG"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP": return "WEBP"
    return None

def image_upload(field, label, max_dim=1200, required=False):
    """Return (data_url_or_None, error_or_None) for an uploaded photo.
    data_url is None when no file was chosen (and not required)."""
    f = request.files.get(field)
    if not f or not f.filename:
        if required:
            return None, f"Please upload {label}."
        return None, None
    data = f.read()
    if not data:
        return None, f"{label.capitalize()} file is empty. Please choose the photo again."
    if len(data) > MAX_PHOTO_BYTES:
        return None, f"{label.capitalize()} is too large. Please upload a photo smaller than 10 MB."
    fmt = _photo_magic(data)
    if fmt not in ALLOWED_PHOTO_FORMATS:
        return None, f"{label.capitalize()} must be a JPG, PNG or WebP photo."
    try:
        from PIL import Image, ImageOps
    except ImportError:
        if len(data) > MAX_PHOTO_BYTES_NO_PILLOW:
            return None, f"{label.capitalize()} is too large. Please upload a photo smaller than 2 MB."
        return "data:%s;base64,%s" % (ALLOWED_PHOTO_FORMATS[fmt],
                                      base64.b64encode(data).decode()), None
    try:
        img = Image.open(io.BytesIO(data)); img.load()
        if img.format not in ALLOWED_PHOTO_FORMATS:
            return None, f"{label.capitalize()} must be a JPG, PNG or WebP photo."
        img = ImageOps.exif_transpose(img)
        if img.mode in ("RGBA", "LA", "P"):
            img = img.convert("RGBA")
            bg = Image.new("RGB", img.size, (255, 255, 255))
            bg.paste(img, mask=img.split()[-1]); img = bg
        else:
            img = img.convert("RGB")
        img.thumbnail((max_dim, max_dim))
        out = io.BytesIO(); img.save(out, "JPEG", quality=82, optimize=True)
    except Exception:
        return None, f"{label.capitalize()} could not be read. Please upload a JPG, PNG or WebP photo."
    return "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode(), None

@app.errorhandler(413)
def too_large(e):
    return render_template("message.html", title="Photos Too Large",
        text="The photos you uploaded are too large together. Please upload smaller photos (each under 10 MB) and try again."), 413

# ---------- Auth ----------
def valid_sample_dates(f):
    for x in ("sample1_date","sample2_date","sample3_date"):
        try:
            datetime.strptime(f.get(x,"").strip(), "%Y-%m-%d")
        except ValueError:
            return False
    return True

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        role = request.form["role"]
        status = "pending" if role == "artist" else "approved"
        f = request.form
        profile_photo, err = image_upload("profile_photo", "your profile photo", max_dim=512)
        if err:
            return render_template("message.html", title="Profile Photo Problem", text=err)
        profile_photo = profile_photo or ""
        samples = {}
        if role == "artist":
            required = ["phone","city_state","sample1_date","sample2_date","sample3_date","experience","art_categories"]
            if any(not f.get(x,"").strip() for x in required) or not valid_sample_dates(f) or not f.get("original_declaration") or not f.get("commission_agreement"):
                return render_template("message.html", title="Artist Verification Details Missing",
                    text="An artist account requires a phone number, city/state, 3 sample painting photos with the date each painting was made, a progress photo, experience, art categories, the original work declaration, and agreement to the 20% ArtNestora commission.")
            for field, label in [("sample1","sample painting 1 photo"),("sample2","sample painting 2 photo"),
                                 ("sample3","sample painting 3 photo"),
                                 ("progress_photo","the progress photo")]:
                samples[field], err = image_upload(field, label, required=True)
                if err:
                    return render_template("message.html", title="Photo Upload Problem", text=err)
        con = db()
        try:
            con.execute("""INSERT INTO users(name,email,password,role,status,phone,city_state,
                portfolio_url,sample1,sample2,sample3,sample1_date,sample2_date,sample3_date,
                progress_photo,experience,art_categories,profile_photo,
                verification_submitted) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (f["name"], f["email"].strip().lower(), f["password"], role, status,
                 f.get("phone",""), f.get("city_state",""), f.get("portfolio_url","").strip(),
                 samples.get("sample1",""), samples.get("sample2",""), samples.get("sample3",""),
                 f.get("sample1_date",""), f.get("sample2_date",""), f.get("sample3_date",""),
                 samples.get("progress_photo",""), f.get("experience",""), f.get("art_categories",""),
                 profile_photo,
                 now() if role=="artist" else ""))
            if role == "artist":
                notify_admins(con,
                    f"New artist verification: {f['name']} ({f['email'].strip().lower()}) is waiting for approval",
                    "Open the Admin Dashboard to check the sample paintings and approve or reject this artist.",
                    "/admin")
            con.commit()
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
        required = ["phone","city_state","sample1_date","sample2_date","sample3_date","experience","art_categories"]
        if any(not f.get(x,"").strip() for x in required) or not valid_sample_dates(f) or not f.get("original_declaration"):
            con.close(); return render_template("message.html", title="Details Missing",
                text="All verification details, 3 sample painting photos with the date each was made, a progress photo, and the original work declaration are required.")
        samples = {}
        for field, label in [("sample1","sample painting 1 photo"),("sample2","sample painting 2 photo"),
                             ("sample3","sample painting 3 photo"),
                             ("progress_photo","the progress photo")]:
            samples[field], err = image_upload(field, label, required=True)
            if err:
                con.close(); return render_template("message.html", title="Photo Upload Problem", text=err)
        con.execute("""UPDATE users SET status='pending',phone=?,city_state=?,portfolio_url=?,
            sample1=?,sample2=?,sample3=?,sample1_date=?,sample2_date=?,sample3_date=?,
            progress_photo=?,experience=?,art_categories=?,
            verification_submitted=? WHERE id=?""",
            (f["phone"],f["city_state"],f.get("portfolio_url","").strip(),samples["sample1"],samples["sample2"],
             samples["sample3"],f["sample1_date"],f["sample2_date"],f["sample3_date"],
             samples["progress_photo"],f["experience"],f["art_categories"],now(),user["id"]))
        notify_admins(con,
            f"New artist verification: {user['name']} ({user['email']}) is waiting for approval",
            "This artist resubmitted verification proof. Open the Admin Dashboard to check and approve or reject.",
            "/admin")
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
      "coupons": con.execute("SELECT * FROM coupons ORDER BY id DESC").fetchall(),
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
    artist = con.execute("SELECT email FROM users WHERE id=?", (user_id,)).fetchone()
    msgs = {"approved": ("Artist Account Approved", "Your artist account is approved. You can now sign in and sell your art."),
            "rejected": ("Artist Account Rejected", "Your artist account was not approved. You can submit new proof on the verification page."),
            "more_proof": ("More Proof Needed", "The admin needs more proof for your artist verification.")}
    if artist and status in msgs:
        notify(con, artist["email"], msgs[status][0], msgs[status][1], "/login")
    con.commit(); con.close()
    return redirect(url_for("admin"))

@app.route("/admin/approve/<int:user_id>")
def approve(user_id):
    if session.get("role") != "admin": return redirect(url_for("login"))
    con = db(); con.execute("UPDATE users SET status='approved',verified_at=? WHERE id=?", (now(), user_id))
    u = con.execute("SELECT email FROM users WHERE id=?", (user_id,)).fetchone()
    if u: notify(con, u["email"], "Artist Account Approved", "Your artist account is approved.", "/login")
    con.commit(); con.close()
    return redirect(url_for("admin"))

@app.route("/admin/reject/<int:user_id>")
def reject(user_id):
    if session.get("role") != "admin": return redirect(url_for("login"))
    con = db(); con.execute("UPDATE users SET status='rejected' WHERE id=?", (user_id,))
    u = con.execute("SELECT email FROM users WHERE id=?", (user_id,)).fetchone()
    if u: notify(con, u["email"], "Artist Account Rejected", "Your artist account was not approved.", "/login")
    con.commit(); con.close()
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
    o = con.execute("SELECT user_email,order_code FROM orders WHERE id=?", (order_id,)).fetchone()
    if o:
        notify(con, o["user_email"], f"Order {status}",
               f"Your order {o['order_code']} is now {status}.", "/my-orders")
    con.commit(); con.close()
    return redirect(url_for("admin"))

@app.route("/admin/return/<int:return_id>/<decision>")
def admin_return(return_id, decision):
    if session.get("role") != "admin": return redirect(url_for("login"))
    status = "Approved" if decision == "approve" else "Rejected"
    con = db(); con.execute("UPDATE returns SET status=? WHERE id=?", (status, return_id))
    r = con.execute("SELECT user_email FROM returns WHERE id=?", (return_id,)).fetchone()
    if r: notify(con, r["user_email"], f"Return {status}", f"Your return request was {status.lower()}.", "/my-orders")
    con.commit(); con.close()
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
        image, err = image_upload("image", "the painting photo", max_dim=1400)
        if err:
            return render_template("message.html", title="Photo Upload Problem", text=err)
        con = db()
        cur = con.execute("""INSERT INTO paintings(name,artist,artist_email,price,mrp,description,
            category,image,size,medium,art_type,delivery_days,created) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (request.form["name"], session["user"], session["email"], price, max(mrp,price),
             request.form["description"], request.form["category"],
             image or DEFAULT_IMAGE, request.form.get("size",""),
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
    coupon_code = (request.values.get("coupon_code","") or "").strip().upper()
    discount = 0; coupon_msg = ""
    if coupon_code:
        con = db()
        c = con.execute("SELECT * FROM coupons WHERE code=? AND active=1", (coupon_code,)).fetchone()
        con.close()
        if not c:
            coupon_msg = "This coupon code is not valid."
        elif subtotal < (c["min_order"] or 0):
            coupon_msg = f"This coupon needs a minimum order of Rs.{c['min_order']}."
        else:
            discount = round(subtotal * c["percent"] / 100)
            coupon_msg = f"Coupon {coupon_code} applied: {c['percent']}% off."
    total = max(subtotal + delivery - discount, 0)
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
            payment_status,status,created,coupon_code,discount) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (code, session["email"], f["name"], f["phone"], f["email"], f["address"], f["city"],
             f["state"], f["pincode"], f.get("landmark",""), f.get("instructions",""),
             subtotal, delivery, total, method,
             "Pending" if method=="online" else "COD - pay on delivery", "Placed", now(),
             coupon_code if discount else "", discount))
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
        notify(con, session["email"], "Order Placed",
               f"Your order {code} has been placed. Total Rs.{total}.", "/my-orders")
        for it in items:
            notify(con, it["p"]["artist_email"], "New Order for Your Art",
                   f"Order {code}: {it['p']['name']} x {it['qty']}.", "/artist-earnings")
        notify_admins(con, "New Order Placed", f"Order {code} placed. Total Rs.{total}.")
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
    con = db()
    saved_addresses = con.execute("SELECT * FROM addresses WHERE user_email=? ORDER BY id DESC",
                                  (session["email"],)).fetchall()
    con.close()
    return render_template("checkout.html", items=items, subtotal=subtotal, delivery=delivery, total=total,
                           discount=discount, coupon_code=coupon_code if discount else "",
                           coupon_input=coupon_code, coupon_msg=coupon_msg,
                           saved_addresses=saved_addresses,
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
        photo, err = image_upload("photo_url", "the damage photo")
        if err:
            con.close(); return render_template("message.html", title="Photo Upload Problem", text=err)
        con.execute("INSERT INTO returns(order_id,user_email,reason,details,photo_url,created) VALUES(?,?,?,?,?,?)",
            (order_id, session["email"], reason, request.form.get("details",""),
             photo or "", now()))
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


# ---------- Wishlist / Notifications / Profile / Addresses / Reviews / Coupons / Help ----------
@app.route("/wishlist/toggle/<int:painting_id>", methods=["POST"])
def wishlist_toggle(painting_id):
    if not session.get("user"): return redirect(url_for("login"))
    con = db()
    existing = con.execute("SELECT id FROM wishlist WHERE user_email=? AND painting_id=?",
                           (session["email"], painting_id)).fetchone()
    if existing:
        con.execute("DELETE FROM wishlist WHERE id=?", (existing["id"],))
    elif con.execute("SELECT id FROM paintings WHERE id=?", (painting_id,)).fetchone():
        con.execute("INSERT INTO wishlist(user_email,painting_id,created) VALUES(?,?,?)",
                    (session["email"], painting_id, now()))
    con.commit(); con.close()
    nxt = request.form.get("next","")
    if nxt.startswith("/") and not nxt.startswith("//"): return redirect(nxt)
    return redirect(request.referrer or url_for("wishlist"))

@app.route("/wishlist")
def wishlist():
    if not session.get("user"): return redirect(url_for("login"))
    con = db()
    paintings = con.execute(PAINTING_SELECT.replace("FROM paintings p",
        "FROM wishlist w JOIN paintings p ON p.id=w.painting_id") +
        " WHERE w.user_email=? ORDER BY w.id DESC", (session["email"],)).fetchall()
    con.close()
    return render_template("wishlist.html", paintings=paintings)

@app.route("/notifications")
def notifications():
    if not session.get("user"): return redirect(url_for("login"))
    con = db()
    rows = con.execute("SELECT * FROM notifications WHERE user_email=? ORDER BY id DESC",
                       (session["email"],)).fetchall()
    con.execute("UPDATE notifications SET is_read=1 WHERE user_email=?", (session["email"],))
    con.commit(); con.close()
    return render_template("notifications.html", notifications=rows)

@app.route("/profile", methods=["GET","POST"])
def profile():
    if not session.get("user"): return redirect(url_for("login"))
    con = db()
    if request.method == "POST":
        if request.form.get("action") == "password":
            user = con.execute("SELECT * FROM users WHERE email=? AND password=?",
                (session["email"], request.form.get("current_password",""))).fetchone()
            if not user:
                con.close(); return render_template("message.html", title="Wrong Password",
                    text="Please enter your current password correctly.")
            if len(request.form.get("new_password","")) < 8:
                con.close(); return render_template("message.html", title="Password Short",
                    text="The new password must be at least 8 characters long.")
            con.execute("UPDATE users SET password=? WHERE id=?",
                        (request.form["new_password"], user["id"])); con.commit(); con.close()
            return render_template("message.html", title="Password Changed",
                text="Your password has been changed. Please keep it safe.")
        name = request.form.get("name","").strip()
        uploaded, err = image_upload("profile_photo", "your profile photo", max_dim=512)
        if err:
            con.close(); return render_template("message.html", title="Profile Photo Problem", text=err)
        if uploaded:
            profile_photo = uploaded
        else:  # no new photo chosen: keep the current one
            row = con.execute("SELECT profile_photo FROM users WHERE email=?",
                              (session["email"],)).fetchone()
            profile_photo = (row["profile_photo"] or "") if row else ""
        if name:
            con.execute("UPDATE users SET name=?,phone=?,profile_photo=? WHERE email=?",
                        (name, request.form.get("phone","").strip(), profile_photo, session["email"]))
            con.commit(); session["user"] = name
        con.close(); return redirect(url_for("profile"))
    user = con.execute("SELECT * FROM users WHERE email=?", (session["email"],)).fetchone()
    con.close()
    return render_template("profile.html", user=user)

@app.route("/addresses", methods=["GET","POST"])
def addresses():
    if not session.get("user"): return redirect(url_for("login"))
    con = db()
    if request.method == "POST":
        f = request.form
        if len(f.get("pincode","")) != 6 or not f["pincode"].isdigit():
            con.close(); return render_template("message.html", title="Pincode Wrong",
                text="Please enter a correct 6-digit pincode.")
        con.execute("""INSERT INTO addresses(user_email,name,phone,address,city,state,pincode,
            landmark,created) VALUES(?,?,?,?,?,?,?,?,?)""",
            (session["email"], f["name"], f["phone"], f["address"], f["city"], f["state"],
             f["pincode"], f.get("landmark",""), now()))
        con.commit(); con.close(); return redirect(url_for("addresses"))
    rows = con.execute("SELECT * FROM addresses WHERE user_email=? ORDER BY id DESC",
                       (session["email"],)).fetchall()
    con.close()
    return render_template("addresses.html", addresses=rows)

@app.route("/addresses/delete/<int:address_id>", methods=["POST"])
def address_delete(address_id):
    if not session.get("user"): return redirect(url_for("login"))
    con = db()
    con.execute("DELETE FROM addresses WHERE id=? AND user_email=?", (address_id, session["email"]))
    con.commit(); con.close()
    return redirect(url_for("addresses"))

@app.route("/product/<int:painting_id>/review", methods=["POST"])
def product_review(painting_id):
    if not session.get("user"): return redirect(url_for("login"))
    rating = int(request.form.get("rating") or 0)
    if rating < 1 or rating > 5:
        return render_template("message.html", title="Rating Missing",
            text="Please choose a rating from 1 to 5 stars.")
    con = db()
    order = con.execute("""SELECT o.id FROM orders o JOIN order_items oi ON oi.order_id=o.id
        WHERE o.user_email=? AND oi.painting_id=? AND o.status='Delivered' ORDER BY o.id DESC""",
        (session["email"], painting_id)).fetchone()
    if not order:
        con.close(); return render_template("message.html", title="Review Not Allowed",
            text="You can review a painting only after your order is delivered.")
    existing = con.execute("SELECT id FROM reviews WHERE user_email=? AND painting_id=?",
                           (session["email"], painting_id)).fetchone()
    if existing:
        con.execute("UPDATE reviews SET rating=?,review=?,order_id=?,created=? WHERE id=?",
                    (rating, request.form.get("review","").strip(), order["id"], now(), existing["id"]))
    else:
        con.execute("INSERT INTO reviews(user_email,painting_id,order_id,rating,review,created)"
                    " VALUES(?,?,?,?,?,?)",
                    (session["email"], painting_id, order["id"], rating,
                     request.form.get("review","").strip(), now()))
    p = con.execute("SELECT artist_email,name FROM paintings WHERE id=?", (painting_id,)).fetchone()
    if p:
        notify(con, p["artist_email"], "New Review for Your Art",
               f"You received a {rating}-star review for {p['name']}.", f"/product/{painting_id}")
    con.commit(); con.close()
    return redirect(url_for("product", painting_id=painting_id))

@app.route("/admin/coupon", methods=["POST"])
def admin_coupon():
    if session.get("role") != "admin": return redirect(url_for("login"))
    code = request.form.get("code","").strip().upper()
    percent = int(request.form.get("percent") or 0)
    min_order = int(request.form.get("min_order") or 0)
    if not code or percent < 1 or percent > 90:
        return render_template("message.html", title="Coupon Details Wrong",
            text="Enter a coupon code and a discount between 1% and 90%.")
    con = db()
    try:
        con.execute("INSERT INTO coupons(code,percent,min_order,active,created) VALUES(?,?,?,1,?)",
                    (code, percent, min_order, now())); con.commit()
        msg = f"Coupon {code} created: {percent}% off on orders of Rs.{min_order} and above."
    except sqlite3.IntegrityError:
        msg = "This coupon code already exists."
    con.close()
    return render_template("message.html", title="Coupon", text=msg)

@app.route("/admin/coupon/<int:coupon_id>/toggle", methods=["POST"])
def admin_coupon_toggle(coupon_id):
    if session.get("role") != "admin": return redirect(url_for("login"))
    con = db()
    con.execute("UPDATE coupons SET active=CASE WHEN active=1 THEN 0 ELSE 1 END WHERE id=?",
                (coupon_id,)); con.commit(); con.close()
    return redirect(url_for("admin"))

@app.route("/help")
def help():
    return render_template("help.html", commission_percent=COMMISSION_PERCENT)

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
