# 📊 Sales App - Manajemen Data Penjualan & Pembelian

Aplikasi web sederhana berbasis **Flask** untuk mencatat data **pembelian** dan **penjualan** per toko & item, lengkap dengan fitur manajemen user dan dashboard ringkasan.

---

## 🚀 Fitur Utama
- Input data **pembelian** & **penjualan** (per toko & item).
- Kolom **diskon (%)** manual, qty dalam **pcs**.
- Catat jumlah **pengunjung** & **pembeli** per toko.
- Rekap **per salesman** (total penjualan, pengunjung, pembeli, rasio konversi).
- **Export data ke Excel** (bisa ditambah nanti).
- **Hak akses login:**
  - 👑 **Super Admin** → bisa kelola user & lihat semua data.
  - 🛒 **User Pembelian** → hanya bisa input data pembelian.
  - 💰 **User Penjualan** → hanya bisa input data penjualan.
  - 👀 **Viewer** → hanya bisa melihat & menarik data.
- Dashboard dengan **ringkasan umum** + tabel per salesman.
- Profil user (ganti password).
- Navbar navigasi cepat.

---

## 🛠️ Teknologi
- **Python 3**
- **Flask**
- **SQLite3** (database lokal)
- **Jinja2 Templates**

---

## 🔑 Akun Default
Setelah pertama kali dijalankan, otomatis dibuat akun:

- **Username:** `admin`  
- **Password:** `admin123`  
- **Role:** `superadmin`

---

## ▶️ Cara Menjalankan di Replit
1. Import repo ini ke **Replit**.
2. Jalankan Repl (`Run`).
3. Akses aplikasi via tab **Web Preview**.
4. Login dengan akun default.

---

## 📂 Struktur Project
```
sales_app/
│── app.py             # Main aplikasi Flask
│── database.db        # Database SQLite (otomatis dibuat)
│── templates/         # File HTML (Flask Jinja2)
│    ├── login.html
│    ├── dashboard.html
│    ├── navbar.html
│    ├── users.html
│    └── profile.html
```

---

## 📌 Rencana Pengembangan
- Export data ke **Excel/CSV** langsung dari dashboard.
- Tambah **Chart.js** untuk grafik penjualan.
- Upload gambar/foto struk (opsional).
- Role tambahan: supervisor per salesman.

---

✍️ Dibuat untuk membantu **salesman & admin** mengelola data penjualan & pembelian dengan mudah 🚀
