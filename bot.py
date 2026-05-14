from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
import asyncio
import aiohttp
import pymysql
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from datetime import datetime

# ====================== CONFIG ======================
BOT_TOKEN = "8738832474:AAHKS-P2q_-vIAy6BLZzzHBfcJJm5OPxwbo"
ADMIN_CHAT_ID = 1786269364
TRON_WALLET = "TGaDkNVh1AAhwEtHYgPZHFJ8PS4fcb5nP5"

DB_CONFIG = {
    "host": "sql308.infinityfree.com",
    "user": "if0_41882876",
    "password": "DRQcs68eaYPwa",
    "database": "if0_41882876_ki"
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
    text = (
        "👋 <b>Welcome to Invester Bot!</b>\n\n"
        "💰 Use /topup to add funds to your account using <b>USDT (TRC20)</b>.\n\n"
        "✅ Fast • Secure • Automatic"
    )
    await message.answer(text, parse_mode="HTML")

@dp.message(Command("topup"))
async def topup_command(message: types.Message):
    text = (
        "💰 <b>Select Amount to Top Up</b>\n\n"
        "Please choose how much you want to add to your balance:"
    )
    await message.answer(text, reply_markup=get_topup_keyboard(), parse_mode="HTML")

@dp.callback_query(lambda c: c.data.startswith("topup_"))
async def process_topup(callback: types.CallbackQuery):
    amount = callback.data.split("_")[1]
    
    text = (
        f"💵 <b>Top Up ${amount}</b>\n\n"
        f"Send <b>USDT (TRC20)</b> to this address:\n\n"
        f"<code>{TRON_WALLET}</code>\n\n"
        f"⚠️ <b>Important:</b>\n"
        f"• Send exactly <b>${amount}</b>\n"
        f"• Put your <b>registered email</b> in the <b>Memo / Tag</b> field\n\n"
        f"✅ Your balance will be credited automatically after confirmation."
    )
    
    await callback.message.edit_text(text, parse_mode="HTML")
    
    try:
        await bot.send_message(
            ADMIN_CHAT_ID,
            f"🔔 <b>New Top-up Request</b>\n\n"
            f"👤 User: {callback.from_user.full_name}\n"
            f"💰 Amount: ${amount}",
            parse_mode="HTML"
        )
    except Exception as e:
        print(f"Admin notification failed: {e}")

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
    print(f"\n[{datetime.now()}] Checking for new payments...")

    url = f"https://api.trongrid.io/v1/accounts/{TRON_WALLET}/transactions/trc20?limit=30"

    async with aiohttp.ClientSession() as session:
        async with session.get(url) as response:
            if response.status == 200:
                data = await response.json()
                transactions = data.get("data", [])

                for tx in transactions:
                    amount = int(tx.get("value", 0)) / 1_000_000
                    memo = tx.get("memo", "").strip()
                    from_address = tx.get("from")

                    if "@" in memo:
                        email = memo
                        print(f"Payment detected: ${amount} | Email: {email}")

                        if update_user_balance_by_email(email, amount):
                            print(f"✅ Balance updated for: {email}")
                            
                            try:
                                await bot.send_message(
                                    ADMIN_CHAT_ID,
                                    f"✅ <b>Payment Received!</b>\n\n"
                                    f"📧 Email: {email}\n"
                                    f"💰 Amount: ${amount}",
                                    parse_mode="HTML"
                                )
                            except:
                                pass
            else:
                print("Failed to fetch transactions from TronGrid")

# ====================== SCHEDULER ======================
scheduler = AsyncIOScheduler()

async def main():
    print("🤖 Invester Bot is running...")
    scheduler.add_job(check_tron_payments, 'interval', minutes=5)
    scheduler.start()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())