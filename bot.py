#!/usr/bin/env python3
"""Юки | Ubiccoo (@ubiccoo_bot) — restored full-featured Telegram bot (aiogram 3).

Features:
- Instant ChatJoinRequest auto-approval (Turbo mode) OR button-verified Filter mode
- Live logs of every join request to Ubiccoo | Bot Live Logs (-1004460874413)
- Full 16-channel Ubiccoo Anime catalog, 60 FPS Studios, Anime Series, iPhone 18+ guide
- YouTube UTM deep-link tracking (?start=<tag>)
- Admin panel (/admin, /stats): live subscriber counts, mode switch, approve-all, broadcast, DB export
"""

import asyncio
import json
import logging
import os
from datetime import datetime, timezone, timedelta
from pathlib import Path

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    CallbackQuery,
    ChatJoinRequest,
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
)

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"
DB_PATH = BASE_DIR / "db.json"
SEED_DB_PATH = Path("/home/antigravity/tg_client/yuki_dump/ubiccoo_db_2026-10-10.json")
BANNER_PATH = BASE_DIR / "welcome_banner.jpg"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("yuki_bot")


def load_env():
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip("\"'"))


load_env()
BOT_TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ.get("ADMIN_ID", "454891549"))
LOGS_CHAT_ID = int(os.environ.get("LOGS_CHAT_ID", "-1004460874413"))

CHANNELS = [
    {"id": -1004491020424, "title": "🔞 Ubiccoo Anime | Без Цензуры", "url": "https://t.me/ubiccoo_archive", "group": "hub"},
    {"id": -1003959396709, "title": "🍓 Ubiccoo | Хентай", "url": "https://t.me/+4pBJ-TzJJOA5OTcy", "group": "hub"},
    {"id": -1004364605851, "title": "🖤 Ubiccoo | Альтушки", "url": "https://t.me/+KoibRA8B2DNkYWE6", "group": "hub"},
    {"id": -1003995575999, "title": "👗 Ubiccoo | Cosplay", "url": "https://t.me/+H5TFzn6C2vY5NjYy", "group": "hub"},
    {"id": -1004367976256, "title": "✨ Ubiccoo | HoYoverse", "url": "https://t.me/+i4gKnpfUWVcyOWJi", "group": "hub"},
    {"id": -1004358214996, "title": "🎮 Ubiccoo | Хентай Игры", "url": "https://t.me/+yCEVicYWuaQzYTNi", "group": "hub"},
    {"id": -1004456598303, "title": "⭐ Ubiccoo | Студия Maplestar", "url": "https://t.me/+2fSFyf06TIhmNGQ6", "group": "studio"},
    {"id": -1003691550313, "title": "⚡️ Ubiccoo | Студия ViciNeko", "url": "https://t.me/+Ob1NAz3hFU0wZTQy", "group": "studio"},
    {"id": -1003542232958, "title": "🔥 Ubiccoo | Студия Suoiresnu", "url": "https://t.me/+mBq2DJtIJ1diNjIy", "group": "studio"},
    {"id": -1004417442049, "title": "🎭 Ubiccoo | Студия Totonito", "url": "https://t.me/+lHE8cErNU401ZDUy", "group": "studio"},
    {"id": -1003967174750, "title": "💊 Ubiccoo | Маг-целитель: Новый старт", "url": "https://t.me/+BSFpLb8aHwliMjRi", "group": "series"},
    {"id": -1003763145506, "title": "⛓ Ubiccoo | Эйфория (Euphoria)", "url": "https://t.me/+wKGz5XEFYToxMmVi", "group": "series"},
    {"id": -1003989518758, "title": "⛅️ Ubiccoo | Связанные небом", "url": "https://t.me/+q5lYlsAZ65YzMDMy", "group": "series"},
    {"id": -1004422027225, "title": "⏱ Ubiccoo | Остановка времени в школе", "url": "https://t.me/+6dv-fJF5VF5iZjYy", "group": "series"},
    {"id": -1004480234924, "title": "🐱 Ubiccoo | Некопара (NEKOPARA)", "url": "https://t.me/+aMeVyuie3-wyYWIy", "group": "series"},
    {"id": -1004321705031, "title": "🍋 Ubiccoo | Лимонные девочки", "url": "https://t.me/+nccovLHnk3VkMGIy", "group": "series"},
]

IPHONE_GUIDE_URL = "https://t.me/ubiccoo_archive/14"
MAIN_ARCHIVE_URL = "https://t.me/ubiccoo_archive"


def load_db() -> dict:
    if DB_PATH.exists():
        return json.loads(DB_PATH.read_text(encoding="utf-8"))
    if SEED_DB_PATH.exists():
        data = json.loads(SEED_DB_PATH.read_text(encoding="utf-8"))
        data.setdefault("settings", {})["autoApprove"] = True
        data.setdefault("tracking", {})
        save_db(data)
        return data
    data = {"users": {}, "requests": [], "settings": {"autoApprove": True}, "tracking": {}}
    save_db(data)
    return data


def save_db(data: dict):
    tmp = DB_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(DB_PATH)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def prague_time_str() -> str:
    tz = timezone(timedelta(hours=1))
    return datetime.now(tz).strftime("%H:%M:%S")


def upsert_user(db: dict, user, verified: bool = True, utm: str | None = None):
    uid = str(user.id)
    entry = db["users"].get(uid, {})
    entry["username"] = user.username or entry.get("username")
    entry["firstName"] = user.first_name or entry.get("firstName", "")
    entry.setdefault("joinedAt", now_iso())
    if verified:
        entry["verified"] = True
    else:
        entry.setdefault("verified", False)
    if utm:
        entry["utm"] = utm
        db.setdefault("tracking", {})[utm] = db["tracking"].get(utm, 0) + 1
    db["users"][uid] = entry


# ---------------- Keyboards ----------------

def reply_main_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📚 Каталог Каналов"), KeyboardButton(text="🔞 Главный Архив")],
            [KeyboardButton(text="🔥 Топ Студии (60 FPS)"), KeyboardButton(text="🎬 Аниме Сериалы")],
            [KeyboardButton(text="🍏 iPhone / Разблокировка 18+")],
        ],
        resize_keyboard=True,
    )


def inline_welcome_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📚 Весь каталог (18+)", callback_data="show_catalog")],
            [
                InlineKeyboardButton(text="🔞 Главный архив", url=MAIN_ARCHIVE_URL),
                InlineKeyboardButton(text="🍓 Хентай", url="https://t.me/+4pBJ-TzJJOA5OTcy"),
            ],
            [
                InlineKeyboardButton(text="🖤 Альтушки", url="https://t.me/+KoibRA8B2DNkYWE6"),
                InlineKeyboardButton(text="👗 Косплей", url="https://t.me/+H5TFzn6C2vY5NjYy"),
            ],
            [
                InlineKeyboardButton(text="✨ HoYoverse", url="https://t.me/+i4gKnpfUWVcyOWJi"),
                InlineKeyboardButton(text="🎮 Игры 18+", url="https://t.me/+yCEVicYWuaQzYTNi"),
            ],
            [InlineKeyboardButton(text="🍏 iPhone: снять 18+ блок", url=IPHONE_GUIDE_URL)],
        ]
    )


def inline_catalog_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔞 Главный архив", url=MAIN_ARCHIVE_URL)],
            [
                InlineKeyboardButton(text="🍓 Хентай", url="https://t.me/+4pBJ-TzJJOA5OTcy"),
                InlineKeyboardButton(text="🖤 Альтушки", url="https://t.me/+KoibRA8B2DNkYWE6"),
            ],
            [
                InlineKeyboardButton(text="👗 Косплей", url="https://t.me/+H5TFzn6C2vY5NjYy"),
                InlineKeyboardButton(text="✨ HoYoverse", url="https://t.me/+i4gKnpfUWVcyOWJi"),
            ],
            [
                InlineKeyboardButton(text="🎮 Игры 18+", url="https://t.me/+yCEVicYWuaQzYTNi"),
                InlineKeyboardButton(text="⭐ Maplestar", url="https://t.me/+2fSFyf06TIhmNGQ6"),
            ],
            [
                InlineKeyboardButton(text="🎨 Все студии", callback_data="show_studios"),
                InlineKeyboardButton(text="🎬 Все сериалы", callback_data="show_series"),
            ],
            [InlineKeyboardButton(text="🍏 iPhone: снять 18+ блок", url=IPHONE_GUIDE_URL)],
        ]
    )


def inline_studios_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="⭐ Maplestar", url="https://t.me/+2fSFyf06TIhmNGQ6"),
                InlineKeyboardButton(text="⚡️ ViciNeko", url="https://t.me/+Ob1NAz3hFU0wZTQy"),
            ],
            [
                InlineKeyboardButton(text="🔥 Suoiresnu", url="https://t.me/+mBq2DJtIJ1diNjIy"),
                InlineKeyboardButton(text="🎭 Totonito", url="https://t.me/+lHE8cErNU401ZDUy"),
            ],
            [
                InlineKeyboardButton(text="🔞 Главный архив", url=MAIN_ARCHIVE_URL),
                InlineKeyboardButton(text="📚 Весь каталог", callback_data="show_catalog"),
            ],
        ]
    )


def inline_series_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="💊 Маг-целитель", url="https://t.me/+BSFpLb8aHwliMjRi"),
                InlineKeyboardButton(text="⛓ Эйфория", url="https://t.me/+wKGz5XEFYToxMmVi"),
            ],
            [
                InlineKeyboardButton(text="⛅️ Связанные небом", url="https://t.me/+q5lYlsAZ65YzMDMy"),
                InlineKeyboardButton(text="⏱ Стоп-время", url="https://t.me/+6dv-fJF5VF5iZjYy"),
            ],
            [
                InlineKeyboardButton(text="🐱 Некопара", url="https://t.me/+aMeVyuie3-wyYWIy"),
                InlineKeyboardButton(text="🍋 Лимонные", url="https://t.me/+nccovLHnk3VkMGIy"),
            ],
            [
                InlineKeyboardButton(text="🔞 Главный архив", url=MAIN_ARCHIVE_URL),
                InlineKeyboardButton(text="📚 Весь каталог", callback_data="show_catalog"),
            ],
        ]
    )


def inline_iphone_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🌐 Открыть Telegram Web", url="https://web.telegram.org/")],
            [
                InlineKeyboardButton(text="🔞 Главный архив", url=MAIN_ARCHIVE_URL),
                InlineKeyboardButton(text="📚 Весь каталог", callback_data="show_catalog"),
            ],
        ]
    )


def inline_archive_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🚀 Войти в Главный архив", url=MAIN_ARCHIVE_URL)],
            [InlineKeyboardButton(text="📚 Весь каталог (18+)", callback_data="show_catalog")],
        ]
    )


def inline_admin_kb(db: dict) -> InlineKeyboardMarkup:
    auto = db.get("settings", {}).get("autoApprove", True)
    pending_cnt = sum(1 for r in db.get("requests", []) if r.get("status") == "pending")
    mode_lbl = "⚙️ Режим заявок: ⚡️ Турбо (авто)" if auto else "⚙️ Режим заявок: 🛡 Фильтр (кнопка)"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📊 Статистика сети", callback_data="adm_stats"),
                InlineKeyboardButton(text="🔄 Обновить данные", callback_data="adm_home"),
            ],
            [
                InlineKeyboardButton(text="📢 Создать рассылку", callback_data="adm_broadcast"),
                InlineKeyboardButton(text="🔗 Трекинг YouTube", callback_data="adm_utm"),
            ],
            [InlineKeyboardButton(text=mode_lbl, callback_data="adm_toggle_mode")],
            [InlineKeyboardButton(text=f"✅ Одобрить все заявки ({pending_cnt})", callback_data="adm_approve_all")],
            [InlineKeyboardButton(text="💾 Экспорт базы (.json)", callback_data="adm_export")],
        ]
    )


# ---------------- Texts (Blockquotes + Hyperlinks) ----------------

WELCOME_TEXT = (
    "🔥 <b>СЕТЬ UBICCOO ANIME</b> 🔞\n\n"
    "<blockquote>Приветик! Я Юки — твой проводник туда, куда заходят только с закрытой дверью 💕\n\n"
    "Здесь собраны полные версии без цензуры, 60 FPS анимации от топовых студий и то, что смотрят одной рукой.</blockquote>\n\n"
    "⭐️ <b>Главный вход:</b> <a href=\"https://t.me/ubiccoo_archive\">Ubiccoo | Главный Архив</a>\n"
    "👇 Жми кнопку ниже, чтобы открыть все 16 каналов:"
)

CATALOG_TEXT = (
    "🔥 <b>СЕТЬ КАНАЛОВ UBICCOO ANIME</b> 🔞\n"
    "<blockquote>Приветик! Я Юки — твой личный гид по закрытому архиву Ubiccoo 💕\n"
    "Закрывай дверь, выбирай раздел и наслаждайся без цензуры:</blockquote>\n\n"
    "🍓 <b>ЖАНРОВЫЕ ХАБЫ (18+):</b>\n"
    "<blockquote>"
    "• 🔞 <a href=\"https://t.me/+4pBJ-TzJJOA5OTcy\">Ubiccoo | Хентай</a>\n\n"
    "• 🖤 <a href=\"https://t.me/+KoibRA8B2DNkYWE6\">Ubiccoo | Альтушки</a>\n\n"
    "• 👗 <a href=\"https://t.me/+H5TFzn6C2vY5NjYy\">Ubiccoo | Cosplay</a>\n\n"
    "• ✨ <a href=\"https://t.me/+i4gKnpfUWVcyOWJi\">Ubiccoo | HoYoverse</a>\n\n"
    "• 🎮 <a href=\"https://t.me/+yCEVicYWuaQzYTNi\">Ubiccoo | Хентай Игры</a>"
    "</blockquote>\n\n"
    "🎨 <b>ТОП СТУДИИ АНИМАЦИИ (60 FPS):</b>\n"
    "<blockquote>"
    "• ⭐ <a href=\"https://t.me/+2fSFyf06TIhmNGQ6\">Студия Maplestar</a>\n\n"
    "• ⚡️ <a href=\"https://t.me/+Ob1NAz3hFU0wZTQy\">Студия ViciNeko</a>\n\n"
    "• 🔥 <a href=\"https://t.me/+mBq2DJtIJ1diNjIy\">Студия Suoiresnu</a>\n\n"
    "• 🎭 <a href=\"https://t.me/+lHE8cErNU401ZDUy\">Студия Totonito</a>"
    "</blockquote>\n\n"
    "🎬 <b>АНИМЕ-СЕРИАЛЫ БЕЗ ЦЕНЗУРЫ:</b>\n"
    "<blockquote>"
    "• 💊 <a href=\"https://t.me/+BSFpLb8aHwliMjRi\">Маг-целитель: Новый старт</a>\n\n"
    "• ⛓ <a href=\"https://t.me/+wKGz5XEFYToxMmVi\">Эйфория (Euphoria)</a>\n\n"
    "• ⛅️ <a href=\"https://t.me/+q5lYlsAZ65YzMDMy\">Связанные небом</a>\n\n"
    "• ⏱ <a href=\"https://t.me/+6dv-fJF5VF5iZjYy\">Остановка времени в школе</a>\n\n"
    "• 🐱 <a href=\"https://t.me/+aMeVyuie3-wyYWIy\">Некопара (NEKOPARA)</a>\n\n"
    "• 🍋 <a href=\"https://t.me/+nccovLHnk3VkMGIy\">Лимонные девочки</a>"
    "</blockquote>\n\n"
    "⚠️ <i>Для iPhone: <a href=\"https://t.me/ubiccoo_archive/14\">Инструкция разблокировки 18+</a></i>"
)

STUDIOS_TEXT = (
    "🎨 <b>ТОП СТУДИИ АНИМАЦИИ (60 FPS &amp; 4K)</b> 🔞\n\n"
    "<blockquote>Легендарные студии 3D и 2D анимации без цензуры в плавных 60 кадрах/сек — выбирай и заходи:</blockquote>\n\n"
    "• ⭐ <a href=\"https://t.me/+2fSFyf06TIhmNGQ6\"><b>Студия Maplestar</b></a> — король 60 FPS анимации\n\n"
    "• ⚡️ <a href=\"https://t.me/+Ob1NAz3hFU0wZTQy\"><b>Студия ViciNeko</b></a> — 3D шедевры по Genshin &amp; Honkai\n\n"
    "• 🔥 <a href=\"https://t.me/+mBq2DJtIJ1diNjIy\"><b>Студия Suoiresnu</b></a> — горячие сюжетные 3D сцены\n\n"
    "• 🎭 <a href=\"https://t.me/+lHE8cErNU401ZDUy\"><b>Студия Totonito</b></a> — эксклюзивы в Full HD\n\n"
    "👇 <i>Или жми кнопку нужной студии ниже:</i>"
)

SERIES_TEXT = (
    "🎬 <b>АНИМЕ-СЕРИАЛЫ БЕЗ ЦЕНЗУРЫ (1080p)</b> 🔞\n\n"
    "<blockquote>Все серии культовых тайтлов — полностью, в HD и без единой полоски цензуры:</blockquote>\n\n"
    "• 💊 <a href=\"https://t.me/+BSFpLb8aHwliMjRi\"><b>Маг-целитель: Новый старт</b></a> — все 12 серий\n\n"
    "• ⛓ <a href=\"https://t.me/+wKGz5XEFYToxMmVi\"><b>Эйфория (Euphoria)</b></a> — все 6 серий\n\n"
    "• ⛅️ <a href=\"https://t.me/+q5lYlsAZ65YzMDMy\"><b>Связанные небом</b></a> — все серии без цензуры\n\n"
    "• ⏱ <a href=\"https://t.me/+6dv-fJF5VF5iZjYy\"><b>Остановка времени в школе</b></a> — все эпизоды\n\n"
    "• 🐱 <a href=\"https://t.me/+aMeVyuie3-wyYWIy\"><b>Некопара (NEKOPARA)</b></a> — новелла + эмулятор\n\n"
    "• 🍋 <a href=\"https://t.me/+nccovLHnk3VkMGIy\"><b>Лимонные девочки</b></a> — классика\n\n"
    "👇 <i>Жми название выше или кнопку ниже:</i>"
)

IPHONE_TEXT = (
    "🍏 <b>РАЗБЛОКИРОВКА 18+ НА iPHONE / iOS</b> 📱\n\n"
    "<blockquote>Apple по умолчанию прячет каналы 18+. Снять ограничение можно ровно за 1 минуту:</blockquote>\n\n"
    "1️⃣ Открой Safari и зайди на <a href=\"https://web.telegram.org/\">web.telegram.org</a> (войди по номеру).\n\n"
    "2️⃣ Перейди в <b>Настройки (Settings)</b> ➔ <b>Конфиденциальность (Privacy and Security)</b>.\n\n"
    "3️⃣ Прокрути вниз до пункта <b>Sensitive Content</b> (Материалы деликатного характера).\n\n"
    "4️⃣ Включи галочку <b>Disable filtering</b> (Выключить ограничения).\n\n"
    "<blockquote>🔄 Перезапусти Telegram на iPhone — все 16 закрытых каналов и архивов откроются мгновенно!\n\n"
    "💡 Альтернатива: приложение <b>Nicegram</b> из App Store — там цензура Apple отключена сразу.</blockquote>"
)

ARCHIVE_TEXT = (
    "🔞 <b>ГЛАВНЫЙ АРХИВ UBICCOO ANIME</b> 🔥\n\n"
    "<blockquote>Центральный шлюз всей закрытой сети. Все премьеры, полные версии без цензуры и свежие дропы выходят сначала здесь 💕</blockquote>\n\n"
    "• 🚪 Вход: <a href=\"https://t.me/ubiccoo_archive\">Ubiccoo | Главный Архив</a>\n"
    "• 🍏 Если iPhone скрывает канал: <a href=\"https://t.me/ubiccoo_archive/14\">инструкция 18+</a>\n\n"
    "👇 <i>Жми кнопку ниже, чтобы зайти:</i>"
)


def _visible_len(html_text: str) -> int:
    import re
    return len(re.sub(r"<[^>]+>", "", html_text))


async def send_with_banner(target_msg_or_bot, chat_id: int, caption: str, kb: InlineKeyboardMarkup):
    bot = target_msg_or_bot if isinstance(target_msg_or_bot, Bot) else target_msg_or_bot.bot
    if BANNER_PATH.exists() and _visible_len(caption) <= 1020:
        await bot.send_photo(chat_id=chat_id, photo=FSInputFile(BANNER_PATH), caption=caption, reply_markup=kb)
    elif BANNER_PATH.exists():
        await bot.send_photo(chat_id=chat_id, photo=FSInputFile(BANNER_PATH))
        await bot.send_message(chat_id=chat_id, text=caption, reply_markup=kb, disable_web_page_preview=True)
    else:
        await bot.send_message(chat_id=chat_id, text=caption, reply_markup=kb, disable_web_page_preview=True)


async def build_stats_text(bot: Bot, db: dict) -> str:
    rows = []
    total_subs = 0
    for ch in CHANNELS:
        try:
            cnt = await bot.get_chat_member_count(ch["id"])
        except Exception:
            cnt = 0
        total_subs += cnt
        rows.append((cnt, ch["title"]))
    rows.sort(key=lambda x: x[0], reverse=True)
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    lines = ["📊 <b>Статистика каналов YouTube-сети Ubiccoo:</b>\n", "🏆 <b>Рейтинг каналов (по числу подписчиков):</b>"]
    for idx, (cnt, title) in enumerate(rows, start=1):
        prefix = f"{medals[idx]} {idx}." if idx in medals else f"{idx}."
        lines.append(f"{prefix} {title} — <b>{cnt}</b> подписчиков")
    users = db.get("users", {})
    verified = sum(1 for u in users.values() if u.get("verified"))
    reqs = db.get("requests", [])
    approved = sum(1 for r in reqs if r.get("status") == "approved")
    lines.append("\n━━━━━━━━━━━━━━━━━━━━")
    lines.append(f"👥 Всего подписчиков в сети: <b>{total_subs}</b> чел.")
    lines.append(f"🤖 Пользователей в боте Юки: <b>{len(users)}</b> (верифицировано: {verified})")
    lines.append(f"📥 Заявок через бота: <b>{len(reqs)}</b> (одобрено: {approved})")
    lines.append(f"\n⏰ Обновлено: {prague_time_str()} (по Праге)")
    return "\n".join(lines)


def build_admin_home_text(db: dict) -> str:
    auto = db.get("settings", {}).get("autoApprove", True)
    mode_desc = "⚡️ Турбо-режим (мгновенное авто-одобрение)" if auto else "🛡 Фильтр-режим (ожидание нажатия «ПОДТВЕРДИТЬ»)"
    users = db.get("users", {})
    verified = sum(1 for u in users.values() if u.get("verified"))
    pending_cnt = sum(1 for r in db.get("requests", []) if r.get("status") == "pending")
    return (
        "👑 <b>Панель администратора Ubiccoo</b>\n\n"
        f"⚙️ Текущий режим заявок: {mode_desc}\n"
        f"👥 Пользователей в базе: <b>{len(users)}</b> (подтверждено: {verified})\n"
        f"⏳ Ожидают одобрения: <b>{pending_cnt}</b> заявок\n\n"
        "👇 Выберите действие в меню ниже:"
    )


class BroadcastState(StatesGroup):
    waiting_message = State()


router = Router()


# ---------------- Join Request Handler (Core!) ----------------

@router.chat_join_request()
async def on_chat_join_request(req: ChatJoinRequest, bot: Bot):
    db = load_db()
    user = req.from_user
    chat = req.chat
    auto = db.get("settings", {}).get("autoApprove", True)
    uname = f"@{user.username}" if user.username else "без username"

    if auto:
        status = "approved"
        approved_txt = "УСПЕШНО ⚡️"
        try:
            await bot.approve_chat_join_request(chat_id=chat.id, user_id=user.id)
        except Exception as e:
            status = "failed"
            approved_txt = f"ОШИБКА ({e})"
            logger.error("Failed approving join request user=%s chat=%s: %s", user.id, chat.id, e)

        upsert_user(db, user, verified=True)
        db.setdefault("requests", []).append({
            "userId": user.id,
            "chatId": chat.id,
            "chatTitle": chat.title,
            "status": status,
            "createdAt": now_iso(),
        })
        save_db(db)

        # Greet user in DM (Telegram allows bot to DM users who just sent a join request!)
        try:
            await send_with_banner(
                bot,
                user.id,
                f"✅ <b>Заявка в «{chat.title}» одобрена!</b> 🎉\n\n{WELCOME_TEXT}",
                inline_welcome_kb(),
            )
            await bot.send_message(
                user.id,
                "✨ Пользуйся быстрым меню ниже для мгновенной навигации по сети Ubiccoo 💕",
                reply_markup=reply_main_menu(),
            )
        except (TelegramForbiddenError, TelegramBadRequest):
            pass

        # Live log to Bot Live Logs channel
        try:
            await bot.send_message(
                LOGS_CHAT_ID,
                "📥 <b>НОВА ЗАЯВКА НА ВСТУП</b>\n\n"
                f"📢 Канал: <b>{chat.title}</b>\n"
                f"👤 Користувач: {user.first_name} ({uname})\n"
                f"🆔 ID: <code>{user.id}</code>\n"
                f"⚡ Авто-схвалення: <b>{approved_txt}</b>",
            )
        except Exception as e:
            logger.warning("Could not write live log: %s", e)
    else:
        upsert_user(db, user, verified=False)
        db.setdefault("requests", []).append({
            "userId": user.id,
            "chatId": chat.id,
            "chatTitle": chat.title,
            "status": "pending",
            "createdAt": now_iso(),
        })
        save_db(db)

        confirm_kb = InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="ПОДТВЕРДИТЬ ✅", callback_data="confirm_join")]]
        )
        try:
            await send_with_banner(
                bot,
                user.id,
                f"Добро пожаловать в сеть каналов Ubiccoo, {user.first_name}! 👋\n\n"
                f"Чтобы подтвердить вход в закрытый канал <b>{chat.title}</b>, нажми кнопку «ПОДТВЕРДИТЬ» внизу 👇",
                confirm_kb,
            )
        except (TelegramForbiddenError, TelegramBadRequest):
            pass

        try:
            await bot.send_message(
                LOGS_CHAT_ID,
                "⏳ <b>ЗАЯВКА ОЧІКУЄ ПІДТВЕРДЖЕННЯ (Фільтр)</b>\n\n"
                f"📢 Канал: <b>{chat.title}</b>\n"
                f"👤 Користувач: {user.first_name} ({uname})\n"
                f"🆔 ID: <code>{user.id}</code>",
            )
        except Exception:
            pass


async def approve_user_pending(bot: Bot, db: dict, user_id: int) -> int:
    count = 0
    for r in db.get("requests", []):
        if r.get("userId") == user_id and r.get("status") == "pending":
            try:
                await bot.approve_chat_join_request(chat_id=r["chatId"], user_id=user_id)
                r["status"] = "approved"
                count += 1
            except TelegramBadRequest:
                r["status"] = "expired"
            except Exception as e:
                logger.warning("Approve pending err: %s", e)
    if str(user_id) in db.get("users", {}):
        db["users"][str(user_id)]["verified"] = True
    save_db(db)
    return count


@router.callback_query(F.data == "confirm_join")
async def cb_confirm_join(cb: CallbackQuery, bot: Bot):
    db = load_db()
    cnt = await approve_user_pending(bot, db, cb.from_user.id)
    await cb.answer("Доступ открыт! ✅")
    await bot.send_message(
        cb.from_user.id,
        f"✅ Заявка одобрена ({cnt})! Доступ открыт.\nПриятного просмотра! 💕",
        reply_markup=reply_main_menu(),
    )
    await send_with_banner(bot, cb.from_user.id, CATALOG_TEXT, inline_catalog_kb())


# ---------------- User Commands & Menus ----------------

@router.message(CommandStart())
async def cmd_start(msg: Message, bot: Bot):
    db = load_db()
    parts = (msg.text or "").split(maxsplit=1)
    utm = parts[1].strip() if len(parts) > 1 and parts[1].strip() else None
    upsert_user(db, msg.from_user, verified=True, utm=utm)
    save_db(db)

    await send_with_banner(bot, msg.chat.id, WELCOME_TEXT, inline_welcome_kb())
    await msg.answer(
        "✨ Пользуйся быстрым меню ниже для мгновенной навигации по сети Ubiccoo 💕",
        reply_markup=reply_main_menu(),
    )


@router.callback_query(F.data == "show_catalog")
async def cb_show_catalog(cb: CallbackQuery, bot: Bot):
    await cb.answer()
    await send_with_banner(bot, cb.from_user.id, CATALOG_TEXT, inline_catalog_kb())


@router.callback_query(F.data == "show_studios")
async def cb_show_studios(cb: CallbackQuery, bot: Bot):
    await cb.answer()
    await send_with_banner(bot, cb.from_user.id, STUDIOS_TEXT, inline_studios_kb())


@router.callback_query(F.data == "show_series")
async def cb_show_series(cb: CallbackQuery, bot: Bot):
    await cb.answer()
    await send_with_banner(bot, cb.from_user.id, SERIES_TEXT, inline_series_kb())


@router.message(F.text.in_({"📚 Каталог Каналов", "🍓 Каталог Каналов"}))
async def menu_catalog(msg: Message, bot: Bot):
    await send_with_banner(bot, msg.chat.id, CATALOG_TEXT, inline_catalog_kb())


@router.message(F.text == "🔞 Главный Архив")
async def menu_archive(msg: Message, bot: Bot):
    await send_with_banner(bot, msg.chat.id, ARCHIVE_TEXT, inline_archive_kb())


@router.message(F.text.in_({"🔥 Топ Студии (60 FPS)", "🔥 Студии (60 FPS)"}))
async def menu_studios(msg: Message, bot: Bot):
    await send_with_banner(bot, msg.chat.id, STUDIOS_TEXT, inline_studios_kb())


@router.message(F.text == "🎬 Аниме Сериалы")
async def menu_series(msg: Message, bot: Bot):
    await send_with_banner(bot, msg.chat.id, SERIES_TEXT, inline_series_kb())


@router.message(F.text.in_({"🍏 iPhone / Разблокировка 18+", "🍏 iPhone / Помощь"}))
async def menu_iphone(msg: Message, bot: Bot):
    await send_with_banner(bot, msg.chat.id, IPHONE_TEXT, inline_iphone_kb())


@router.message(F.text == "ПОДТВЕРДИТЬ")
async def text_confirm(msg: Message, bot: Bot):
    db = load_db()
    await approve_user_pending(bot, db, msg.from_user.id)
    await msg.answer("✅ Заявка одобрена! Доступ открыт.\nПриятного просмотра! 💕", reply_markup=reply_main_menu())


# ---------------- Admin Panel ----------------

@router.message(Command("admin"))
async def cmd_admin(msg: Message):
    if msg.from_user.id != ADMIN_ID:
        return
    db = load_db()
    await msg.answer(build_admin_home_text(db), reply_markup=inline_admin_kb(db))


@router.message(Command("stats"))
async def cmd_stats(msg: Message, bot: Bot):
    if msg.from_user.id != ADMIN_ID:
        return
    db = load_db()
    txt = await build_stats_text(bot, db)
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Обновить", callback_data="adm_stats")],
            [InlineKeyboardButton(text="👑 Панель управления", callback_data="adm_home")],
        ]
    )
    await msg.answer(txt, reply_markup=kb)


@router.callback_query(F.data == "adm_home")
async def cb_adm_home(cb: CallbackQuery):
    if cb.from_user.id != ADMIN_ID:
        return
    db = load_db()
    await cb.answer()
    try:
        await cb.message.edit_text(build_admin_home_text(db), reply_markup=inline_admin_kb(db))
    except TelegramBadRequest:
        await cb.message.answer(build_admin_home_text(db), reply_markup=inline_admin_kb(db))


@router.callback_query(F.data == "adm_stats")
async def cb_adm_stats(cb: CallbackQuery, bot: Bot):
    if cb.from_user.id != ADMIN_ID:
        return
    await cb.answer("Считаю подписчиков...")
    db = load_db()
    txt = await build_stats_text(bot, db)
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Обновить", callback_data="adm_stats")],
            [InlineKeyboardButton(text="◀️ Назад в админку", callback_data="adm_home")],
        ]
    )
    try:
        await cb.message.edit_text(txt, reply_markup=kb)
    except TelegramBadRequest:
        await cb.message.answer(txt, reply_markup=kb)


@router.callback_query(F.data == "adm_toggle_mode")
async def cb_adm_toggle(cb: CallbackQuery):
    if cb.from_user.id != ADMIN_ID:
        return
    db = load_db()
    cur = db.setdefault("settings", {}).get("autoApprove", True)
    db["settings"]["autoApprove"] = not cur
    save_db(db)
    await cb.answer("Режим переключён! ✅")
    await cb.message.edit_text(build_admin_home_text(db), reply_markup=inline_admin_kb(db))


@router.callback_query(F.data == "adm_approve_all")
async def cb_adm_approve_all(cb: CallbackQuery, bot: Bot):
    if cb.from_user.id != ADMIN_ID:
        return
    db = load_db()
    ok = 0
    for r in db.get("requests", []):
        if r.get("status") == "pending":
            try:
                await bot.approve_chat_join_request(chat_id=r["chatId"], user_id=r["userId"])
                r["status"] = "approved"
                ok += 1
            except Exception:
                r["status"] = "expired"
    save_db(db)
    await cb.answer(f"Одобрено: {ok}")
    await cb.message.answer(f"✅ Успешно одобрено <b>{ok}</b> заявок!")


@router.callback_query(F.data == "adm_utm")
async def cb_adm_utm(cb: CallbackQuery):
    if cb.from_user.id != ADMIN_ID:
        return
    db = load_db()
    tracking = db.get("tracking", {})
    if tracking:
        rows = sorted(tracking.items(), key=lambda x: x[1], reverse=True)
        body = "\n".join(f"• <code>{k}</code> — <b>{v}</b> переходов" for k, v in rows[:30])
    else:
        body = "Пока нет переходов по ссылкам с метками."
    txt = (
        "🔗 <b>Трекинг переходов с YouTube (UTM-метки):</b>\n\n"
        f"{body}\n\n"
        "💡 Как создать ссылку для нового видео:\n"
        "<code>https://t.me/ubiccoo_bot?start=ВАШ_ТЕГ</code>"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="◀️ Назад в админку", callback_data="adm_home")]])
    await cb.answer()
    await cb.message.edit_text(txt, reply_markup=kb)


@router.callback_query(F.data == "adm_export")
async def cb_adm_export(cb: CallbackQuery, bot: Bot):
    if cb.from_user.id != ADMIN_ID:
        return
    db = load_db()
    save_db(db)
    await cb.answer("Выгружаю базу...")
    await bot.send_document(
        cb.from_user.id,
        FSInputFile(DB_PATH, filename=f"ubiccoo_db_{datetime.now().strftime('%Y-%m-%d')}.json"),
        caption=f"💾 Резервная копия базы Ubiccoo\nПользователей: {len(db['users'])}\nЗаявок: {len(db['requests'])}",
    )


@router.callback_query(F.data == "adm_broadcast")
async def cb_adm_broadcast(cb: CallbackQuery, state: FSMContext):
    if cb.from_user.id != ADMIN_ID:
        return
    await state.set_state(BroadcastState.waiting_message)
    await cb.answer()
    await cb.message.answer("📢 Пришли сообщение (текст/фото/кнопки), которое нужно разослать всем пользователям бота.\nДля отмены напиши /cancel")


@router.message(Command("cancel"))
async def cmd_cancel(msg: Message, state: FSMContext):
    if msg.from_user.id != ADMIN_ID:
        return
    await state.clear()
    await msg.answer("❌ Действие отменено.")


@router.message(BroadcastState.waiting_message)
async def do_broadcast(msg: Message, state: FSMContext, bot: Bot):
    if msg.from_user.id != ADMIN_ID:
        return
    await state.clear()
    db = load_db()
    sent = 0
    failed = 0
    for uid_str in list(db.get("users", {}).keys()):
        try:
            await bot.copy_message(chat_id=int(uid_str), from_chat_id=msg.chat.id, message_id=msg.message_id)
            sent += 1
            await asyncio.sleep(0.05)
        except Exception:
            failed += 1
    await msg.answer(f"📢 Рассылка завершена!\n✅ Доставлено: <b>{sent}</b>\n❌ Не доставлено (блок): <b>{failed}</b>")


async def main():
    load_db()
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML, link_preview_is_disabled=True),
    )
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)
    me = await bot.get_me()
    logger.info("Yuki Bot started: @%s (id=%s)", me.username, me.id)
    await dp.start_polling(bot, allowed_updates=["message", "callback_query", "chat_join_request"])


if __name__ == "__main__":
    asyncio.run(main())
