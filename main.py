

import os
import asyncio
import re
from urllib.parse import quote_plus
from aiohttp import web

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message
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

SITES = {
    "telegram": ("Telegram", "t.me"),
    "vk": ("VK", "vk.com"),
    "tiktok": ("TikTok", "tiktok.com"),
    "instagram": ("Instagram", "instagram.com"),
}


@dp.message(Command("start"))
async def start(message: Message):
    await message.answer(
        "🔎 EXPOSED OSINT\n\n"
        "Отправь никнейм для поиска.\n"
        "Выбери социальную сеть, в которой хочешь "
        "проверить публичные упоминания.\n\n"
        "/help — помощь"
    )


@dp.message(Command("help"))
async def help_command(message: Message):
    await message.answer(
        "📌 Команды:\n"
        "/start — запуск\n"
        "/help — помощь\n\n"
        "Отправь никнейм, затем выбери соцсеть."
    )


@dp.message(F.text)
async def username_search(message: Message):
    username = message.text.strip().lstrip("@")

    if (
        not username
        or len(username) > 64
        or not re.fullmatch(r"[A-Za-z0-9._-]+", username)
    ):
        await message.answer(
            "❌ Отправь корректный никнейм без пробелов."
        )
        return

    builder = InlineKeyboardBuilder()

    for key, (name, domain) in SITES.items():
        query = f'site:{domain} "{username}"'
        search_url = (
            "https://www.google.com/search?q="
            + quote_plus(query)
        )

        builder.button(
            text=f"🔎 {name}",
            url=search_url
        )

    builder.adjust(2)

    await message.answer(
        f"🔍 Поиск по нику: @{username}\n\n"
        "Выбери социальную сеть:\n\n"
        "Результаты откроются в Google. "
        "Если совпадений нет, поиск может ничего не показать.\n"
        "Совпадение ника не подтверждает владельца аккаунта.",
        reply_markup=builder.as_markup()
    )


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
