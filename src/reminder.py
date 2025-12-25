from src import db_manager

async def check_water_reminder(context):
    # Ambil chat_id dari job data
    chat_id = context.job.data
    
    # Ambil data minum hari ini
    total = db_manager.get_water_today()
    
    if total < 2000:
        sisa = 2000 - total
        await context.bot.send_message(
            chat_id=chat_id,
            text=f"🥤 *Reminder Minum!*\n\nRizal, kamu baru minum {total}ml hari ini.\nMasih kurang *{sisa}ml* lagi untuk mencapai target 2 liter.\n\n💧 Yuk minum dulu! Ketik `Minum air` untuk mencatat.",
            parse_mode='Markdown'
        )