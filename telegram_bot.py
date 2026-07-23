"""
Telegram Bot with Admin Panel (Add / Remove / Edit buttons) + Broadcast
-----------------------------------------------------------------------
User commands:
  /start   -> Welcome message with all buttons (dynamic); also records the user
  /help    -> Commands list

Admin commands (admin only):
  /buttons                       -> List all buttons (with numbers)
  /addbutton Text | https://link -> Add a new button
  /editbutton 2 | Text | link    -> Edit button number 2
  /removebutton 2                -> Remove button number 2
  /broadcast Your message        -> Send a message to ALL users who used the bot
  /stats                         -> Show how many users are stored

Requirements:
  pip install python-telegram-bot==21.6
"""

import asyncio
import json
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

# ==================== CONFIG ====================
# Token comes from an environment variable (set it in the Railway dashboard).
# For local testing you can put it inside the "" below.
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")

# Admin usernames (without @). You can pass them comma-separated in the env var,
# otherwise the default list below is used.
_admins_env = os.environ.get("ADMINS", "")
ADMINS = [a.strip() for a in _admins_env.split(",") if a.strip()] or ["BBFx_Ai"]

# Data files. When using a Railway Volume, set DATA_DIR=/data so the files
# survive redeploys (e.g. /data/buttons.json, /data/users.json).
DATA_DIR = os.environ.get("DATA_DIR", ".")
BUTTONS_FILE = os.path.join(DATA_DIR, "buttons.json")
USERS_FILE = os.path.join(DATA_DIR, "users.json")

# Main-menu default buttons (created the first time the bot runs)
DEFAULT_BUTTONS = [
    {"text": "📢 Join Our Group", "url": "https://t.me/BBFxAi_Community"},
    {"text": "👤 Contact Admin", "url": "https://t.me/BBFx_Ai"},
    {"text": "✅ Myfxbook Verified", "url": "https://www.myfxbook.com/members/BBFx_Ai/bbfxai-100-usd/12092687"},
    {"text": "🖥️ Best VPS", "url": "https://my.govpsfx.com/?ref=NDM0ODU6OkVO"},
]

# Brokers shown inside the "Best Broker" sub-menu
BROKERS = [
    {"text": "💹 Markets4you", "url": "https://www.markets4you.com/hi-en/?affid=ky6kt3m&rtkcid=6a57382eb20c04833712df14"},
    {"text": "💹 Vantage Markets", "url": "https://www.vantagemarkets.com/open-live-account/?affid=NzI2NjQ1Nw==&invitecode=bbfxai"},
    {"text": "💹 XS.com", "url": "https://my.xs.com/links/go/5382"},
]

# "Get Indicator Access" tab settings
INDICATOR_VANTAGE_LINK = os.environ.get("INDICATOR_VANTAGE_LINK", "https://vigco.co/la-com-inv/bbfxai")
INDICATOR_ADMIN_EMAIL = os.environ.get("INDICATOR_ADMIN_EMAIL", "kalpeshsinghal0055@gmail.com")

INDICATOR_MSG = (
    "📊 *Get FREE Indicator Access!*\n\n"
    "Unlock our premium *BBFx AI Indicator* for MT4 & MT5 — completely free.\n\n"
    "✅ *How to Get Access — 3 Simple Steps:*\n\n"
    "1️⃣ *Open a Vantage Account* 🏦\n"
    "Tap the button below and register your live trading account with Vantage.\n\n"
    "2️⃣ *Email the Admin* 📧\n"
    f"Send an email to: `{INDICATOR_ADMIN_EMAIL}`\n"
    "Include your *Vantage account number* and *registered name*.\n\n"
    "3️⃣ *Get Your Indicator* 🎉\n"
    "Our team verifies your account and sends you the indicator with full "
    "installation guide within 24 hours ✅\n\n"
    "⚠️ *Important:* You must open your account using our link below to qualify."
)
# ================================================


# ---------- Buttons load / save helpers ----------
def load_buttons():
    if not os.path.exists(BUTTONS_FILE):
        save_buttons(DEFAULT_BUTTONS)
        return list(DEFAULT_BUTTONS)
    try:
        with open(BUTTONS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return list(DEFAULT_BUTTONS)


def save_buttons(buttons):
    os.makedirs(os.path.dirname(BUTTONS_FILE) or ".", exist_ok=True)
    with open(BUTTONS_FILE, "w", encoding="utf-8") as f:
        json.dump(buttons, f, ensure_ascii=False, indent=2)


# ---------- Users load / save helpers ----------
def load_users():
    if not os.path.exists(USERS_FILE):
        return []
    try:
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return []


def save_users(users):
    os.makedirs(os.path.dirname(USERS_FILE) or ".", exist_ok=True)
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f)


def track_user(update: Update):
    """Record a user's chat id so we can broadcast to them later."""
    user = update.effective_user
    if user is None:
        return
    users = load_users()
    if user.id not in users:
        users.append(user.id)
        save_users(users)


def build_keyboard():
    """Main menu: dynamic URL buttons + Best Broker (sub-menu) + Help."""
    buttons = load_buttons()
    keyboard = [[InlineKeyboardButton(b["text"], url=b["url"])] for b in buttons]
    keyboard.append([InlineKeyboardButton("🏆 Best Broker", callback_data="brokers")])
    keyboard.append([InlineKeyboardButton("📊 Get Indicator Access", callback_data="indicator")])
    keyboard.append([InlineKeyboardButton("ℹ️ Help", callback_data="help")])
    return InlineKeyboardMarkup(keyboard)


def build_indicator_keyboard():
    """Sub-menu for the Get Indicator Access tab."""
    keyboard = [
        [InlineKeyboardButton("✅ Open Vantage Account →", url=INDICATOR_VANTAGE_LINK)],
        [InlineKeyboardButton("👤 Contact Admin", url="https://t.me/BBFx_Ai")],
        [InlineKeyboardButton("⬅️ Back", callback_data="main")],
    ]
    return InlineKeyboardMarkup(keyboard)


def build_broker_keyboard():
    """Sub-menu with each broker + a Back button."""
    keyboard = [[InlineKeyboardButton(b["text"], url=b["url"])] for b in BROKERS]
    keyboard.append([InlineKeyboardButton("⬅️ Back", callback_data="main")])
    return InlineKeyboardMarkup(keyboard)


def is_admin(update: Update) -> bool:
    user = update.effective_user
    return user is not None and (user.username in ADMINS)


# ---------- User commands ----------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_user(update)
    user = update.effective_user
    text = (
        f"👋 Welcome {user.first_name}!\n\n"
        "I'm here to help you. Please choose one of the "
        "options from the buttons below 👇"
    )
    await update.message.reply_text(text, reply_markup=build_keyboard())


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_user(update)
    text = (
        "🤖 *User Commands:*\n"
        "/start - Start the bot\n"
        "/help  - Show this message\n"
    )
    if is_admin(update):
        text += (
            "\n👑 *Admin Commands:*\n"
            "/buttons - View all buttons\n"
            "/addbutton Text | https://link - Add a new button\n"
            "/editbutton 2 | Text | link - Edit a button\n"
            "/removebutton 2 - Remove a button\n"
            "/broadcast Your message - Message all users\n"
            "/stats - Number of stored users\n"
        )
    await update.message.reply_text(text, parse_mode="Markdown")


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_user(update)
    query = update.callback_query
    await query.answer()

    if query.data == "brokers":
        await query.edit_message_text(
            "🏆 *Best Brokersb — choose one to open a live account 👇",
            parse_mode="Markdown",
            reply_markup=build_broker_keyboard(),
        )
    elif query.data == "indicator":
        await query.edit_message_text(
            INDICATOR_MSG,
            parse_mode="Markdown",
            reply_markup=build_indicator_keyboard(),
        )
    elif query.data == "main":
        await query.edit_message_text(
            "👇 Please choose one of the options below:",
            reply_markup=build_keyboard(),
        )
    elif query.data == "help":
        await query.message.reply_text(
            "/start - Start the bot\n/help - Show help"
        )


# ---------- Admin commands ----------
async def list_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return await update.message.reply_text("❌ This command is for admins only.")

    buttons = load_buttons()
    if not buttons:
        return await update.message.reply_text("There are no buttons yet.")

    lines = ["📋 *Current Buttons:*\n"]
    for i, b in enumerate(buttons, start=1):
        lines.append(f"{i}. {b['text']}\n   🔗 {b['url']}")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def add_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return await update.message.reply_text("❌ This command is for admins only.")

    raw = update.message.text.partition(" ")[2].strip()
    if "|" not in raw:
        return await update.message.reply_text(
            "⚠️ Wrong format.\n\nCorrect usage:\n"
            "`/addbutton Button Name | https://link`",
            parse_mode="Markdown",
        )
    text, _, url = raw.partition("|")
    text, url = text.strip(), url.strip()
    if not text or not url:
        return await update.message.reply_text("⚠️ Both text and link are required.")

    buttons = load_buttons()
    buttons.append({"text": text, "url": url})
    save_buttons(buttons)
    await update.message.reply_text(f"✅ Button added:\n{text} → {url}")


async def edit_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return await update.message.reply_text("❌ This command is for admins only.")

    raw = update.message.text.partition(" ")[2].strip()
    parts = [p.strip() for p in raw.split("|")]
    if len(parts) != 3:
        return await update.message.reply_text(
            "⚠️ Wrong format.\n\nCorrect usage:\n"
            "`/editbutton 2 | New Name | https://newlink`",
            parse_mode="Markdown",
        )

    num_str, text, url = parts
    if not num_str.isdigit():
        return await update.message.reply_text("⚠️ Please enter a valid button number (e.g. 2).")

    buttons = load_buttons()
    idx = int(num_str) - 1
    if idx < 0 or idx >= len(buttons):
        return await update.message.reply_text("⚠️ No button with that number.")

    buttons[idx] = {"text": text, "url": url}
    save_buttons(buttons)
    await update.message.reply_text(f"✅ Button #{num_str} updated:\n{text} → {url}")


async def remove_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return await update.message.reply_text("❌ This command is for admins only.")

    arg = update.message.text.partition(" ")[2].strip()
    if not arg.isdigit():
        return await update.message.reply_text(
            "⚠️ Correct usage:\n`/removebutton 2`", parse_mode="Markdown"
        )

    buttons = load_buttons()
    idx = int(arg) - 1
    if idx < 0 or idx >= len(buttons):
        return await update.message.reply_text("⚠️ No button with that number.")

    removed = buttons.pop(idx)
    save_buttons(buttons)
    await update.message.reply_text(f"🗑️ Button removed: {removed['text']}")


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return await update.message.reply_text("❌ This command is for admins only.")
    users = load_users()
    await update.message.reply_text(f"👥 Stored users: {len(users)}")


async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return await update.message.reply_text("❌ This command is for admins only.")

    message = update.message.text.partition(" ")[2].strip()
    if not message:
        return await update.message.reply_text(
            "⚠️ Usage:\n`/broadcast Your message here`", parse_mode="Markdown"
        )

    users = load_users()
    if not users:
        return await update.message.reply_text("No users to broadcast to yet.")

    await update.message.reply_text(f"📤 Sending to {len(users)} users...")

    sent, failed = 0, 0
    for uid in users:
        try:
            await context.bot.send_message(chat_id=uid, text=message)
            sent += 1
        except Exception:
            failed += 1
        await asyncio.sleep(0.05)  # stay within Telegram rate limits

    await update.message.reply_text(
        f"✅ Broadcast complete.\nSent: {sent}\nFailed: {failed}"
    )


# ---------- Run ----------
def main():
    if not BOT_TOKEN:
        raise SystemExit(
            "❌ BOT_TOKEN not found. Set BOT_TOKEN in Railway's Variables "
            "(or put it in the code for local testing)."
        )

    app = Application.builder().token(BOT_TOKEN).build()

    # User
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CallbackQueryHandler(button_handler))

    # Admin
    app.add_handler(CommandHandler("buttons", list_buttons))
    app.add_handler(CommandHandler("addbutton", add_button))
    app.add_handler(CommandHandler("editbutton", edit_button))
    app.add_handler(CommandHandler("removebutton", remove_button))
    app.add_handler(CommandHandler("broadcast", broadcast))
    app.add_handler(CommandHandler("stats", stats))

    print("Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
