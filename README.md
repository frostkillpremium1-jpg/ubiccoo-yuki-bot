# Юки | Ubiccoo (`@ubiccoo_bot`)

Telegram-бот мережі **Ubiccoo Anime** на `aiogram 3`.

## Файли в репозиторії
- `bot.py` — основний код бота (auto-approve/filter для `ChatJoinRequest`, каталог 16 каналів, UTM-трекинг, адмінка `/admin`, `/stats`, експорт БД, розсилка, live-логи).
- `welcome_banner.jpg` — вітальний банер.
- `requirements.txt` — залежності (`aiogram>=3.10,<4`).
- `setup_gcp.sh` — інтерактивне налаштування venv, `.env` (`chmod 600`) та `systemd`-сервісу `yuki-bot` 24/7.
- `DEPLOY_GCP.md` — інструкція деплою на Google Cloud Always Free (`e2-micro`).
- `.gitignore` — виключає `.env`, `*.session`, `db.json`, архіви та `.venv/`.

> Секрети (`.env`, токени, `*.session`) і база `db.json` навмисно не зберігаються в репозиторії.

## Параметри за замовчуванням у `setup_gcp.sh`
- `ADMIN_ID=454891549`
- `LOGS_CHAT_ID=-1004460874413`
- `BOT_TOKEN` вводиться приховано під час першого запуску скрипта.

## Запуск на GCP VM (`yuki-bot`)
Проєкт: `ubiccoo-pool-2` · Зона: `us-central1-a` · Машина: `e2-micro` (Ubuntu 24.04 LTS).

```bash
git clone https://github.com/frostkillpremium1-jpg/ubiccoo-yuki-bot.git ~/yuki_bot && chmod +x ~/yuki_bot/setup_gcp.sh && bash ~/yuki_bot/setup_gcp.sh ~/yuki_bot
```

> Після того як `sudo systemctl status yuki-bot` на GCP покаже `active (running)`, зупини старий процес бота на попередній VM, щоб уникнути `Conflict: terminated by other getUpdates request`.

## Керування сервісом
```bash
sudo systemctl status yuki-bot
sudo journalctl -u yuki-bot -f
sudo systemctl restart yuki-bot
sudo systemctl stop yuki-bot
```
