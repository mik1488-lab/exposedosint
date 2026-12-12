
import os
import asyncio
from aiohttp import web

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.webhook.aiohttp_server import (
    SimpleRequestHandler,
    setup_application,
)

TOKEN = os.getenv("bot_token")
HOSTNAME = os.getenv("RENDER_EXTERNAL_HOSTNAME")
PORT = int(os.getenv("PORT", "10000"))
WEBHOOK_PATH = "/webhook"
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")

if not TOKEN:
    raise RuntimeError("Не задан bot_token")

if not HOSTNAME:
    raise RuntimeError("Не найден RENDER_EXTERNAL_HOSTNAME")

if not WEBHOOK_SECRET:
    raise RuntimeError("Не задан WEBHOOK_SECRET")

WEBHOOK_URL = f"https://{HOSTNAME}{WEBHOOK_PATH}"

bot = Bot(token=TOKEN)
dp = Dispatcher()

usernames = {}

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
        "Отправь никнейм для поиска публичного профиля.\n"
        "Доступны Telegram, VK, TikTok и Instagram.\n\n"
        "/help — помощь"
    )


@dp.message(Command("help"))
async def help_command(message: Message):
    await message.answer(
        "📌 Команды:\n"
        "/start — запуск\n"
        "/help — помощь\n\n"
        "Отправь никнейм, чтобы выбрать площадку."
    )


@dp.message(F.text)
async def username_search(message: Message):
    username = message.text.strip().lstrip("@")

    if (
        not username
        or len(username) > 64
        or " " in username
        or "/" in username
    ):
        await message.answer("❌ Отправь корректный никнейм.")
        return

    usernames[message.from_user.id] = username

    builder = InlineKeyboardBuilder()

    for key, (name, _) in SITES.items():
        builder.button(
            text=f"🔎 {name}",
            callback_data=f"site:{key}"
        )

    builder.adjust(2)

    await message.answer(
        f"🔍 Никнейм: @{username}\n\nВыбери площадку:",
        reply_markup=builder.as_markup()
    )


@dp.callback_query(F.data.startswith("site:"))
async def select_site(callback: CallbackQuery):
    site = callback.data.split(":", 1)[1]

    if site not in SITES:
        await callback.answer("Неизвестная площадка")
        return

    username = usernames.get(callback.from_user.id)

    if not username:
        await callback.answer(
            "Сначала отправь никнейм заново.",
            show_alert=True
        )
        return

    name, base_url = SITES[site]
    profile_url = base_url + username

    await callback.message.answer(
        f"🔎 Площадка: {name}\n"
        f"👤 Никнейм: @{username}\n\n"
        f"🔗 Публичный профиль:\n{profile_url}\n\n"
        "⚠️ Существование аккаунта не подтверждено."
    )

    await callback.answer()


async def on_startup(bot: Bot):
    await bot.set_webhook(
        WEBHOOK_URL,
        secret_token=WEBHOOK_SECRET
    )
    print("EXPOSED OSINT: Webhook запущен!")


async def on_shutdown(bot: Bot):
    await bot.delete_webhook()
    await bot.session.close()


async def main():
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    app = web.Application()

    SimpleRequestHandler(
        dispatcher=dp,
        bot=bot,
        secret_token=WEBHOOK_SECRET
    ).register(app, path=WEBHOOK_PATH)

    setup_application(app, dp, bot=bot)

    runner = web.AppRunner(app)
    await runner.setup()

    site = web.TCPSite(
        runner,
        "0.0.0.0",
        PORT
    )

    await site.start()

    print("EXPOSED OSINT: Webhook запущен!")

    try:
        await asyncio.Event().wait()
    finally:
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
