import os
import logging
from dotenv import load_dotenv
from telegram.ext import (
    ApplicationBuilder, 
    CommandHandler, 
    MessageHandler, 
    CallbackQueryHandler,
    filters, 
    ContextTypes
)

# Import modul internal kita
from src import db_manager, bot_logic
from src.reminder import check_water_reminder

# 1. Konfigurasi Logging (untuk memantau jika ada error di terminal)
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# 2. Load Token dari file .env
load_dotenv()
TOKEN = os.getenv("TELEGRAM_TOKEN")

# 3. Inisialisasi Folder & Database
if not os.path.exists('database'):
    os.makedirs('database')
db_manager.init_db()

# 4. Fungsi untuk memulai reminder secara otomatis saat user mengetik /start
async def start_with_reminder(update, context):
    # Jalankan fungsi start dari bot_logic
    await bot_logic.start(update, context)
    
    # Ambil chat_id untuk pengiriman pesan pengingat
    chat_id = update.effective_chat.id
    
    # Hapus job lama jika ada (agar tidak double)
    current_jobs = context.job_queue.get_jobs_by_name(str(chat_id))
    for job in current_jobs:
        job.schedule_removal()

    # Jadwalkan reminder setiap 1 jam (3600 detik) untuk minum air
    context.job_queue.run_repeating(
        check_water_reminder, 
        interval=3600,  # Setiap 1 jam
        first=1800,     # Dimulai 30 menit setelah bot aktif
        chat_id=chat_id, 
        name=str(chat_id),
        data=chat_id
    )

if __name__ == '__main__':
    # Membangun aplikasi Telegram
    application = ApplicationBuilder().token(TOKEN).build()
    
    # Menghubungkan perintah-perintah Telegram ke fungsi di bot_logic.py
    # Perintah Dasar
    application.add_handler(CommandHandler('start', start_with_reminder))
    
    # Perintah Keuangan
    application.add_handler(CommandHandler('saldo', bot_logic.cek_saldo))
    application.add_handler(CommandHandler('tambah', bot_logic.tambah_saldo))
    application.add_handler(CommandHandler('setsaldo', bot_logic.set_saldo))
    application.add_handler(CommandHandler('pakai', bot_logic.pakai_saldo))
    application.add_handler(CommandHandler('tabung', bot_logic.set_tabungan_handler))

    # Handler untuk pesan teks biasa (seperti "Minum air")
    # filters.TEXT & (~filters.COMMAND) artinya: semua teks tapi bukan perintah /
    application.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), bot_logic.handle_text))
    
    # Handler untuk callback query (tombol inline seperti konfirmasi reset)
    application.add_handler(CallbackQueryHandler(bot_logic.handle_reset_callback))

    print(" Bot Budgeting & Air Aktif ")
    print("Silakan buka Telegram dan tekan /start pada bot kamu.")
    
    # Mulai menjalankan bot
    application.run_polling()