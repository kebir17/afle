import telebot
import requests
import time
import os
from threading import Thread
from flask import Flask

# --- Flask Server لضمان استمرارية البوت (Keep-Alive) ---
app = Flask('')

@app.route('/')
def home():
    return "Afled Checker is Running 24/7!"

def run_flask():
    # سيقوم الموقع بفتح منفذ (Port) لاستقبال الطلبات
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port)

def keep_alive():
    t = Thread(target=run_flask)
    t.daemon = True
    t.start()

# --- التنبيه الذاتي (Self-Ping) لمنع النوم ---
def self_ping(url):
    while True:
        try:
            # يرسل طلب لنفسه كل 10 دقائق
            requests.get(url)
            print("[*] Self-ping successful.")
        except:
            print("[!] Self-ping failed.")
        time.sleep(600) # 10 دقائق

# --- Configuration ---
TOKEN = '8559102518:AAEYfJDeUWUNaDXuJiFnykzsOeZZaUNq-Yg'
FIREBASE_URL = 'https://usernamw-cf5c5-default-rtdb.firebaseio.com/'
ADMIN_ID = 8515511895
ADMIN_USER = "@afled"

bot = telebot.TeleBot(TOKEN)

# --- Helper Functions ---
def is_subscribed(user_id):
    try:
        response = requests.get(f"{FIREBASE_URL}/users/{user_id}.json")
        return response.json() is True
    except:
        return False

def check_logic(username):
    username = username.replace('@', '').strip()
    url = f"https://t.me/{username}"
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
    try:
        response = requests.get(url, headers=headers, timeout=10)
        # منطق الفحص الدقيق لليوزرات المتاحة
        if "If you have Telegram, you can contact" in response.text or "Send Message" not in response.text:
            return True
        return False
    except:
        return False

# --- Bot Commands ---

@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.from_user.id
    if is_subscribed(user_id):
        welcome_msg = (
            f"Welcome back, {message.from_user.first_name}!\n\n"
            "🛡️ **Afled Checker is Active**\n\n"
            "Commands:\n"
            "• `/c username` - Check single user\n"
            "• `/e u1 u2 u3` - Check multiple users\n"
            "• `/d` - Send .txt file to check"
        )
        bot.reply_to(message, welcome_msg, parse_mode="Markdown")
    else:
        sub_msg = (
            "⚠️ **Access Denied**\n\n"
            "To use this bot, you need a subscription.\n"
            "💰 **Price:** 1$ / Monthly\n"
            f"👤 **Developer:** {ADMIN_USER}\n\n"
            f"Send your ID to activate: `{user_id}`"
        )
        bot.reply_to(message, sub_msg, parse_mode="Markdown")

@bot.message_handler(commands=['c'])
def check_single(message):
    if not is_subscribed(message.from_user.id): return
    args = message.text.split()
    if len(args) < 2: return bot.reply_to(message, "Usage: `/c username`", parse_mode="Markdown")
    
    target = args[1]
    msg = bot.reply_to(message, f"🔍 Checking @{target}...")
    
    if check_logic(target):
        bot.edit_message_text(f"✅ AVAILABLE: @{target}", msg.chat.id, msg.message_id)
    else:
        bot.edit_message_text(f"❌ TAKEN: @{target}", msg.chat.id, msg.message_id)

@bot.message_handler(commands=['e'])
def check_list(message):
    if not is_subscribed(message.from_user.id): return
    users = message.text.split()[1:]
    if not users: return bot.reply_to(message, "Usage: `/e user1 user2`", parse_mode="Markdown")
    
    status_msg = bot.reply_to(message, f"🔄 Checking {len(users)} users...")
    results = []
    for u in users:
        res = "✅" if check_logic(u) else "❌"
        results.append(f"{res} @{u}")
    
    bot.edit_message_text("\n".join(results), status_msg.chat.id, status_msg.message_id)

@bot.message_handler(commands=['d'])
def check_file_request(message):
    if not is_subscribed(message.from_user.id): return
    bot.reply_to(message, "📩 Please upload your `.txt` file now.")

@bot.message_handler(content_types=['document'])
def handle_document(message):
    if not is_subscribed(message.from_user.id): return
    if not message.document.file_name.endswith('.txt'): return
    
    file_info = bot.get_file(message.document.file_id)
    downloaded = bot.download_file(file_info.file_path)
    
    with open("check.txt", "wb") as f: f.write(downloaded)
    with open("check.txt", "r") as f:
        usernames = [line.strip().replace('@','') for line in f if line.strip()]
    
    bot.reply_to(message, f"🚀 Checking {len(usernames)} usernames...")
    available = [f"@{u}" for u in usernames if check_logic(u)]
    
    if available:
        with open("found.txt", "w") as f: f.write("\n".join(available))
        with open("found.txt", "rb") as f:
            bot.send_document(message.chat.id, f, caption=f"✅ Done! Found {len(available)} available.")
    else:
        bot.reply_to(message, "❌ No available usernames found.")

# --- Start the Engine ---
if __name__ == "__main__":
    keep_alive() # تشغيل سيرفر الويب
    
    # إذا كان لديك رابط من الاستضافة، ضعه هنا ليقوم البوت بتنبيه نفسه
    # Thread(target=self_ping, args=("https://your-app-name.onrender.com",)).start()
    
    print("Bot is starting...")
    bot.infinity_polling()
