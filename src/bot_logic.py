from telegram import Update, ReplyKeyboardMarkup, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from src import db_manager
from datetime import datetime

# Daftar kategori pengeluaran yang tersedia
KATEGORI_LIST = ["Makanan", "Transportasi", "Belanja", "Hiburan", "Tagihan", "Kesehatan", "Lainnya"]

# Keyboard yang akan muncul setelah setiap perintah
REPLY_KEYBOARD = ReplyKeyboardMarkup(
    [['Saldo', 'Minum air'], ['Tambah', 'Pakai'], ['Tabung', 'Rekap'], ['Reset']],
    one_time_keyboard=False, 
    resize_keyboard=True
)

def format_tanggal_indo(tanggal_str):
    """Convert YYYY-MM-DD to format Indonesia"""
    try:
        dt = datetime.strptime(tanggal_str, "%Y-%m-%d")
        hari = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
        bulan = ["", "Januari", "Februari", "Maret", "April", "Mei", "Juni", 
                 "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
        return f"{hari[dt.weekday()]}, {dt.day} {bulan[dt.month]} {dt.year}"
    except:
        return tanggal_str

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"Halo Rizal! Bot Budgeting & Water Tracker siap membantu.\n\n"
        "📌 *Cara pakai:*\n"
        "• `Saldo` - Cek saldo & tabungan\n"
        "• `Tambah 50000` - Tambah saldo\n"
        "• `Pakai 20000 Makanan Bakso` - Gunakan saldo\n"
        "• `Tabung 100000` - Menabung\n"
        "• `Rekap` - Lihat struk transaksi\n"
        "• `Reset` - Reset semua data\n"
        "• `Minum air` - Catat minum 300ml\n\n"
        f"📂 *Kategori:* {', '.join(KATEGORI_LIST)}\n\n"
        "💡 Klik tombol di bawah untuk mulai!\n"
        "⏰ Reminder minum setiap 1 jam!",
        reply_markup=REPLY_KEYBOARD,
        parse_mode='Markdown'
    )

async def cek_saldo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = db_manager.get_finance_data()
    saldo, saldo_tabungan, target, deadline = data
    
    msg = f"💰 *Saldo Saat Ini:* Rp{saldo:,.0f}\n"
    msg += f"🏦 *Saldo Tabungan:* Rp{saldo_tabungan:,.0f}\n"
    
    if target > 0:
        progress = (saldo_tabungan / target) * 100 if target > 0 else 0
        msg += f"\n🎯 *Target Tabungan:* Rp{target:,.0f}\n"
        msg += f"📊 *Progress:* {progress:.1f}%\n"
        msg += f"📅 *Deadline:* {deadline}"
    
    # Cek progress minum hari ini
    water_today = db_manager.get_water_today()
    msg += f"\n\n💧 *Minum hari ini:* {water_today}ml / 2000ml"
    
    await update.message.reply_text(msg, parse_mode='Markdown', reply_markup=REPLY_KEYBOARD)

async def tambah_saldo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        jumlah = float(context.args[0])
        db_manager.update_saldo(jumlah)
        saldo_baru = db_manager.get_finance_data()[0]
        await update.message.reply_text(
            f"✅ Saldo berhasil ditambah: Rp{jumlah:,.0f}\n💰 Saldo sekarang: Rp{saldo_baru:,.0f}",
            reply_markup=REPLY_KEYBOARD
        )
    except:
        await update.message.reply_text(
            "Format salah. Contoh: `Tambah 50000`", 
            parse_mode='Markdown',
            reply_markup=REPLY_KEYBOARD
        )

async def set_saldo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Set saldo langsung ke nilai tertentu (reset)"""
    try:
        jumlah_baru = float(context.args[0])
        db_manager.set_saldo_langsung(jumlah_baru)
        await update.message.reply_text(
            f"✅ Saldo berhasil di-set ke: Rp{jumlah_baru:,.0f}",
            reply_markup=REPLY_KEYBOARD
        )
    except:
        await update.message.reply_text(
            "Format salah. Contoh: `Set Saldo 500000`", 
            parse_mode='Markdown',
            reply_markup=REPLY_KEYBOARD
        )

async def pakai_saldo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Gunakan saldo dengan kategori. Format: /pakai [jumlah] [kategori] [catatan]"""
    try:
        jumlah = float(context.args[0])
        kategori = context.args[1] if len(context.args) > 1 else "Lainnya"
        catatan = " ".join(context.args[2:]) if len(context.args) > 2 else "-"
        
        # Validasi kategori
        if kategori not in KATEGORI_LIST:
            await update.message.reply_text(
                f"⚠️ Kategori '{kategori}' tidak valid.\n"
                f"📂 Pilihan kategori: {', '.join(KATEGORI_LIST)}",
                parse_mode='Markdown',
                reply_markup=REPLY_KEYBOARD
            )
            return
        
        db_manager.update_saldo(-jumlah, kategori, catatan)
        saldo_baru = db_manager.get_finance_data()[0]
        await update.message.reply_text(
            f"💸 Tercatat pengeluaran:\n"
            f"• Kategori: {kategori}\n"
            f"• Jumlah: Rp{jumlah:,.0f}\n"
            f"• Catatan: {catatan}\n"
            f"💰 Sisa saldo: Rp{saldo_baru:,.0f}",
            reply_markup=REPLY_KEYBOARD
        )
    except:
        await update.message.reply_text(
            f"Format: `Pakai [jumlah] [kategori] [catatan]`\n"
            f"Contoh: `Pakai 20000 Makanan Bakso`\n\n"
            f"📂 Kategori: {', '.join(KATEGORI_LIST)}", 
            parse_mode='Markdown',
            reply_markup=REPLY_KEYBOARD
        )

async def set_tabungan_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Menabung - kurangi saldo, tambah tabungan"""
    try:
        jumlah = float(context.args[0])
        
        success, saldo_tersisa = db_manager.tabung(jumlah)
        
        if success:
            data = db_manager.get_finance_data()
            await update.message.reply_text(
                f"🏦 *Berhasil menabung!*\n\n"
                f"💵 Jumlah ditabung: Rp{jumlah:,.0f}\n"
                f"💰 Sisa saldo: Rp{data[0]:,.0f}\n"
                f"🏦 Total tabungan: Rp{data[1]:,.0f}",
                parse_mode='Markdown',
                reply_markup=REPLY_KEYBOARD
            )
        else:
            await update.message.reply_text(
                f"⚠️ *Saldo tidak cukup!*\n\n"
                f"💰 Saldo kamu: Rp{saldo_tersisa:,.0f}\n"
                f"💵 Mau tabung: Rp{jumlah:,.0f}",
                parse_mode='Markdown',
                reply_markup=REPLY_KEYBOARD
            )
    except:
        await update.message.reply_text(
            "🏦 *Menabung*\n\nFormat: `Tabung [jumlah]`\n"
            "Contoh: `Tabung 100000`\n\n"
            "_Saldo akan berkurang, tabungan bertambah_",
            parse_mode='Markdown',
            reply_markup=REPLY_KEYBOARD
        )

async def show_rekap(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Tampilkan rekap transaksi seperti struk"""
    rekap = db_manager.get_rekap_by_date()
    stats = db_manager.get_summary_stats()
    data = db_manager.get_finance_data()
    
    if not rekap:
        await update.message.reply_text(
            "📋 *Belum ada transaksi*\n\nMulai dengan menambah saldo!",
            parse_mode='Markdown',
            reply_markup=REPLY_KEYBOARD
        )
        return
    
    # Header struk
    msg = "```\n"
    msg += "╔══════════════════════════════╗\n"
    msg += "║    🧾 REKAP KEUANGAN RIZAL   ║\n"
    msg += "║    Budget & Water Tracker    ║\n"
    msg += "╠══════════════════════════════╣\n"
    msg += f"║ 💰 Saldo    : Rp{data[0]:>12,.0f} ║\n"
    msg += f"║ 🏦 Tabungan : Rp{data[1]:>12,.0f} ║\n"
    msg += "╠══════════════════════════════╣\n"
    msg += "║         📊 STATISTIK         ║\n"
    msg += "╠══════════════════════════════╣\n"
    msg += f"║ ➕ Total Masuk  : Rp{stats['total_masuk']:>8,.0f} ║\n"
    msg += f"║ ➖ Total Keluar : Rp{stats['total_keluar']:>8,.0f} ║\n"
    msg += f"║ 🏦 Total Tabung : Rp{stats['total_ditabung']:>8,.0f} ║\n"
    msg += f"║ 📝 Jml Transaksi: {stats['jumlah_transaksi']:>10} ║\n"
    msg += "╚══════════════════════════════╝\n"
    msg += "```\n"
    
    await update.message.reply_text(msg, parse_mode='Markdown', reply_markup=REPLY_KEYBOARD)
    
    # Detail per hari (max 5 hari terakhir)
    count = 0
    for tanggal, transactions in rekap.items():
        if count >= 5:
            break
        
        tanggal_indo = format_tanggal_indo(tanggal)
        
        detail = f"```\n"
        detail += f"┌─────────────────────────────┐\n"
        detail += f"│ 📅 {tanggal_indo[:25]:<24} │\n"
        detail += f"├─────────────────────────────┤\n"
        
        total_hari_masuk = 0
        total_hari_keluar = 0
        
        for trx in transactions:
            icon = "➕" if trx['tipe'] == 'Masuk' else "➖" if trx['tipe'] == 'Keluar' else "🏦"
            
            if trx['tipe'] == 'Masuk':
                total_hari_masuk += trx['jumlah']
            elif trx['tipe'] == 'Keluar':
                total_hari_keluar += trx['jumlah']
            
            # Format waktu
            waktu = trx['waktu'] if trx['waktu'] else ""
            
            detail += f"│ {icon} {waktu} {trx['kategori'][:10]:<10}     │\n"
            detail += f"│    Rp{trx['jumlah']:>10,.0f}            │\n"
            if trx['catatan'] and trx['catatan'] != '-':
                detail += f"│    📝 {trx['catatan'][:20]:<20} │\n"
        
        detail += f"├─────────────────────────────┤\n"
        detail += f"│ Total: +{total_hari_masuk:,.0f} -{total_hari_keluar:,.0f}  │\n"
        detail += f"└─────────────────────────────┘\n"
        detail += "```"
        
        await update.message.reply_text(detail, parse_mode='Markdown')
        count += 1
    
    if len(rekap) > 5:
        await update.message.reply_text(
            f"_...dan {len(rekap) - 5} hari lainnya_",
            parse_mode='Markdown',
            reply_markup=REPLY_KEYBOARD
        )

async def show_reset_confirmation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Tampilkan konfirmasi reset"""
    keyboard = [
        [
            InlineKeyboardButton("✅ Ya, Reset Semua", callback_data='confirm_reset'),
            InlineKeyboardButton("❌ Batal", callback_data='cancel_reset')
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    data = db_manager.get_finance_data()
    stats = db_manager.get_summary_stats()
    
    await update.message.reply_text(
        f"⚠️ *PERINGATAN RESET*\n\n"
        f"Anda akan menghapus SEMUA data:\n"
        f"• 💰 Saldo: Rp{data[0]:,.0f}\n"
        f"• 🏦 Tabungan: Rp{data[1]:,.0f}\n"
        f"• 📝 {stats['jumlah_transaksi']} transaksi\n"
        f"• 💧 Log minum air\n\n"
        f"*Data yang dihapus TIDAK BISA dikembalikan!*\n\n"
        f"Apakah Anda yakin?",
        parse_mode='Markdown',
        reply_markup=reply_markup
    )

async def handle_reset_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle callback dari tombol konfirmasi reset"""
    query = update.callback_query
    await query.answer()
    
    if query.data == 'confirm_reset':
        db_manager.reset_all()
        await query.edit_message_text(
            "✅ *Reset Berhasil!*\n\n"
            "Semua data telah dihapus:\n"
            "• Saldo: Rp0\n"
            "• Tabungan: Rp0\n"
            "• Semua transaksi dihapus\n"
            "• Log minum air dihapus\n\n"
            "Mulai dari awal dengan menambah saldo!",
            parse_mode='Markdown'
        )
    else:
        await query.edit_message_text(
            "❌ *Reset dibatalkan*\n\nData Anda tetap aman.",
            parse_mode='Markdown'
        )

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    text_lower = text.lower().strip()
    parts = text.split()
    
    # Reset
    if text_lower == "reset":
        await show_reset_confirmation(update, context)
        return
    
    # Rekap
    if text_lower == "rekap":
        await show_rekap(update, context)
        return
    
    # Minum air
    if "minum air" in text_lower or text_lower == "minum":
        db_manager.add_water(300)
        total = db_manager.get_water_today()
        if total < 2000:
            await update.message.reply_text(
                f"💧 Mantap! +300ml masuk.\nTotal hari ini: {total}ml / 2000ml.\n\n🎯 Yuk, {2000-total}ml lagi!",
                reply_markup=REPLY_KEYBOARD
            )
        else:
            await update.message.reply_text(
                f"🥳 Selamat Rizal! Target 2 liter tercapai. Total: {total}ml.",
                reply_markup=REPLY_KEYBOARD
            )
        return
    
    # Tambah saldo (contoh: "tambah 50000")
    if text_lower.startswith("tambah"):
        if len(parts) >= 2:
            try:
                jumlah = float(parts[1])
                db_manager.update_saldo(jumlah)
                saldo_baru = db_manager.get_finance_data()[0]
                await update.message.reply_text(
                    f"✅ Saldo berhasil ditambah: Rp{jumlah:,.0f}\n💰 Saldo sekarang: Rp{saldo_baru:,.0f}",
                    reply_markup=REPLY_KEYBOARD
                )
            except:
                await update.message.reply_text(
                    "Format salah. Contoh: `Tambah 50000`", 
                    parse_mode='Markdown',
                    reply_markup=REPLY_KEYBOARD
                )
        else:
            await update.message.reply_text(
                "💰 *Tambah Saldo*\n\nKetik jumlah yang ingin ditambah:\n`Tambah 50000`",
                parse_mode='Markdown',
                reply_markup=REPLY_KEYBOARD
            )
        return
    
    # Set saldo (contoh: "set saldo 500000" atau "setsaldo 500000")
    if text_lower.startswith("set saldo") or text_lower.startswith("setsaldo"):
        # Handle both "set saldo 500000" and "setsaldo 500000"
        if text_lower.startswith("set saldo"):
            value_parts = text.split()[2:]  # Skip "set" and "saldo"
        else:
            value_parts = text.split()[1:]  # Skip "setsaldo"
        
        if len(value_parts) >= 1:
            try:
                jumlah_baru = float(value_parts[0])
                db_manager.set_saldo_langsung(jumlah_baru)
                await update.message.reply_text(
                    f"✅ Saldo berhasil di-set ke: Rp{jumlah_baru:,.0f}",
                    reply_markup=REPLY_KEYBOARD
                )
            except:
                await update.message.reply_text(
                    "Format salah. Contoh: `Set Saldo 500000`", 
                    parse_mode='Markdown',
                    reply_markup=REPLY_KEYBOARD
                )
        else:
            await update.message.reply_text(
                "💰 *Set Saldo*\n\nKetik jumlah saldo baru:\n`Set Saldo 500000`",
                parse_mode='Markdown',
                reply_markup=REPLY_KEYBOARD
            )
        return
    
    # Pakai saldo (contoh: "pakai 20000 Makanan Nasi goreng")
    if text_lower.startswith("pakai"):
        if len(parts) >= 2:
            try:
                jumlah = float(parts[1])
                kategori = parts[2] if len(parts) > 2 else "Lainnya"
                catatan = " ".join(parts[3:]) if len(parts) > 3 else "-"
                
                if kategori not in KATEGORI_LIST:
                    await update.message.reply_text(
                        f"⚠️ Kategori '{kategori}' tidak valid.\n"
                        f"📂 Pilihan kategori: {', '.join(KATEGORI_LIST)}",
                        parse_mode='Markdown',
                        reply_markup=REPLY_KEYBOARD
                    )
                    return
                
                db_manager.update_saldo(-jumlah, kategori, catatan)
                saldo_baru = db_manager.get_finance_data()[0]
                await update.message.reply_text(
                    f"💸 Tercatat pengeluaran:\n"
                    f"• Kategori: {kategori}\n"
                    f"• Jumlah: Rp{jumlah:,.0f}\n"
                    f"• Catatan: {catatan}\n"
                    f"💰 Sisa saldo: Rp{saldo_baru:,.0f}",
                    reply_markup=REPLY_KEYBOARD
                )
            except:
                await update.message.reply_text(
                    f"Format: `Pakai [jumlah] [kategori] [catatan]`\n"
                    f"Contoh: `Pakai 20000 Makanan Bakso`\n\n"
                    f"📂 Kategori: {', '.join(KATEGORI_LIST)}", 
                    parse_mode='Markdown',
                    reply_markup=REPLY_KEYBOARD
                )
        else:
            await update.message.reply_text(
                f"💸 *Pakai Saldo*\n\nFormat: `Pakai [jumlah] [kategori] [catatan]`\n"
                f"Contoh: `Pakai 20000 Makanan Bakso`\n\n"
                f"📂 Kategori: {', '.join(KATEGORI_LIST)}",
                parse_mode='Markdown',
                reply_markup=REPLY_KEYBOARD
            )
        return
    
    # Tabung (contoh: "tabung 100000")
    if text_lower.startswith("tabung"):
        if len(parts) >= 2:
            try:
                jumlah = float(parts[1])
                
                success, saldo_tersisa = db_manager.tabung(jumlah)
                
                if success:
                    data = db_manager.get_finance_data()
                    await update.message.reply_text(
                        f"🏦 *Berhasil menabung!*\n\n"
                        f"💵 Jumlah ditabung: Rp{jumlah:,.0f}\n"
                        f"💰 Sisa saldo: Rp{data[0]:,.0f}\n"
                        f"🏦 Total tabungan: Rp{data[1]:,.0f}",
                        parse_mode='Markdown',
                        reply_markup=REPLY_KEYBOARD
                    )
                else:
                    await update.message.reply_text(
                        f"⚠️ *Saldo tidak cukup!*\n\n"
                        f"💰 Saldo kamu: Rp{saldo_tersisa:,.0f}\n"
                        f"💵 Mau tabung: Rp{jumlah:,.0f}",
                        parse_mode='Markdown',
                        reply_markup=REPLY_KEYBOARD
                    )
            except:
                await update.message.reply_text(
                    "🏦 *Menabung*\n\nFormat: `Tabung [jumlah]`\n"
                    "Contoh: `Tabung 100000`\n\n"
                    "_Saldo akan berkurang, tabungan bertambah_",
                    parse_mode='Markdown',
                    reply_markup=REPLY_KEYBOARD
                )
        else:
            await update.message.reply_text(
                "🏦 *Menabung*\n\nFormat: `Tabung [jumlah]`\n"
                "Contoh: `Tabung 100000`\n\n"
                "_Saldo akan berkurang, tabungan bertambah_",
                parse_mode='Markdown',
                reply_markup=REPLY_KEYBOARD
            )
        return
    
    # Cek saldo
    if text_lower == "saldo":
        data = db_manager.get_finance_data()
        saldo, saldo_tabungan, target, deadline = data
        
        msg = f"💰 *Saldo Saat Ini:* Rp{saldo:,.0f}\n"
        msg += f"🏦 *Saldo Tabungan:* Rp{saldo_tabungan:,.0f}\n"
        
        if target > 0:
            progress = (saldo_tabungan / target) * 100 if target > 0 else 0
            msg += f"\n🎯 *Target Tabungan:* Rp{target:,.0f}\n"
            msg += f"📊 *Progress:* {progress:.1f}%\n"
            msg += f"📅 *Deadline:* {deadline}"
        
        # Cek progress minum hari ini
        water_today = db_manager.get_water_today()
        msg += f"\n\n💧 *Minum hari ini:* {water_today}ml / 2000ml"
        
        await update.message.reply_text(msg, parse_mode='Markdown', reply_markup=REPLY_KEYBOARD)
        return