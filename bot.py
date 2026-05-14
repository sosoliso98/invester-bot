import os
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
import asyncio
import aiohttp
import pymysql
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from datetime import datetime

# ====================== CONFIG FROM ENVIRONMENT ======================
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_CHAT_ID = int(os.getenv("ADMIN_CHAT_ID"))
TRON_WALLET = "TGaDkNVh1AAhwEtHYgPZHFJ8PS4fcb5nP5"

DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "database": os.getenv("DB_NAME")
}

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

TOPUP_AMOUNTS = [10, 20, 50, 100, 1000, 10000]

def get_topup_keyboard():
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"💵 ${amount}", callback_data=f"topup_{amount}")]
        for amount in TOPUP_AMOUNTS
    ])
    return keyboard

# ====================== COMMANDS ======================

@dp.message(Command("start"))
async def start_command(message: types.Message):
    await message.answer(
        "👋 <b>Welcome to Invester Bot!</b>\n\n"
        "Use /topup to add funds using USDT (TRC20).",
        parse_mode="HTML"
    )

@dp.message(Command("topup"))
async def topup_command(message: types.Message):
    await message.answer(
        "💰 <b>Select Amount to Top Up</b>\n\n"
        "Choose how much you want to add:",
        reply_markup=get_topup_keyboard(),
        parse_mode="HTML"
    )

@dp.callback_query(lambda c: c.data.startswith("topup_"))
async def process_topup(callback: types.CallbackQuery):
    amount = callback.data.split("_")[1]
    
    text = (
        f"💵 <b>Top Up ${amount}</b>\n\n"
        f"Send <b>USDT (TRC20)</b> to:\n\n"
        f"<code>{TRON_WALLET}</code>\n\n"
        f"⚠️ <b>Important:</b>\n"
        f"• Send exactly <b>${amount}</b>\n"
        f"• Put your <b>registered email</b> in the <b>Memo/Tag</b> field\n\n"
        "✅ Balance will be credited automatically."
    )
    
    await callback.message.edit_text(text, parse_mode="HTML")
    
    try:
        await bot.send_message(
            ADMIN_CHAT_ID,
            f"🔔 <b>New Top-up Request</b>\n\n"
            f"👤 {callback.from_user.full_name}\n"
            f"💰 Amount: ${amount}",
            parse_mode="HTML"
        )
    except:
        pass

# ====================== UPDATE BALANCE ======================
def update_user_balance_by_email(email, amount):
    try:
        conn = pymysql.connect(**DB_CONFIG)
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET balance = balance + %s WHERE email = %s", (amount, email))
        conn.commit()
        cursor.close()
        conn.close()
        return True
    except Exception as e:
        print(f"Database Error: {e}")
        return False

# ====================== PAYMENT CHECKER ======================
async def check_tron_payments():
    print(f"\n[{datetime.now()}] Checking payments...")

    url = f"https://api.trongrid.io/v1/accounts/{TRON_WALLET}/transactions/trc20?limit=30"

    async with aiohttp.ClientSession() as session:
        async with session.get(url) as response:
            if response.status == 200:
                data = await response.json()
                for tx in data.get("data", []):
                    amount = int(tx.get("value", 0)) / 1_000_000
                    memo = tx.get("memo", "").strip()

                    if "@" in memo:
                        email = memo
                        print(f"Payment: ${amount} | {email}")

                        if update_user_balance_by_email(email, amount):
                            print(f"✅ Credited: {email}")
                            try:
                                await bot.send_message(
                                    ADMIN_CHAT_ID,
                                    f"✅ Payment Received!\nEmail: {email}\nAmount: ${amount}",
                                    parse_mode="HTML"
                                )
                            except:
                                pass

# ====================== SCHEDULER ======================
scheduler = AsyncIOScheduler()

async def main():
    print("🤖 Invester Bot is running...")
    scheduler.add_job(check_tron_payments, 'interval', minutes=5)
    scheduler.start()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())