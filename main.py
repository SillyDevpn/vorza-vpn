import asyncio
import os
import sqlite3
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

TOKEN = (os.getenv("BOT_TOKEN") or "").strip().strip("\"'")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
SUPPORT_USERNAME = os.getenv("SUPPORT_USERNAME", "")

if not TOKEN:
    raise RuntimeError("BOT_TOKEN is missing. Set it in Railway Variables.")

bot = Bot(TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

# Railway's filesystem may be ephemeral unless a persistent volume is attached.
DB_PATH = os.getenv("DB_PATH", "vorza.sqlite3")
Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
db = sqlite3.connect(DB_PATH)
db.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT,
    referrals INTEGER NOT NULL DEFAULT 0,
    invited_by INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
)
""")
db.commit()


def ensure_user(user):
    db.execute(
        "INSERT OR IGNORE INTO users (id, username) VALUES (?, ?)",
        (user.id, user.username or "")
    )
    db.execute("UPDATE users SET username=? WHERE id=?", (user.username or "", user.id))
    db.commit()


def main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚀 Подключение", callback_data="connect")],
        [InlineKeyboardButton(text="👤 Кабинет", callback_data="profile"),
         InlineKeyboardButton(text="💳 Тарифы", callback_data="plans")],
        [InlineKeyboardButton(text="🌍 Серверы", callback_data="servers"),
         InlineKeyboardButton(text="🎁 Рефералы", callback_data="referral")],
        [InlineKeyboardButton(text="💬 Поддержка", callback_data="support")],
        [InlineKeyboardButton(text="🔒 Конфиденциальность", callback_data="privacy")],
    ])


def back_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Главное меню", callback_data="home")]
    ])


async def show_home(target):
    text = (
        "⚡ <b>VORZA VPN</b>\n\n"
        "Добро пожаловать! Здесь можно посмотреть тарифы, профиль и информацию о сервисе.\n\n"
        "Выбери нужный раздел:"
    )
    if isinstance(target, Message):
        await target.answer(text, reply_markup=main_menu())
    else:
        await target.message.edit_text(text, reply_markup=main_menu())


@dp.message(CommandStart())
async def start(message: Message):
    user = message.from_user
    ensure_user(user)
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) == 2 and parts[1].startswith("ref_"):
        try:
            referrer_id = int(parts[1][4:])
            if referrer_id != user.id:
                current = db.execute("SELECT invited_by FROM users WHERE id=?", (user.id,)).fetchone()
                referrer_exists = db.execute("SELECT id FROM users WHERE id=?", (referrer_id,)).fetchone()
                if current and current[0] is None and referrer_exists:
                    db.execute("UPDATE users SET invited_by=? WHERE id=?", (referrer_id, user.id))
                    db.execute("UPDATE users SET referrals=referrals+1 WHERE id=?", (referrer_id,))
                    db.commit()
        except ValueError:
            pass
    await show_home(message)


async def show_profile(target):
    user = target.from_user
    ensure_user(user)
    row = db.execute("SELECT referrals, created_at FROM users WHERE id=?", (user.id,)).fetchone()
    text = (
        "👤 <b>Личный кабинет VORZA</b>\n\n"
        f"🆔 Telegram ID: <code>{user.id}</code>\n"
        f"🎁 Приглашено друзей: {row[0]}\n"
        f"📅 С нами с: {row[1]}\n\n"
        "Подписка и баланс появятся после подключения платёжной системы."
    )
    if isinstance(target, Message):
        await target.answer(text, reply_markup=back_menu())
    else:
        await target.message.edit_text(text, reply_markup=back_menu())


async def show_plans(target):
    text = (
        "💳 <b>Тарифы VORZA</b>\n\n"
        "Тарифы и оплата пока настраиваются.\n"
        "Не отправляйте деньги вручную: покупки ещё не принимаются."
    )
    if isinstance(target, Message):
        await target.answer(text, reply_markup=back_menu())
    else:
        await target.message.edit_text(text, reply_markup=back_menu())


async def show_referrals(target):
    user = target.from_user
    ensure_user(user)
    me = await bot.get_me()
    link = f"https://t.me/{me.username}?start=ref_{user.id}"
    text = f"🎁 <b>Реферальная программа</b>\n\nТвоя ссылка:\n<code>{link}</code>\n\nВознаграждения пока не начисляются: программа ещё настраивается."
    if isinstance(target, Message):
        await target.answer(text, reply_markup=back_menu())
    else:
        await target.message.edit_text(text, reply_markup=back_menu())


async def show_support(target):
    text = (f"💬 Поддержка: @{SUPPORT_USERNAME.lstrip('@')}" if SUPPORT_USERNAME
            else "💬 Контакт поддержки пока не настроен.")
    if isinstance(target, Message):
        await target.answer(text, reply_markup=back_menu())
    else:
        await target.message.edit_text(text, reply_markup=back_menu())


@dp.message(Command("profile"))
async def profile_command(message: Message):
    await show_profile(message)


@dp.message(Command("servers"))
async def servers_command(message: Message):
    await message.answer("🌍 Список серверов появится после подключения VPN-инфраструктуры.", reply_markup=back_menu())


@dp.message(Command("subscription"))
async def subscription_command(message: Message):
    await show_plans(message)


@dp.message(Command("referral"))
async def referral_command(message: Message):
    await show_referrals(message)


@dp.message(Command("support"))
async def support_command(message: Message):
    await show_support(message)


@dp.message(Command("privacy"))
async def privacy_command(message: Message):
    await message.answer(
        "🔒 <b>Конфиденциальность VORZA</b>\n\n"
        "На этапе тестирования бот обрабатывает Telegram ID, имя пользователя (если доступно) "
        "и дату первого обращения. Эти данные нужны для работы профиля и реферальной ссылки.\n\n"
        "Не отправляйте боту пароли, платёжные данные или другую чувствительную информацию. "
        "Удаление данных можно запросить у поддержки. Подробные правила будут опубликованы до запуска платных услуг.",
        reply_markup=back_menu()
    )


@dp.message(Command("admin"))
async def admin_command(message: Message):
    if not ADMIN_ID or message.from_user.id != ADMIN_ID:
        return
    count = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    await message.answer(f"⚙️ <b>Админ-панель</b>\nПользователей в базе: {count}")


@dp.callback_query(F.data == "home")
async def home_callback(call: CallbackQuery):
    await show_home(call)
    await call.answer()


@dp.callback_query(F.data == "profile")
async def profile_callback(call: CallbackQuery):
    await show_profile(call)
    await call.answer()


@dp.callback_query(F.data == "plans")
async def plans_callback(call: CallbackQuery):
    await show_plans(call)
    await call.answer()


@dp.callback_query(F.data == "referral")
async def referral_callback(call: CallbackQuery):
    await show_referrals(call)
    await call.answer()


@dp.callback_query(F.data == "support")
async def support_callback(call: CallbackQuery):
    await show_support(call)
    await call.answer()


@dp.callback_query(F.data == "servers")
async def servers_callback(call: CallbackQuery):
    await call.message.edit_text("🌍 Серверы будут добавлены после настройки VPN-инфраструктуры.", reply_markup=back_menu())
    await call.answer()


@dp.callback_query(F.data == "connect")
async def connect_callback(call: CallbackQuery):
    await call.message.edit_text("🚀 Подключение пока недоступно: сначала необходимо развернуть и протестировать VPN-серверы.", reply_markup=back_menu())
    await call.answer()


@dp.callback_query(F.data == "privacy")
async def privacy_callback(call: CallbackQuery):
    await call.message.edit_text(
        "🔒 <b>Конфиденциальность VORZA</b>\n\n"
        "На этапе тестирования бот хранит Telegram ID, имя пользователя (если доступно), "
        "дату первого обращения и реферальную связь. Не отправляйте боту пароли или платёжные данные.\n\n"
        "Подробная политика будет опубликована до запуска платных услуг.",
        reply_markup=back_menu()
    )
    await call.answer()


async def main():
    print("VORZA bot is starting...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
