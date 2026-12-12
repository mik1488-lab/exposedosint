print("EXPOSED OSINT")
print("Bot is starting...")

import os
import asyncio
from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Message

TOKEN = os.getenv("bot_token")

bot = Bot(token=TOKEN)
dp = Dispatcher()

@dp.message(Command("start"))
async def start(message: Message):
    await message.answer(
        "🔎 EXPOSED OSINT\n\n"
        "Бот работает!\n"
        "Используй /help для команд."
    )

@dp.message(Command("help"))
async def help_command(message: Message):
    await message.answer(
        "Доступные команды:\n"
        "/start — запуск\n"
        "/help — помощь"
    )

async def main():
    print("EXPOSED OSINT запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
