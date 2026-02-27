# bot.py
import asyncio
import json
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command

API_TOKEN = "8688858923:AAFt0isZ00glF0A3riCnjvYWfpiRT0Gwpvg"

bot = Bot(token=API_TOKEN)
dp = Dispatcher()

# ======================
# Админы и эмодзи
# ======================
ADMINS = ["FSBIJ", "Lerusik44", "Alan_Tavrichan", "KNPKA0_0"]

EMOJI = {
    "antispam": "🛑",
    "ok": "✅",
    "ban": "🚫",
    "warn": "⚠️",
    "ls": "📩",
    "mute": "🔇",
    "warn_alert": "❗"
}

DATA_FILE = "data.json"

# ======================
# Загрузка и сохранение
# ======================
def load_data():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return (
                set(data.get("antispam", [])),
                data.get("bans", {}),
                set(data.get("mutes", [])),
                set(data.get("chats", []))
            )
    except:
        return set(), {}, set(), set()

def save_data(antispam, bans, mutes, chats):
    data = {
        "antispam": list(antispam),
        "bans": bans,
        "mutes": list(mutes),
        "chats": list(chats)
    }
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

antispam, bans, mutes, all_chats = load_data()

# ======================
# Вспомогательные функции
# ======================
async def get_user(message: types.Message, username: str = None):
    if message.reply_to_message:
        return message.reply_to_message.from_user
    elif username:
        username = username.lstrip("@").lower()
        for user_id_str, records in bans.items():
            for r in records:
                try:
                    member = await bot.get_chat_member(r["chat_id"], int(user_id_str))
                    if member.user.username and member.user.username.lower() == username:
                        return member.user
                except:
                    continue
    return None

def format_bans(user_id):
    user_bans = bans.get(str(user_id), [])
    if user_bans:
        return "\n".join([f"- {b['chat_id']} ({b['reason']})" for b in user_bans])
    return "Нет банов"

# ======================
# Главный обработчик
# ======================
@dp.message()
async def handler(message: types.Message):
    # Сохраняем чат
    all_chats.add(message.chat.id)
    save_data(antispam, bans, mutes, all_chats)

    if not message.text.lower().startswith("сап"):
        return

    args = message.text.split()
    if len(args) < 2:
        await message.reply(f"{EMOJI['warn_alert']} Использование: сап <команда> [@username]")
        return

    command = args[1].lower()
    username = args[2] if len(args) > 2 else None

    # ======================
    # Список админов
    # ======================
    if command == "помощь":
        admin_list = "\n".join([f"@{u}" for u in ADMINS])
        await message.reply(f"{EMOJI['ls']} Администраторы по помощи:\n{admin_list}")
        return

    # Проверка прав
    if not message.from_user.username or message.from_user.username not in ADMINS:
        await message.reply(f"{EMOJI['warn']} Нет прав для использования команд.")
        return

    # Получаем пользователя
    user = await get_user(message, username)
    if not user and command not in ["помощь"]:
        await message.reply(f"{EMOJI['warn']} Пользователь не найден")
        return

    # ======================
    # Команды
    # ======================
    if command == "ас":
        antispam.add(user.id)
        if str(user.id) not in bans:
            bans[str(user.id)] = []
        for chat_id in all_chats:
            try:
                await bot.ban_chat_member(chat_id, user.id)
                bans[str(user.id)].append({"chat_id": chat_id, "reason": "Антиспам"})
            except:
                continue
        save_data(antispam, bans, mutes, all_chats)
        await message.reply(f"{EMOJI['antispam']} @{user.username} добавлен в антиспам и забанен во всех чатах.")

    elif command == "-ас":
        if user.id in antispam:
            antispam.remove(user.id)
            save_data(antispam, bans, mutes, all_chats)
            await message.reply(f"{EMOJI['ok']} @{user.username} удалён из антиспама.")
        else:
            await message.reply(f"❌ @{user.username} не в антиспаме")

    elif command == "бан":
        if str(user.id) not in bans:
            bans[str(user.id)] = []
        for chat_id in all_chats:
            try:
                await bot.ban_chat_member(chat_id, user.id)
                bans[str(user.id)].append({"chat_id": chat_id, "reason": "Бан админом"})
            except:
                continue
        save_data(antispam, bans, mutes, all_chats)
        await message.reply(f"{EMOJI['ban']} @{user.username} забанен во всех чатах.")

    elif command == "разбан":
        if str(user.id) in bans:
            for rec in bans[str(user.id)]:
                try:
                    await bot.unban_chat_member(rec["chat_id"], user.id)
                except:
                    continue
            bans[str(user.id)] = []
            save_data(antispam, bans, mutes, all_chats)
        await message.reply(f"{EMOJI['ok']} @{user.username} разбанен во всех чатах.")

    elif command == "чс":
        # Черный список — просто баним
        antispam.add(user.id)
        if str(user.id) not in bans:
            bans[str(user.id)] = []
        for chat_id in all_chats:
            try:
                await bot.ban_chat_member(chat_id, user.id)
                bans[str(user.id)].append({"chat_id": chat_id, "reason": "ЧС"})
            except:
                continue
        save_data(antispam, bans, mutes, all_chats)
        await message.reply(f"{EMOJI['ban']} @{user.username} добавлен в ЧС и забанен во всех чатах.")

    elif command == "мут":
        mutes.add(user.id)
        save_data(antispam, bans, mutes, all_chats)
        for chat_id in all_chats:
            try:
                await bot.restrict_chat_member(chat_id, user.id, can_send_messages=False)
            except:
                continue
        await message.reply(f"{EMOJI['mute']} @{user.username} замучен во всех чатах.")

    elif command == "размут":
        if user.id in mutes:
            mutes.remove(user.id)
            save_data(antispam, bans, mutes, all_chats)
            for chat_id in all_chats:
                try:
                    await bot.restrict_chat_member(chat_id, user.id, can_send_messages=True)
                except:
                    continue
            await message.reply(f"{EMOJI['ok']} @{user.username} размучен во всех чатах.")
        else:
            await message.reply(f"❌ @{user.username} не был в муте.")

    elif command == "варн":
        await message.reply(f"{EMOJI['warn_alert']} @{user.username} получил предупреждение!")

    elif command == "профиль":
        status_as = EMOJI['antispam'] if user.id in antispam else EMOJI['ok']
        status_mute = EMOJI['mute'] if user.id in mutes else EMOJI['ok']
        await message.reply(
            f"👤 @{user.username}\n"
            f"ID: {user.id}\n"
            f"Антиспам: {status_as}\n"
            f"Мут: {status_mute}\n"
            f"Баны:\n{format_bans(user.id)}"
        )

    elif command == "баны":
        await message.reply(format_bans(user.id))

    else:
        await message.reply(f"{EMOJI['warn_alert']} Команда не распознана")

# ======================
# Запуск бота
# ======================
async def main():
    print("Бот стартует...")
    await dp.start_polling(bot, skip_updates=True)

if __name__ == "__main__":
    asyncio.run(main())