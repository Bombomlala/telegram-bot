# main.py

import sqlite3
import telebot
from telebot import types
from datetime import datetime

# ================== CONFIG ==================
TOKEN = "8759374954:AAH67yIqMKxZ5IKkkFVW3MyHbSjMyUCm4YM"  # جایگزین با توکن ربات
ADMIN_ID = 637339452  # شناسه ادمین
CHANNEL_USERNAME = "@BuyGap_Center"  # کانال که کاربر باید عضو شود
bot = telebot.TeleBot(TOKEN)

# ================== DATABASE ==================
conn = sqlite3.connect("bot.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute('''CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    first_name TEXT,
    username TEXT,
    service TEXT,
    status TEXT,
    join_date TEXT,
    expire_date TEXT
)''')

cursor.execute('''CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    message TEXT,
    created_at TEXT,
    status TEXT
)''')

cursor.execute('''CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    service TEXT,
    photo_id TEXT,
    status TEXT,
    created_at TEXT
)''')
conn.commit()

# ================== KEYBOARDS ==================

def main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add("خرید اشتراک هوش مصنوعی")
    markup.add("سرویس‌های من")
    markup.row("پشتیبانی", "آموزش")
    return markup

def support_markup():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    markup.add("انصراف")
    return markup

def purchase_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    markup.add("ChatGPT", "Gemini")
    markup.add("انصراف")
    return markup

def admin_payment_markup(payment_id):
    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("✅ تایید", callback_data=f"approve_{payment_id}"),
        types.InlineKeyboardButton("❌ رد", callback_data=f"reject_{payment_id}")
    )
    return markup

# ================== START ==================

@bot.message_handler(commands=["start"])
def start(message):
    user_id = message.from_user.id
    first_name = message.from_user.first_name
    username = message.from_user.username

    # چک عضویت در کانال
    try:
        member = bot.get_chat_member(CHANNEL_USERNAME, user_id)
        if member.status in ['left', 'kicked']:
            markup = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
            markup.add("عضو شدم")
            bot.send_message(message.chat.id,
                             f"برای استفاده از ربات ابتدا در کانال {CHANNEL_USERNAME} عضو شوید و سپس روی 'عضو شدم' کلیک کنید.",
                             reply_markup=markup)
            return
    except:
        bot.send_message(message.chat.id,
                         f"برای استفاده از ربات ابتدا در کانال {CHANNEL_USERNAME} عضو شوید و سپس روی 'عضو شدم' کلیک کنید.")
        return

    # ذخیره کاربر در دیتابیس اگر جدید بود
    cursor.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
    if not cursor.fetchone():
        cursor.execute("INSERT INTO users (user_id, first_name, username, status, join_date) VALUES (?,?,?,?,?)",
                       (user_id, first_name, username, "inactive", datetime.now().strftime("%Y-%m-%d")))
        conn.commit()

    bot.send_message(message.chat.id, "به ربات خوش آمدید!", reply_markup=main_menu())

@bot.message_handler(func=lambda m: m.text == "عضو شدم")
def check_membership(message):
    start(message)

# ================== SUPPORT ==================

user_ticket_state = {}

@bot.message_handler(func=lambda m: m.text == "پشتیبانی")
def support_start(message):
    bot.send_message(message.chat.id, "نظر، انتقاد، پیشنهاد یا مشکل خود را ارسال کنید.", reply_markup=support_markup())
    user_ticket_state[message.from_user.id] = "waiting_message"

@bot.message_handler(func=lambda m: user_ticket_state.get(m.from_user.id) == "waiting_message")
def support_message(message):
    user_ticket_state.pop(message.from_user.id)
    user_id = message.from_user.id
    first_name = message.from_user.first_name
    username = message.from_user.username
    text = message.text
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute("INSERT INTO tickets (user_id, message, created_at, status) VALUES (?,?,?,?)",
                   (user_id, text, created_at, "new"))
    conn.commit()
    ticket_id = cursor.lastrowid

    bot.send_message(message.chat.id, "پیام شما با موفقیت ارسال شد!")

    ticket_msg = f"📩 تیکت جدید\n\n👤 نام: {first_name}\n🆔 ID: {user_id}\n📛 Username: @{username}\n🕒 زمان: {created_at}\n💬 پیام:\n{text}"
    bot.send_message(ADMIN_ID, ticket_msg)

# ================== PURCHASE ==================

user_purchase_state = {}

@bot.message_handler(func=lambda m: m.text == "خرید اشتراک هوش مصنوعی")
def purchase_start(message):
    bot.send_message(message.chat.id, "لطفا سرویس مورد نظر را انتخاب کنید:", reply_markup=purchase_menu())

@bot.message_handler(func=lambda m: m.text in ["ChatGPT", "Gemini"])
def purchase_select(message):
    user_purchase_state[message.from_user.id] = message.text
    bot.send_message(message.chat.id,
                     f"شما سرویس {message.text} را انتخاب کردید.\n\n💰 مبلغ: ...\nشماره کارت: 6037-xxxx-xxxx-xxxx\nپس از پرداخت تصویر فیش را ارسال کنید.")

@bot.message_handler(content_types=['photo'])
def receive_payment_photo(message):
    if message.from_user.id not in user_purchase_state:
        return
    service = user_purchase_state.pop(message.from_user.id)
    file_id = message.photo[-1].file_id
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("INSERT INTO payments (user_id, service, photo_id, status, created_at) VALUES (?,?,?,?,?)",
                   (message.from_user.id, service, file_id, "pending", created_at))
    conn.commit()
    payment_id = cursor.lastrowid
    bot.send_message(message.chat.id, "تصویر پرداخت شما ثبت شد. منتظر تایید ادمین باشید.")

    # ارسال به ادمین
    bot.send_photo(ADMIN_ID, file_id, caption=f"💳 درخواست خرید جدید\n👤 {message.from_user.first_name}\n🆔 {message.from_user.id}\n🛍 سرویس: {service}\n🕒 {created_at}",
                   reply_markup=admin_payment_markup(payment_id))

# ================== CALLBACK HANDLER ==================

@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    data = call.data
    if data.startswith("approve_") or data.startswith("reject_"):
        payment_id = int(data.split("_")[1])
        cursor.execute("SELECT user_id, service FROM payments WHERE id=?", (payment_id,))
        row = cursor.fetchone()
        if not row:
            bot.answer_callback_query(call.id, "خطا: پرداخت یافت نشد")
            return
        user_id, service = row
        if data.startswith("approve_"):
            cursor.execute("UPDATE payments SET status='approved' WHERE id=?", (payment_id,))
            cursor.execute("UPDATE users SET service=?, status='active', join_date=? WHERE user_id=?",
                           (service, datetime.now().strftime("%Y-%m-%d"), user_id))
            conn.commit()
            bot.send_message(user_id, f"✅ پرداخت شما تایید شد.\nاکانت {service} فعال گردید.")
            bot.answer_callback_query(call.id, "پرداخت تایید شد")
        else:
            cursor.execute("UPDATE payments SET status='rejected' WHERE id=?", (payment_id,))
            conn.commit()
            bot.send_message(user_id, "❌ پرداخت شما تایید نشد. لطفا با پشتیبانی تماس بگیرید.")
            bot.answer_callback_query(call.id, "پرداخت رد شد")

# ================== SERVICES ==================

@bot.message_handler(func=lambda m: m.text == "سرویس‌های من")
def services(message):
    cursor.execute("SELECT service, status, join_date FROM users WHERE user_id=?", (message.from_user.id,))
    row = cursor.fetchone()
    if not row:
        bot.send_message(message.chat.id, "شما هنوز هیچ سرویس فعالی ندارید.")
        return
    service, status, join_date = row
    expire_date = join_date  # می‌توانی منطق تاریخ
    # سرویس‌های من
    cursor.execute("SELECT service, status, join_date FROM users WHERE user_id=?", (message.from_user.id,))
    row = cursor.fetchone()
    if not row or row[0] is None:
        bot.send_message(message.chat.id, "شما هنوز هیچ سرویس فعالی ندارید.")
        return
    service, status, join_date = row
    expire_date = join_date  # می‌توانید تاریخ پایان را محاسبه کنید
    bot.send_message(
        message.chat.id,
        f"👤 نام: {message.from_user.first_name}\n"
        f"🆔 ID: {message.from_user.id}\n"
        f"📛 Username: @{message.from_user.username}\n"
        f"📦 سرویس فعال: {service}\n"
        f"📅 تاریخ شروع: {join_date}\n"
        f"⏳ تاریخ پایان: {expire_date}\n"
        f"📌 وضعیت: {status}"
    )

# ================== آموزش ==================

@bot.message_handler(func=lambda m: m.text == "آموزش")
def education(message):
    text = (
        "📚 آموزش ربات:\n\n"
        "1. برای خرید اشتراک، روی 'خرید اشتراک هوش مصنوعی' کلیک کنید.\n"
        "2. سرویس مورد نظر خود را انتخاب کنید و مبلغ را پرداخت کنید.\n"
        "3. تصویر فیش خود را ارسال کنید و منتظر تایید ادمین باشید.\n"
        "4. برای مشاهده سرویس‌های فعال خود روی 'سرویس‌های من' کلیک کنید.\n"
        "5. برای ارسال پیام به پشتیبانی روی 'پشتیبانی' کلیک کنید."
    )
    bot.send_message(message.chat.id, text)

# ================== ADMIN PANEL ==================

@bot.message_handler(func=lambda m: m.text == "پنل مدیریت")
def admin_panel(message):
    if message.from_user.id != ADMIN_ID:
        bot.send_message(message.chat.id, "❌ شما دسترسی به پنل مدیریت ندارید.")
        return
    cursor.execute("SELECT user_id, first_name, username, service, status FROM users")
    users = cursor.fetchall()
    text = "📊 لیست کاربران:\n\n"
    for u in users:
        text += f"👤 {u[1]} (@{u[2]})\n🆔 {u[0]}\nسرویس: {u[3]}\nوضعیت: {u[4]}\n\n"
    bot.send_message(message.chat.id, text)

# ================== MESSAGE HANDLER ==================

@bot.message_handler(func=lambda m: True)
def default_handler(message):
    bot.send_message(message.chat.id, "لطفا یکی از گزینه‌های منو را انتخاب کنید.", reply_markup=main_menu())

# ================== RUN BOT ==================

bot.infinity_polling()