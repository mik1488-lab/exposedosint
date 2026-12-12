
import os
import asyncio
from urllib.parse import quote

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder

TOKEN = os.getenv("bot_token")

if not TOKEN:
    raise RuntimeError("Не задан токен bot_token в Render Environment")

bot = Bot(token=TOKEN)
dp = Dispatcher()

SITES = {
    "telegram": ("Telegram", "https://t.me/"),
    "vk": ("VK", "https://vk.com/"),
    "tiktok": ("TikTok", "https://www.tiktok.com/@"),
    "instagram": ("Instagram", "https://www.instagram.com/"),
}

@dp.message(Command("start"))
async def start(message: Message):
    await message.answer(
        "🔎 EXPOSED OSINT\n\n"
        "Отправь мне никнейм, и я покажу "
        "площадки для поиска публичного профиля.\n\n"
        "Команда /help — помощь."
    )

@dp.message(Command("help"))
async def help_command(message: Message):
    await message.answer(
        "📌 Команды:\n"
        "/start — запуск\n"
        "/help — помощь\n\n"
        "Просто отправь никнейм для выбора площадки."
    )

@dp.message(F.text)
async def username_search(message: Message):
    username = message.text.strip().lstrip("@")

    if not username or len(username) > 64:
        await message.answer("❌ Некорректный никнейм.")
        return

    if " " in username or "/" in username:
        await message.answer("❌ Отправь только один никнейм.")
        return

    builder = InlineKeyboardBuilder()

    for key, (name, _) in SITES.items():
        builder.button(
            text=f"🔎 {name}",
            callback_data=f"site:{key}:{username}"
        )

    builder.adjust(2)

    await message.answer(
        f"🔍 Никнейм: @{username}\n\n"
        "Выбери площадку:",
        reply_markup=builder.as_markup()
    )

@dp.callback_query(F.data.startswith("site:"))
async def select_site(callback: CallbackQuery):
    _, site, username = callback.data.split(":", 2)

    if site not in SITES:
        await callback.answer("Неизвестная площадка", show_alert=True)
        return

    name, base_url = SITES[site]
    profile_url = base_url + quote(username, safe="")

    await callback.message.answer(
        f"🔎 Площадка: {name}\n"
        f"👤 Никнейм: @{username}\n\n"
        f"🔗 Публичный профиль:\n{profile_url}\n\n"
        "⚠️ Ссылка сформирована автоматически. "
        "Существование аккаунта ещё не подтверждено."
    )

    await callback.answer()

async def main():
    print("EXPOSED OSINT запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())

