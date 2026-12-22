# Запуск `@ubiccoo_bot` 24/7 на Google Cloud (`e2-micro`, Always Free — \$0)

## Крок 1. Створення або перевірка VM
1. Відкрий [Google Cloud Console → Compute Engine → VM instances](https://console.cloud.google.com/compute/instances?utm_source=antigravity).
2. Існуюча VM: **`yuki-bot`** (проєкт `ubiccoo-pool-2`, зона `us-central1-a`, `e2-micro`, Ubuntu 24.04 LTS).
3. Для нової VM Always Free (\$0):
   - **Region:** `us-central1`, `us-west1` або `us-east1`.
   - **Machine type:** `e2-micro` (2 vCPU shared, 1 GB RAM).
   - **Boot disk:** Ubuntu 24.04 LTS, **Standard persistent disk** (не Balanced/SSD), **30 GB**.
   - **Firewall:** відкривати порти не потрібно (бот працює через polling).

> **Важливо:** Після того як `yuki-bot` на GCP покаже `active (running)`, обов’язково **зупини** старий процес бота на попередній VM, інакше Telegram повертатиме `Conflict: terminated by other getUpdates request`.

## Крок 2. Деплой із GitHub у 1 команду
Підключись до VM по SSH (кнопка **SSH** у консолі або `gcloud compute ssh yuki-bot --project="ubiccoo-pool-2" --zone="us-central1-a" --quiet`) і виконай:

```bash
git clone https://github.com/frostkillpremium1-jpg/ubiccoo-yuki-bot.git ~/yuki_bot && chmod +x ~/yuki_bot/setup_gcp.sh && bash ~/yuki_bot/setup_gcp.sh ~/yuki_bot
```

> Оскільки репозиторій приватний, `git clone` попросить username (`frostkillpremium1-jpg`) і GitHub Personal Access Token (з правом `Contents: Read`) або можна використати SSH Deploy Key.

Коли скрипт попросить `BOT_TOKEN`, встав токен від **`@BotFather`** (ввід приховано). За замовчуванням підставляться `ADMIN_ID=454891549` і `LOGS_CHAT_ID=-1004460874413`.

Скрипт встановить Python `venv` та `aiogram`, створить `.env` (`chmod 600`), налаштує `systemd`-сервіс `yuki-bot` і запустить бота **24/7**.

## Оновлення з GitHub
```bash
git -C ~/yuki_bot pull && ~/yuki_bot/.venv/bin/pip install -r ~/yuki_bot/requirements.txt && sudo systemctl restart yuki-bot
```

## Корисні команди на VM
```bash
# Статус сервісу
sudo systemctl status yuki-bot

# Логи наживо
sudo journalctl -u yuki-bot -f

# Перезапуск / зупинка
sudo systemctl restart yuki-bot
sudo systemctl stop yuki-bot
```
