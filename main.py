import os
import asyncio
import re

from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.webhook.aiohttp_server import (
    SimpleRequestHandler,
    setup_application,
)
from tavily import TavilyClient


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

# Tavily работает в бесплатном ограниченном режиме
tavily = TavilyClient()

usernames = {}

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
        "Бот ищет публичные страницы и упоминания никнеймов.\n\n"
        "Отправь никнейм для начала поиска.\n"
        "/help — помощь"
    )


@dp.message(Command("help"))
async def help_command(message: Message):
    await message.answer(
        "📌 Команды:\n"
        "/start — запуск\n"
        "/help — помощь\n\n"
        "Отправь никнейм, затем выбери площадку."
    )


@dp.message(F.text)
async def username_search(message: Message):
    username = message.text.strip().lstrip("@")

    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", username):
        await message.answer(
            "❌ Некорректный никнейм.\n"
            "Используй буквы, цифры, точку, дефис или нижнее подчёркивание."
        )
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
        f"🔍 Никнейм: @{username}\n\n"
        "Выбери площадку для поиска публичных страниц:",
        reply_markup=builder.as_markup()
    )


async def search_public_pages(username, domain):
    query = f'site:{domain} "{username}"'

    return await asyncio.wait_for(
        asyncio.to_thread(
            tavily.search,
            query,
            search_depth="basic",
            max_results=5
        ),
        timeout=20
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

    name, domain = SITES[site]

    await callback.answer("Запускаю поиск...")

    status = await callback.message.answer(
        f"🔎 Ищу публичные страницы на {name}...\n"
        "Пожалуйста, подожди."
    )

    try:
        results = await search_public_pages(username, domain)

        if not results:
            await status.edit_text(
                f"🔍 Поиск по @{username} на {name}\n\n"
                "Публичных результатов не найдено.\n"
                "Это не означает, что аккаунта не существует."
            )
            return

        report = [
            "🔎 EXPOSED OSINT — ОТЧЁТ",
            "",
            f"Площадка: {name}",
            f"Никнейм: @{username}",
            f"Результатов: {len(results)}",
            "",
            "📂 Публичные страницы:"
        ]

        for index, item in enumerate(results, start=1):
            title = item.get("title") or "Без названия"
            url = item.get("url") or ""

            if not url.startswith(("https://", "http://")):
                continue

            report.extend([
                "",
                f"{index}. {title[:180]}",
                url
            ])

        report.extend([
            "",
            "⚠️ Совпадение никнейма не доказывает",
            "принадлежность страницы одному человеку.",
            "Проверяй источники самостоятельно."
        ])

        await status.edit_text("\n".join(report))

       except Exception:
        await status.edit_text(
            "⚠️ Не удалось выполнить поиск.\n\n"
            "Возможные причины:\n"
            "• Временная ошибка Tavily.\n"
            "• Ограничение бесплатного режима.\n"
            "• Проблема с подключением.\n\n"
            "Попробуй позднее."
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
    
