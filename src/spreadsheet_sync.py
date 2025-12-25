import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime
import os
import json

# Spreadsheet ID dari URL: https://docs.google.com/spreadsheets/d/1qOU9DRBPPP2oOka4S9Z9ZJPKM8P4Y-KdYFUm7j5qHDE/edit
SPREADSHEET_ID = "1qOU9DRBPPP2oOka4S9Z9ZJPKM8P4Y-KdYFUm7j5qHDE"

# Scope yang diperlukan
SCOPES = [
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/drive'
]

def get_gspread_client():
    """Mendapatkan client gspread dengan credentials"""
    try:
        # Coba load dari environment variable (untuk hosting)
        creds_json = os.getenv('GOOGLE_CREDENTIALS')
        if creds_json:
            creds_dict = json.loads(creds_json)
            creds = Credentials.from_service_account_info(creds_dict, scopes=SCOPES)
        else:
            # Load dari file credentials.json (untuk local)
            creds = Credentials.from_service_account_file('credentials.json', scopes=SCOPES)
        
        client = gspread.authorize(creds)
        return client
    except Exception as e:
        print(f"Error connecting to Google Sheets: {e}")
        return None

def sync_transaksi(tipe, jumlah, kategori, catatan, tanggal):
    """Sync satu transaksi ke sheet 'Transaksi'"""
    try:
        client = get_gspread_client()
        if not client:
            return False
        
        spreadsheet = client.open_by_key(SPREADSHEET_ID)
        
        # Coba buka sheet Transaksi, jika tidak ada buat baru
        try:
            sheet = spreadsheet.worksheet("Transaksi")
        except:
            sheet = spreadsheet.add_worksheet(title="Transaksi", rows=1000, cols=6)
            # Tambah header
            sheet.update('A1:F1', [['Tanggal', 'Waktu', 'Tipe', 'Kategori', 'Jumlah', 'Catatan']])
            sheet.format('A1:F1', {'textFormat': {'bold': True}})
        
        # Parse tanggal dan waktu
        if ' ' in tanggal:
            date_part, time_part = tanggal.split(' ')
        else:
            date_part = tanggal
            time_part = ""
        
        # Tambah row baru
        new_row = [date_part, time_part, tipe, kategori, jumlah, catatan]
        sheet.append_row(new_row)
        
        return True
    except Exception as e:
        print(f"Error syncing transaksi: {e}")
        return False

def sync_saldo(saldo, saldo_tabungan, target_tabungan):
    """Sync saldo ke sheet 'Saldo'"""
    try:
        client = get_gspread_client()
        if not client:
            return False
        
        spreadsheet = client.open_by_key(SPREADSHEET_ID)
        
        # Coba buka sheet Saldo, jika tidak ada buat baru
        try:
            sheet = spreadsheet.worksheet("Saldo")
        except:
            sheet = spreadsheet.add_worksheet(title="Saldo", rows=10, cols=3)
            sheet.update('A1:C1', [['Saldo', 'Tabungan', 'Target']])
            sheet.format('A1:C1', {'textFormat': {'bold': True}})
        
        # Update row 2 dengan data terbaru
        sheet.update('A2:C2', [[saldo, saldo_tabungan, target_tabungan]])
        
        # Tambah timestamp
        sheet.update('D1', [['Last Updated']])
        sheet.update('D2', [[datetime.now().strftime("%Y-%m-%d %H:%M:%S")]])
        
        return True
    except Exception as e:
        print(f"Error syncing saldo: {e}")
        return False

def sync_water_log(jumlah_ml, tanggal):
    """Sync log minum air ke sheet 'Minum Air'"""
    try:
        client = get_gspread_client()
        if not client:
            return False
        
        spreadsheet = client.open_by_key(SPREADSHEET_ID)
        
        # Coba buka sheet Minum Air, jika tidak ada buat baru
        try:
            sheet = spreadsheet.worksheet("Minum Air")
        except:
            sheet = spreadsheet.add_worksheet(title="Minum Air", rows=1000, cols=3)
            sheet.update('A1:C1', [['Tanggal', 'Waktu', 'Jumlah (ml)']])
            sheet.format('A1:C1', {'textFormat': {'bold': True}})
        
        # Tambah row baru
        waktu = datetime.now().strftime("%H:%M")
        new_row = [tanggal, waktu, jumlah_ml]
        sheet.append_row(new_row)
        
        return True
    except Exception as e:
        print(f"Error syncing water log: {e}")
        return False

def test_connection():
    """Test koneksi ke Google Spreadsheet"""
    try:
        client = get_gspread_client()
        if not client:
            return False, "Gagal membuat client"
        
        spreadsheet = client.open_by_key(SPREADSHEET_ID)
        return True, f"Berhasil terhubung ke: {spreadsheet.title}"
    except Exception as e:
        return False, str(e)
