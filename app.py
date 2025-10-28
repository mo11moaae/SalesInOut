from flask import Flask, render_template, request, redirect, session, flash, send_file
import sqlite3
import hashlib
import pandas as pd
import os
from datetime import datetime
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "rahasia-super-kuat"
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
DB_NAME = "database.db"

# Create uploads directory if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    # Tabel sales
    c.execute('''CREATE TABLE IF NOT EXISTS sales (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tanggal TEXT,
                    toko_id INTEGER,
                    item_id INTEGER,
                    qty INTEGER,
                    harga REAL,
                    diskon REAL,
                    pengunjung INTEGER,
                    pembeli INTEGER,
                    salesman TEXT,
                    jenis TEXT,
                    toko TEXT,
                    item TEXT
                )''')

    # Tabel users
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE,
                    password TEXT,
                    role TEXT
                )''')

    # Tabel master barang
    c.execute('''CREATE TABLE IF NOT EXISTS master_barang (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kode_barang TEXT UNIQUE,
                    nama_barang TEXT,
                    harga_dasar REAL,
                    created_at TEXT,
                    updated_at TEXT
                )''')

    # Tabel master toko
    c.execute('''CREATE TABLE IF NOT EXISTS master_toko (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kode_toko TEXT UNIQUE,
                    nama_toko TEXT,
                    alamat TEXT,
                    created_at TEXT,
                    updated_at TEXT
                )''')

    # Tabel user_toko_access (user penjualan akses ke toko tertentu)
    c.execute('''CREATE TABLE IF NOT EXISTS user_toko_access (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    toko_id INTEGER,
                    FOREIGN KEY (user_id) REFERENCES users (id),
                    FOREIGN KEY (toko_id) REFERENCES master_toko (id),
                    UNIQUE(user_id, toko_id)
                )''')

    # Tabel user_link (user penjualan link ke user pembelian)
    c.execute('''CREATE TABLE IF NOT EXISTS user_link (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    penjualan_user_id INTEGER,
                    pembelian_user_id INTEGER,
                    FOREIGN KEY (penjualan_user_id) REFERENCES users (id),
                    FOREIGN KEY (pembelian_user_id) REFERENCES users (id),
                    UNIQUE(penjualan_user_id, pembelian_user_id)
                )''')

    # Cek apakah superadmin sudah ada
    c.execute("SELECT * FROM users WHERE role='superadmin'")
    exists = c.fetchone()

    if not exists:
        default_user = ("admin", hash_password("admin123"), "superadmin")
        c.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", default_user)
        print("✅ Superadmin default dibuat -> username: admin | password: admin123")

    conn.commit()
    conn.close()

def role_required(roles):
    def wrapper(f):
        def decorated_function(*args, **kwargs):
            if "role" not in session or session["role"] not in roles:
                return "❌ Akses ditolak!"
            return f(*args, **kwargs)
        decorated_function.__name__ = f.__name__
        return decorated_function
    return wrapper

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = hash_password(request.form["password"])

        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("SELECT id, role FROM users WHERE username=? AND password=?", (username, password))
        user = c.fetchone()
        conn.close()

        if user:
            session["user_id"] = user[0]
            session["role"] = user[1]
            session["username"] = username
            return redirect("/")
        else:
            return "❌ Login gagal!"
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

@app.route("/")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    # Ringkasan umum
    c.execute("SELECT SUM(pengunjung), SUM(pembeli) FROM sales")
    total_pengunjung, total_pembeli = c.fetchone()

    c.execute("SELECT SUM(qty * harga * (1 - diskon/100)) FROM sales WHERE jenis='penjualan'")
    total_penjualan = c.fetchone()[0] or 0

    c.execute("""
        SELECT salesman,
               SUM(qty * harga * (1 - diskon/100)) as total_sales,
               SUM(pengunjung),
               SUM(pembeli)
        FROM sales
        GROUP BY salesman
    """)
    per_salesman = c.fetchall()
    conn.close()

    konversi = 0
    if total_pengunjung and total_pengunjung > 0:
        konversi = (total_pembeli / total_pengunjung) * 100

    return render_template(
        "dashboard.html",
        username=session.get("username"),
        role=session.get("role"),
        total_pengunjung=total_pengunjung or 0,
        total_pembeli=total_pembeli or 0,
        total_penjualan=total_penjualan,
        konversi=round(konversi, 2),
        per_salesman=per_salesman
    )

@app.route("/users")
@role_required(["superadmin"])
def users():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT id, username, role FROM users")
    users = c.fetchall()
    conn.close()
    return render_template("users.html", users=users)

@app.route("/users/add", methods=["POST"])
@role_required(["superadmin"])
def add_user():
    username = request.form["username"]
    password = hash_password(request.form["password"])
    role = request.form["role"]

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    try:
        c.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", 
                  (username, password, role))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return "❌ Username sudah ada!"
    conn.close()
    return redirect("/users")

@app.route("/users/delete/<int:user_id>", methods=["POST"])
@role_required(["superadmin"])
def delete_user(user_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM users WHERE id=? AND role!='superadmin'", (user_id,))
    conn.commit()
    conn.close()
    return redirect("/users")

@app.route("/users/update/<int:user_id>", methods=["POST"])
@role_required(["superadmin"])
def update_user(user_id):
    new_password = request.form["password"]
    hashed_pw = hash_password(new_password)

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("UPDATE users SET password=? WHERE id=? AND role!='superadmin'", (hashed_pw, user_id))
    conn.commit()
    conn.close()
    return redirect("/users")

@app.route("/profile", methods=["GET", "POST"])
def profile():
    if "user_id" not in session:
        return redirect("/login")

    if request.method == "POST":
        old_password = hash_password(request.form["old_password"])
        new_password = hash_password(request.form["new_password"])

        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("SELECT password FROM users WHERE id=?", (session["user_id"],))
        current_pw = c.fetchone()[0]

        if current_pw != old_password:
            conn.close()
            return "❌ Password lama salah!"

        c.execute("UPDATE users SET password=? WHERE id=?", (new_password, session["user_id"]))
        conn.commit()
        conn.close()
        return "✅ Password berhasil diubah! Silakan login lagi."

    return render_template("profile.html", username=session.get("username"), role=session.get("role"))

# Routes untuk Penjualan
@app.route("/penjualan", methods=["GET", "POST"])
@role_required(["superadmin", "penjualan", "viewer"])
def penjualan():
    if "user_id" not in session:
        return redirect("/login")
    
    if request.method == "POST":
        if session.get("role") in ["superadmin", "penjualan"]:
            try:
                tanggal = request.form["tanggal"]
                toko = request.form["toko"]
                item = request.form["item"]
                qty = int(request.form["qty"])
                harga = float(request.form["harga"])
                diskon = float(request.form.get("diskon", 0))
                pengunjung = int(request.form.get("pengunjung", 0))
                pembeli = int(request.form.get("pembeli", 0))
                salesman = request.form["salesman"]
                
                conn = sqlite3.connect(DB_NAME)
                c = conn.cursor()
                c.execute("""INSERT INTO sales 
                            (tanggal, toko, item, qty, harga, diskon, pengunjung, pembeli, salesman, jenis)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'penjualan')""",
                         (tanggal, toko, item, qty, harga, diskon, pengunjung, pembeli, salesman))
                conn.commit()
                conn.close()
                flash("✅ Data penjualan berhasil ditambahkan!")
                return redirect("/penjualan")
            except Exception as e:
                flash(f"❌ Error: {str(e)}")
        else:
            flash("❌ Akses ditolak untuk menambah data!")
    
    # Tampilkan data penjualan
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM sales WHERE jenis='penjualan' ORDER BY tanggal DESC LIMIT 50")
    penjualan_data = c.fetchall()
    conn.close()
    
    return render_template("penjualan.html", 
                         username=session.get("username"), 
                         role=session.get("role"),
                         penjualan_data=penjualan_data)

# Routes untuk Pembelian
@app.route("/pembelian", methods=["GET", "POST"])
@role_required(["superadmin", "pembelian", "viewer"])
def pembelian():
    if "user_id" not in session:
        return redirect("/login")
    
    if request.method == "POST":
        if session.get("role") in ["superadmin", "pembelian"]:
            try:
                tanggal = request.form["tanggal"]
                toko = request.form["toko"]
                item = request.form["item"]
                qty = int(request.form["qty"])
                harga = float(request.form["harga"])
                diskon = float(request.form.get("diskon", 0))
                salesman = request.form["salesman"]
                
                conn = sqlite3.connect(DB_NAME)
                c = conn.cursor()
                c.execute("""INSERT INTO sales 
                            (tanggal, toko, item, qty, harga, diskon, pengunjung, pembeli, salesman, jenis)
                            VALUES (?, ?, ?, ?, ?, ?, 0, 0, ?, 'pembelian')""",
                         (tanggal, toko, item, qty, harga, diskon, salesman))
                conn.commit()
                conn.close()
                flash("✅ Data pembelian berhasil ditambahkan!")
                return redirect("/pembelian")
            except Exception as e:
                flash(f"❌ Error: {str(e)}")
        else:
            flash("❌ Akses ditolak untuk menambah data!")
    
    # Tampilkan data pembelian
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM sales WHERE jenis='pembelian' ORDER BY tanggal DESC LIMIT 50")
    pembelian_data = c.fetchall()
    conn.close()
    
    return render_template("pembelian.html", 
                         username=session.get("username"), 
                         role=session.get("role"),
                         pembelian_data=pembelian_data)

# Route untuk melihat semua transaksi
@app.route("/transaksi")
@role_required(["superadmin", "viewer"])
def transaksi():
    if "user_id" not in session:
        return redirect("/login")
    
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM sales ORDER BY tanggal DESC LIMIT 100")
    transaksi_data = c.fetchall()
    conn.close()
    
    return render_template("transaksi.html", 
                         username=session.get("username"), 
                         role=session.get("role"),
                         transaksi_data=transaksi_data)

# Route untuk menghapus transaksi
@app.route("/transaksi/delete/<int:transaksi_id>", methods=["POST"])
@role_required(["superadmin"])
def delete_transaksi(transaksi_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM sales WHERE id=?", (transaksi_id,))
    conn.commit()
    conn.close()
    flash("✅ Transaksi berhasil dihapus!")
    return redirect("/transaksi")

# ======= MASTER DATA ROUTES =======

# Master Barang Routes
@app.route("/master/barang", methods=["GET", "POST"])
@role_required(["superadmin"])
def master_barang():
    if "user_id" not in session:
        return redirect("/login")
    
    if request.method == "POST":
        try:
            kode_barang = request.form["kode_barang"]
            nama_barang = request.form["nama_barang"]
            harga_dasar = float(request.form["harga_dasar"])
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            conn = sqlite3.connect(DB_NAME)
            c = conn.cursor()
            c.execute("""INSERT INTO master_barang 
                        (kode_barang, nama_barang, harga_dasar, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?)""",
                     (kode_barang, nama_barang, harga_dasar, now, now))
            conn.commit()
            conn.close()
            flash("✅ Data barang berhasil ditambahkan!")
        except Exception as e:
            flash(f"❌ Error: {str(e)}")
        return redirect("/master/barang")
    
    # Tampilkan data barang
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM master_barang ORDER BY nama_barang")
    barang_data = c.fetchall()
    conn.close()
    
    return render_template("master_barang.html", 
                         username=session.get("username"), 
                         role=session.get("role"),
                         barang_data=barang_data)

# Master Toko Routes
@app.route("/master/toko", methods=["GET", "POST"])
@role_required(["superadmin"])
def master_toko():
    if "user_id" not in session:
        return redirect("/login")
    
    if request.method == "POST":
        try:
            kode_toko = request.form["kode_toko"]
            nama_toko = request.form["nama_toko"]
            alamat = request.form.get("alamat", "")
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            conn = sqlite3.connect(DB_NAME)
            c = conn.cursor()
            c.execute("""INSERT INTO master_toko 
                        (kode_toko, nama_toko, alamat, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?)""",
                     (kode_toko, nama_toko, alamat, now, now))
            conn.commit()
            conn.close()
            flash("✅ Data toko berhasil ditambahkan!")
        except Exception as e:
            flash(f"❌ Error: {str(e)}")
        return redirect("/master/toko")
    
    # Tampilkan data toko
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM master_toko ORDER BY nama_toko")
    toko_data = c.fetchall()
    conn.close()
    
    return render_template("master_toko.html", 
                         username=session.get("username"), 
                         role=session.get("role"),
                         toko_data=toko_data)

# User Linking Routes
@app.route("/master/user_link", methods=["GET", "POST"])
@role_required(["superadmin"])
def user_link():
    if "user_id" not in session:
        return redirect("/login")
    
    if request.method == "POST":
        action = request.form.get("action")
        
        if action == "link_users":
            try:
                penjualan_user_id = int(request.form["penjualan_user_id"])
                pembelian_user_id = int(request.form["pembelian_user_id"])
                
                conn = sqlite3.connect(DB_NAME)
                c = conn.cursor()
                c.execute("""INSERT INTO user_link 
                            (penjualan_user_id, pembelian_user_id)
                            VALUES (?, ?)""",
                         (penjualan_user_id, pembelian_user_id))
                conn.commit()
                conn.close()
                flash("✅ Link user berhasil ditambahkan!")
            except Exception as e:
                flash(f"❌ Error: {str(e)}")
        
        elif action == "link_toko":
            try:
                user_id = int(request.form["user_id"])
                toko_ids = request.form.getlist("toko_ids")
                
                conn = sqlite3.connect(DB_NAME)
                c = conn.cursor()
                
                # Hapus link toko lama untuk user ini
                c.execute("DELETE FROM user_toko_access WHERE user_id=?", (user_id,))
                
                # Tambah link toko baru (maksimal 30)
                for toko_id in toko_ids[:30]:  # Limit 30 toko
                    c.execute("""INSERT INTO user_toko_access 
                                (user_id, toko_id) VALUES (?, ?)""",
                             (user_id, int(toko_id)))
                
                conn.commit()
                conn.close()
                flash("✅ Link toko user berhasil diupdate!")
            except Exception as e:
                flash(f"❌ Error: {str(e)}")
        
        return redirect("/master/user_link")
    
    # Ambil data untuk form
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # User penjualan dan pembelian
    c.execute("SELECT id, username, role FROM users WHERE role IN ('penjualan', 'pembelian')")
    users_data = c.fetchall()
    
    # Data toko
    c.execute("SELECT id, kode_toko, nama_toko FROM master_toko ORDER BY nama_toko")
    toko_data = c.fetchall()
    
    # Link yang sudah ada
    c.execute("""SELECT ul.id, u1.username as penjualan_user, u2.username as pembelian_user
                 FROM user_link ul
                 JOIN users u1 ON ul.penjualan_user_id = u1.id
                 JOIN users u2 ON ul.pembelian_user_id = u2.id""")
    user_links = c.fetchall()
    
    # User toko access
    c.execute("""SELECT u.username, mt.nama_toko, uta.user_id, uta.toko_id
                 FROM user_toko_access uta
                 JOIN users u ON uta.user_id = u.id
                 JOIN master_toko mt ON uta.toko_id = mt.id
                 ORDER BY u.username, mt.nama_toko""")
    user_toko_access = c.fetchall()
    
    conn.close()
    
    return render_template("user_link.html", 
                         username=session.get("username"), 
                         role=session.get("role"),
                         users_data=users_data,
                         toko_data=toko_data,
                         user_links=user_links,
                         user_toko_access=user_toko_access)

# Excel Import Routes
@app.route("/master/import", methods=["GET", "POST"])
@role_required(["superadmin"])
def import_excel():
    if "user_id" not in session:
        return redirect("/login")
    
    if request.method == "POST":
        try:
            file = request.files['excel_file']
            import_type = request.form['import_type']
            
            if file and file.filename.endswith(('.xlsx', '.xls')):
                filename = secure_filename(file.filename)
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                
                # Process Excel file
                df = pd.read_excel(filepath)
                
                conn = sqlite3.connect(DB_NAME)
                c = conn.cursor()
                now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                
                if import_type == "barang":
                    # Expected columns: kode_barang, nama_barang, harga_dasar
                    for _, row in df.iterrows():
                        try:
                            c.execute("""INSERT OR REPLACE INTO master_barang 
                                        (kode_barang, nama_barang, harga_dasar, created_at, updated_at)
                                        VALUES (?, ?, ?, ?, ?)""",
                                     (str(row['kode_barang']), str(row['nama_barang']), 
                                      float(row['harga_dasar']), now, now))
                        except Exception as e:
                            flash(f"❌ Error row {_+1}: {str(e)}")
                
                elif import_type == "toko":
                    # Expected columns: kode_toko, nama_toko, alamat
                    for _, row in df.iterrows():
                        try:
                            c.execute("""INSERT OR REPLACE INTO master_toko 
                                        (kode_toko, nama_toko, alamat, created_at, updated_at)
                                        VALUES (?, ?, ?, ?, ?)""",
                                     (str(row['kode_toko']), str(row['nama_toko']), 
                                      str(row.get('alamat', '')), now, now))
                        except Exception as e:
                            flash(f"❌ Error row {_+1}: {str(e)}")
                
                conn.commit()
                conn.close()
                
                # Delete uploaded file
                os.remove(filepath)
                
                flash(f"✅ Import {import_type} berhasil! {len(df)} baris diproses.")
            else:
                flash("❌ File harus berformat Excel (.xlsx atau .xls)")
                
        except Exception as e:
            flash(f"❌ Error import: {str(e)}")
        
        return redirect("/master/import")
    
    return render_template("import_excel.html", 
                         username=session.get("username"), 
                         role=session.get("role"))

# Edit dan Delete Master Data Routes
@app.route("/master/barang/edit", methods=["POST"])
@role_required(["superadmin"])
def edit_barang():
    try:
        barang_id = int(request.form["barang_id"])
        kode_barang = request.form["kode_barang"]
        nama_barang = request.form["nama_barang"]
        harga_dasar = float(request.form["harga_dasar"])
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("""UPDATE master_barang SET 
                    kode_barang=?, nama_barang=?, harga_dasar=?, updated_at=?
                    WHERE id=?""",
                 (kode_barang, nama_barang, harga_dasar, now, barang_id))
        conn.commit()
        conn.close()
        flash("✅ Data barang berhasil diupdate!")
    except Exception as e:
        flash(f"❌ Error: {str(e)}")
    return redirect("/master/barang")

@app.route("/master/barang/delete/<int:barang_id>", methods=["POST"])
@role_required(["superadmin"])
def delete_barang(barang_id):
    try:
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("DELETE FROM master_barang WHERE id=?", (barang_id,))
        conn.commit()
        conn.close()
        flash("✅ Data barang berhasil dihapus!")
    except Exception as e:
        flash(f"❌ Error: {str(e)}")
    return redirect("/master/barang")

@app.route("/master/toko/edit", methods=["POST"])
@role_required(["superadmin"])
def edit_toko():
    try:
        toko_id = int(request.form["toko_id"])
        kode_toko = request.form["kode_toko"]
        nama_toko = request.form["nama_toko"]
        alamat = request.form.get("alamat", "")
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("""UPDATE master_toko SET 
                    kode_toko=?, nama_toko=?, alamat=?, updated_at=?
                    WHERE id=?""",
                 (kode_toko, nama_toko, alamat, now, toko_id))
        conn.commit()
        conn.close()
        flash("✅ Data toko berhasil diupdate!")
    except Exception as e:
        flash(f"❌ Error: {str(e)}")
    return redirect("/master/toko")

@app.route("/master/toko/delete/<int:toko_id>", methods=["POST"])
@role_required(["superadmin"])
def delete_toko(toko_id):
    try:
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("DELETE FROM master_toko WHERE id=?", (toko_id,))
        conn.commit()
        conn.close()
        flash("✅ Data toko berhasil dihapus!")
    except Exception as e:
        flash(f"❌ Error: {str(e)}")
    return redirect("/master/toko")

# API untuk search autocomplete
@app.route("/api/search/barang")
def api_search_barang():
    query = request.args.get('q', '').lower()
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""SELECT id, kode_barang, nama_barang, harga_dasar 
                 FROM master_barang 
                 WHERE LOWER(kode_barang) LIKE ? OR LOWER(nama_barang) LIKE ?
                 ORDER BY nama_barang LIMIT 20""", 
              (f"%{query}%", f"%{query}%"))
    results = c.fetchall()
    conn.close()
    
    barang_list = []
    for result in results:
        barang_list.append({
            'id': result[0],
            'kode': result[1],
            'nama': result[2],
            'harga': result[3]
        })
    
    return {"results": barang_list}

@app.route("/api/search/toko")
def api_search_toko():
    query = request.args.get('q', '').lower()
    user_id = session.get('user_id')
    user_role = session.get('role')
    
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    
    # Jika user penjualan, hanya tampilkan toko yang dia bisa akses
    if user_role == 'penjualan':
        c.execute("""SELECT mt.id, mt.kode_toko, mt.nama_toko 
                     FROM master_toko mt
                     JOIN user_toko_access uta ON mt.id = uta.toko_id
                     WHERE uta.user_id = ? AND 
                           (LOWER(mt.kode_toko) LIKE ? OR LOWER(mt.nama_toko) LIKE ?)
                     ORDER BY mt.nama_toko LIMIT 20""", 
                  (user_id, f"%{query}%", f"%{query}%"))
    else:
        c.execute("""SELECT id, kode_toko, nama_toko 
                     FROM master_toko 
                     WHERE LOWER(kode_toko) LIKE ? OR LOWER(nama_toko) LIKE ?
                     ORDER BY nama_toko LIMIT 20""", 
                  (f"%{query}%", f"%{query}%"))
    
    results = c.fetchall()
    conn.close()
    
    toko_list = []
    for result in results:
        toko_list.append({
            'id': result[0],
            'kode': result[1],
            'nama': result[2]
        })
    
    return {"results": toko_list}

# Delete user link
@app.route("/master/user_link/delete/<int:link_id>", methods=["POST"])
@role_required(["superadmin"])
def delete_user_link(link_id):
    try:
        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute("DELETE FROM user_link WHERE id=?", (link_id,))
        conn.commit()
        conn.close()
        flash("✅ Link user berhasil dihapus!")
    except Exception as e:
        flash(f"❌ Error: {str(e)}")
    return redirect("/master/user_link")

# Template download routes
@app.route("/downloads/template_barang.xlsx")
@role_required(["superadmin"])
def download_template_barang():
    import io
    from openpyxl import Workbook
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Template Barang"
    
    # Header
    ws['A1'] = "kode_barang"
    ws['B1'] = "nama_barang"
    ws['C1'] = "harga_dasar"
    
    # Example data
    ws['A2'] = "KB001"
    ws['B2'] = "Contoh Barang 1"
    ws['C2'] = 10000
    
    ws['A3'] = "KB002"
    ws['B3'] = "Contoh Barang 2"
    ws['C3'] = 15000
    
    # Save to memory
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    return send_file(output, 
                     as_attachment=True,
                     download_name="template_barang.xlsx",
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

@app.route("/downloads/template_toko.xlsx")
@role_required(["superadmin"])
def download_template_toko():
    import io
    from openpyxl import Workbook
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Template Toko"
    
    # Header
    ws['A1'] = "kode_toko"
    ws['B1'] = "nama_toko"
    ws['C1'] = "alamat"
    
    # Example data
    ws['A2'] = "TK001"
    ws['B2'] = "Contoh Toko 1"
    ws['C2'] = "Jl. Contoh No. 1"
    
    ws['A3'] = "TK002"
    ws['B3'] = "Contoh Toko 2"
    ws['C3'] = "Jl. Contoh No. 2"
    
    # Save to memory
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    return send_file(output, 
                     as_attachment=True,
                     download_name="template_toko.xlsx",
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
