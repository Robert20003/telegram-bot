import sqlite3
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes, ChatMemberHandler

# ---------------------- تنظیمات ----------------------
TOKEN = "توکن_ربات_اینجا"
CHANNEL_ID = -1001234567890  # آیدی عددی کانال خصوصی

# ---------------------- دیتابیس ----------------------
conn = sqlite3.connect("referrals.db", check_same_thread=False)
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    invite_link TEXT
)
""")
cur.execute("""
CREATE TABLE IF NOT EXISTS referrals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    inviter_id INTEGER,
    new_user_id INTEGER
)
""")
conn.commit()

# ---------------------- دستورات ----------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    username = update.effective_user.username or update.effective_user.full_name

    cur.execute("SELECT invite_link FROM users WHERE user_id=?", (user_id,))
    row = cur.fetchone()

    if row is None:
        # ساخت لینک اختصاصی
        invite = await context.bot.create_chat_invite_link(
            chat_id=CHANNEL_ID,
            name=f"invite_{user_id}",
            creates_join_request=False
        )
        invite_link = invite.invite_link

        cur.execute("INSERT INTO users (user_id, username, invite_link) VALUES (?, ?, ?)",
                    (user_id, username, invite_link))
        conn.commit()
    else:
        invite_link = row[0]

    # دکمه‌ها
    buttons = [
        [InlineKeyboardButton("🔗 لینک اختصاصی من", callback_data="my_link")],
        [InlineKeyboardButton("📊 آمار دعوت های من", callback_data="my_stats")]
    ]
    keyboard = InlineKeyboardMarkup(buttons)

    await update.message.reply_text(
        f"سلام {username} 🌟\n"
        f"به ربات ناگراک لینک خوش اومدی 🙌\n"
        f"با لینک اختصاصی خودت دوستات رو دعوت کن و در قرعه کشی بعدی شرکت کن.",
        reply_markup=keyboard
    )

# ---------------------- مدیریت دکمه‌ها ----------------------
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id

    if query.data == "my_link":
        cur.execute("SELECT invite_link FROM users WHERE user_id=?", (user_id,))
        row = cur.fetchone()
        if row:
            await query.edit_message_text(f"🔗 لینک اختصاصی شما:\n{row[0]}")
        else:
            await query.edit_message_text("❌ شما هنوز لینک اختصاصی ندارید. /start را بزنید.")

    elif query.data == "my_stats":
        cur.execute("SELECT COUNT(*) FROM referrals WHERE inviter_id=?", (user_id,))
        count = cur.fetchone()[0]
        cur.execute("SELECT new_user_id FROM referrals WHERE inviter_id=?", (user_id,))
        users = cur.fetchall()
        text = f"📊 شما تا الان {count} نفر را دعوت کرده‌اید."
        if count > 0:
            text += "\n\nلیست افراد:\n"
            for u in users:
                text += f"- {u[0]}\n"
        await query.edit_message_text(text)

# ---------------------- ثبت دعوت‌ها ----------------------
async def new_member_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_member = update.chat_member
    if chat_member.new_chat_member.status == "member" and chat_member.invite_link:
        inviter_id = chat_member.invite_link.creator.id
        new_user_id = chat_member.new_chat_member.user.id

        cur.execute("INSERT INTO referrals (inviter_id, new_user_id) VALUES (?, ?)",
                    (inviter_id, new_user_id))
        conn.commit()

# ---------------------- اجرای ربات ----------------------
app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CallbackQueryHandler(button_handler))
app.add_handler(ChatMemberHandler(new_member_handler, ChatMemberHandler.CHAT_MEMBER))

print("ربات روشن شد...")
app.run_polling()
