import sqlite3
from datetime import datetime
from collections import defaultdict

DB_PATH = "database/finance.db"

# Flag untuk enable/disable spreadsheet sync
SYNC_ENABLED = True

def _sync_to_spreadsheet(func_name, *args):
    """Helper untuk sync ke spreadsheet tanpa blocking"""
    if not SYNC_ENABLED:
        return
    try:
        from src import spreadsheet_sync
        if func_name == "transaksi":
            spreadsheet_sync.sync_transaksi(*args)
        elif func_name == "saldo":
            spreadsheet_sync.sync_saldo(*args)
        elif func_name == "water":
            spreadsheet_sync.sync_water_log(*args)
    except Exception as e:
        print(f"Spreadsheet sync error (non-blocking): {e}")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Tabel Saldo & Tabungan
    cursor.execute('''CREATE TABLE IF NOT EXISTS user_finance (
                        id INTEGER PRIMARY KEY,
                        saldo REAL DEFAULT 0,
                        saldo_tabungan REAL DEFAULT 0,
                        target_tabungan REAL DEFAULT 0,
                        deadline_tabungan TEXT)''')
    
    # Cek apakah kolom saldo_tabungan sudah ada, jika belum tambahkan
    cursor.execute("PRAGMA table_info(user_finance)")
    columns = [col[1] for col in cursor.fetchall()]
    if 'saldo_tabungan' not in columns:
        cursor.execute("ALTER TABLE user_finance ADD COLUMN saldo_tabungan REAL DEFAULT 0")
    
    # Inisialisasi data awal jika kosong
    cursor.execute("SELECT COUNT(*) FROM user_finance")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO user_finance (id, saldo, saldo_tabungan) VALUES (1, 0, 0)")

    # Tabel Transaksi (Belanja/Tambah Saldo)
    cursor.execute('''CREATE TABLE IF NOT EXISTS transactions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        tipe TEXT,
                        jumlah REAL,
                        kategori TEXT,
                        catatan TEXT,
                        tanggal TEXT)''')

    # Tabel Log Minum Air
    cursor.execute('''CREATE TABLE IF NOT EXISTS water_log (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        jumlah_ml INTEGER,
                        tanggal TEXT)''')
    
    conn.commit()
    conn.close()

def get_finance_data():
    """Return (saldo, saldo_tabungan, target_tabungan, deadline_tabungan)"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT saldo, saldo_tabungan, target_tabungan, deadline_tabungan FROM user_finance WHERE id = 1")
    data = cursor.fetchone()
    conn.close()
    # Handle legacy data tanpa saldo_tabungan
    if data is None:
        return (0, 0, 0, None)
    if len(data) == 3:  # Legacy: (saldo, target, deadline)
        return (data[0], 0, data[1], data[2])
    return data  # (saldo, saldo_tabungan, target, deadline)

def update_saldo(nambah_jumlah, kategori="Manual Update", catatan=""):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("UPDATE user_finance SET saldo = saldo + ? WHERE id = 1", (nambah_jumlah,))
    
    # Catat ke transaksi
    tipe = "Masuk" if nambah_jumlah > 0 else "Keluar"
    tanggal = datetime.now().strftime("%Y-%m-%d %H:%M")
    cursor.execute("INSERT INTO transactions (tipe, jumlah, kategori, catatan, tanggal) VALUES (?, ?, ?, ?, ?)",
                   (tipe, abs(nambah_jumlah), kategori, catatan, tanggal))
    
    conn.commit()
    conn.close()
    
    # Sync ke Spreadsheet
    _sync_to_spreadsheet("transaksi", tipe, abs(nambah_jumlah), kategori, catatan, tanggal)
    data = get_finance_data()
    _sync_to_spreadsheet("saldo", data[0], data[1], data[2])

def set_saldo_langsung(jumlah_baru):
    """Set saldo ke nilai tertentu (reset)"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("UPDATE user_finance SET saldo = ? WHERE id = 1", (jumlah_baru,))
    
    # Catat ke transaksi
    tanggal = datetime.now().strftime("%Y-%m-%d %H:%M")
    cursor.execute("INSERT INTO transactions (tipe, jumlah, kategori, catatan, tanggal) VALUES (?, ?, ?, ?, ?)",
                   ("Set Saldo", jumlah_baru, "Manual Set", "Saldo di-reset", tanggal))
    
    conn.commit()
    conn.close()
    
    # Sync ke Spreadsheet
    _sync_to_spreadsheet("transaksi", "Set Saldo", jumlah_baru, "Manual Set", "Saldo di-reset", tanggal)
    data = get_finance_data()
    _sync_to_spreadsheet("saldo", data[0], data[1], data[2])

def tabung(jumlah):
    """Menabung - kurangi saldo, tambah saldo_tabungan"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Cek saldo cukup
    cursor.execute("SELECT saldo FROM user_finance WHERE id = 1")
    saldo_sekarang = cursor.fetchone()[0]
    
    if saldo_sekarang < jumlah:
        conn.close()
        return False, saldo_sekarang
    
    # Kurangi saldo, tambah tabungan
    cursor.execute("UPDATE user_finance SET saldo = saldo - ?, saldo_tabungan = saldo_tabungan + ? WHERE id = 1", 
                   (jumlah, jumlah))
    
    # Catat ke transaksi
    tanggal = datetime.now().strftime("%Y-%m-%d %H:%M")
    cursor.execute("INSERT INTO transactions (tipe, jumlah, kategori, catatan, tanggal) VALUES (?, ?, ?, ?, ?)",
                   ("Tabungan", jumlah, "Tabungan", "Menabung", tanggal))
    
    conn.commit()
    conn.close()
    
    # Sync ke Spreadsheet
    _sync_to_spreadsheet("transaksi", "Tabungan", jumlah, "Tabungan", "Menabung", tanggal)
    data = get_finance_data()
    _sync_to_spreadsheet("saldo", data[0], data[1], data[2])
    
    return True, saldo_sekarang - jumlah

def set_target_tabungan(target, deadline_str):
    """Set target dan deadline tabungan"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("UPDATE user_finance SET target_tabungan = ?, deadline_tabungan = ? WHERE id = 1", 
                   (target, deadline_str))
    conn.commit()
    conn.close()
    
    # Sync ke Spreadsheet
    data = get_finance_data()
    _sync_to_spreadsheet("saldo", data[0], data[1], data[2])

def reset_all():
    """Reset semua data: saldo, tabungan, transaksi, dan water log"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Reset user_finance
    cursor.execute("UPDATE user_finance SET saldo = 0, saldo_tabungan = 0, target_tabungan = 0, deadline_tabungan = NULL WHERE id = 1")
    
    # Hapus semua transaksi
    cursor.execute("DELETE FROM transactions")
    
    # Hapus semua water log
    cursor.execute("DELETE FROM water_log")
    
    conn.commit()
    conn.close()
    
    # Sync ke Spreadsheet
    _sync_to_spreadsheet("saldo", 0, 0, 0)

def get_all_transactions():
    """Ambil semua transaksi, diurutkan dari yang terbaru"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT tipe, jumlah, kategori, catatan, tanggal FROM transactions ORDER BY tanggal DESC, id DESC")
    transactions = cursor.fetchall()
    conn.close()
    return transactions

def get_rekap_by_date():
    """Ambil rekap transaksi dikelompokkan per hari"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT tipe, jumlah, kategori, catatan, tanggal 
        FROM transactions 
        ORDER BY tanggal DESC, id DESC
    """)
    transactions = cursor.fetchall()
    conn.close()
    
    # Kelompokkan per tanggal
    grouped = defaultdict(list)
    for trx in transactions:
        tipe, jumlah, kategori, catatan, tanggal = trx
        # Ambil tanggal saja (YYYY-MM-DD)
        date_only = tanggal.split()[0] if tanggal else "Unknown"
        time_only = tanggal.split()[1] if tanggal and len(tanggal.split()) > 1 else ""
        grouped[date_only].append({
            'tipe': tipe,
            'jumlah': jumlah,
            'kategori': kategori,
            'catatan': catatan,
            'waktu': time_only
        })
    
    return dict(grouped)

def get_summary_stats():
    """Dapatkan statistik ringkasan"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Total pemasukan
    cursor.execute("SELECT SUM(jumlah) FROM transactions WHERE tipe = 'Masuk'")
    total_masuk = cursor.fetchone()[0] or 0
    
    # Total pengeluaran
    cursor.execute("SELECT SUM(jumlah) FROM transactions WHERE tipe = 'Keluar'")
    total_keluar = cursor.fetchone()[0] or 0
    
    # Total tabungan yang sudah dimasukkan
    cursor.execute("SELECT SUM(jumlah) FROM transactions WHERE tipe = 'Tabungan'")
    total_ditabung = cursor.fetchone()[0] or 0
    
    # Jumlah transaksi
    cursor.execute("SELECT COUNT(*) FROM transactions")
    jumlah_transaksi = cursor.fetchone()[0] or 0
    
    # Pengeluaran per kategori
    cursor.execute("""
        SELECT kategori, SUM(jumlah) 
        FROM transactions 
        WHERE tipe = 'Keluar' 
        GROUP BY kategori 
        ORDER BY SUM(jumlah) DESC
    """)
    per_kategori = cursor.fetchall()
    
    conn.close()
    
    return {
        'total_masuk': total_masuk,
        'total_keluar': total_keluar,
        'total_ditabung': total_ditabung,
        'jumlah_transaksi': jumlah_transaksi,
        'per_kategori': per_kategori
    }

def add_water(ml):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    today = datetime.now().strftime("%Y-%m-%d")
    cursor.execute("INSERT INTO water_log (jumlah_ml, tanggal) VALUES (?, ?)", (ml, today))
    conn.commit()
    conn.close()
    
    # Sync ke Spreadsheet
    _sync_to_spreadsheet("water", ml, today)

def get_water_today():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    today = datetime.now().strftime("%Y-%m-%d")
    cursor.execute("SELECT SUM(jumlah_ml) FROM water_log WHERE tanggal = ?", (today,))
    total = cursor.fetchone()[0]
    conn.close()
    return total if total else 0