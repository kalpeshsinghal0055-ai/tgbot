"""
Telegram Bot with Admin Panel (Add / Remove / Edit buttons)
-----------------------------------------------------------
User commands:
  /start   -> Welcome message with all buttons (dynamic)
  /help    -> Commands list

Admin commands (sirf admin use kar sakta hai):
  /buttons                       -> Saare buttons ki list (number ke saath)
  /addbutton Text | https://link -> Naya button add karein
  /editbutton 2 | Text | link    -> Button number 2 ko edit karein
  /removebutton 2                -> Button number 2 ko hataayein

Requirements:
  pip install python-telegram-bot==21.6
"""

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
# Token environment variable se aata hai (Railway dashboard mein set karein).
# Local testing ke liye chahein to niche "" ke andar daal sakte hain.
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")

# Admin usernames (bina @ ke). Comma se alag karke env var mein bhi de sakte hain,
# warna niche default list use hogi.
_admins_env = os.environ.get("ADMINS", "")
ADMINS = [a.strip() for a in _admins_env.split(",") if a.strip()] or ["BBFx_Ai"]

# Buttons is file mein save honge. Railway Volume use karne par isse
# DATA_DIR env var se badal sakte hain (e.g. /data/buttons.json).
DATA_DIR = os.environ.get("DATA_DIR", ".")
BUTTONS_FILE = os.path.join(DATA_DIR, "buttons.json")

# Pehli baar bot chalne par ye default buttons aa jayenge
DEFAULT_BUTTONS = [
    {"text": "📢 Group Join Karein", "url": "https://t.me/BBFxAi_Community"},
    {"text": "👤 Admin se Contact", "url": "https://t.me/BBFx_Ai"},
]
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


def build_keyboard():
    buttons = load_buttons()
    keyboard = [[InlineKeyboardButton(b["text"], url=b["url"])] for b in buttons]
    keyboard.append([InlineKeyboardButton("ℹ️ Help", callback_data="help")])
    return InlineKeyboardMarkup(keyboard)


def is_admin(update: Update) -> bool:
    user = update.effective_user
    return user is not None and (user.username in ADMINS)


# ---------- User commands ----------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    text = (
        f"👋 Namaste {user.first_name}!\n\n"
        "Main aapki madad ke liye yahan hoon. Neeche diye gaye "
        "buttons mein se koi bhi option choose karein 👇"
    )
    await update.message.reply_text(text, reply_markup=build_keyboard())


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "🤖 *User Commands:*\n"
        "/start - Bot start karein\n"
        "/help  - Ye message dekhein\n"
    )
    if is_admin(update):
        text += (
            "\n👑 *Admin Commands:*\n"
            "/buttons - Saare buttons dekhein\n"
            "/addbutton Text | https://link - Naya button add karein\n"
            "/editbutton 2 | Text | link - Button edit karein\n"
            "/removebutton 2 - Button hataayein\n"
        )
    await update.message.reply_text(text, parse_mode="Markdown")


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data == "help":
        await query.message.reply_text(
            "/start - Bot start karein\n/help - Help dekhein"
        )


# ---------- Admin commands ----------
async def list_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return await update.message.reply_text("❌ Ye command sirf admin ke liye hai.")

    buttons = load_buttons()
    if not buttons:
        return await update.message.reply_text("Abhi koi button nahi hai.")

    lines = ["📋 *Current Buttons:*\n"]
    for i, b in enumerate(buttons, start=1):
        lines.append(f"{i}. {b['text']}\n   🔗 {b['url']}")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def add_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return await update.message.reply_text("❌ Ye command sirf admin ke liye hai.")

    raw = update.message.text.partition(" ")[2].strip()
    if "|" not in raw:
        return await update.message.reply_text(
            "⚠️ Galat format.\n\nSahi tarika:\n"
            "`/addbutton Button ka Naam | https://link`",
            parse_mode="Markdown",
        )
    text, _, url = raw.partition("|")
    text, url = text.strip(), url.strip()
    if not text or not url:
        return await update.message.reply_text("⚠️ Text aur link dono zaroori hain.")

    buttons = load_buttons()
    buttons.append({"text": text, "url": url})
    save_buttons(buttons)
    await update.message.reply_text(f"✅ Button add ho gaya:\n{text} → {url}")


async def edit_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return await update.message.reply_text("❌ Ye command sirf admin ke liye hai.")

    raw = update.message.text.partition(" ")[2].strip()
    parts = [p.strip() for p in raw.split("|")]
    if len(parts) != 3:
        return await update.message.reply_text(
            "⚠️ Galat format.\n\nSahi tarika:\n"
            "`/editbutton 2 | Naya Naam | https://newlink`",
            parse_mode="Markdown",
        )

    num_str, text, url = parts
    if not num_str.isdigit():
        return await update.message.reply_text("⚠️ Button number sahi daalein (e.g. 2).")

    buttons = load_buttons()
    idx = int(num_str) - 1
    if idx < 0 or idx >= len(buttons):
        return await update.message.reply_text("⚠️ Is number ka koi button nahi hai.")

    buttons[idx] = {"text": text, "url": url}
    save_buttons(buttons)
    await update.message.reply_text(f"✅ Button #{num_str} update ho gaya:\n{text} → {url}")


async def remove_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return await update.message.reply_text("❌ Ye command sirf admin ke liye hai.")

    arg = update.message.text.partition(" ")[2].strip()
    if not arg.isdigit():
        return await update.message.reply_text(
            "⚠️ Sahi tarika:\n`/removebutton 2`", parse_mode="Markdown"
        )

    buttons = load_buttons()
    idx = int(arg) - 1
    if idx < 0 or idx >= len(buttons):
        return await update.message.reply_text("⚠️ Is number ka koi button nahi hai.")

    removed = buttons.pop(idx)
    save_buttons(buttons)
    await update.message.reply_text(f"🗑️ Button hata diya: {removed['text']}")


# ---------- Run ----------
def main():
    if not BOT_TOKEN:
        raise SystemExit(
            "❌ BOT_TOKEN nahi mila. Railway mein Variables ke andar "
            "BOT_TOKEN set karein (ya local testing ke liye code mein daalein)."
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

    print("Bot chal raha hai...")
    app.run_polling()


if __name__ == "__main__":
    main()
