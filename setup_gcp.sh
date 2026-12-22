#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${1:-$HOME/yuki_bot}"
SERVICE_NAME="yuki-bot"
RUN_USER="${SUDO_USER:-$USER}"

echo "=== Налаштування @ubiccoo_bot у ${APP_DIR} ==="
mkdir -p "$APP_DIR"
cd "$APP_DIR"

# 1. Системні залежності
if command -v apt-get >/dev/null 2>&1; then
  sudo apt-get update -y
  sudo apt-get install -y python3 python3-venv python3-pip
fi

# 2. Python venv + пакети
if [ ! -d "$APP_DIR/.venv" ]; then
  python3 -m venv "$APP_DIR/.venv"
fi
"$APP_DIR/.venv/bin/pip" install --upgrade pip
"$APP_DIR/.venv/bin/pip" install -r "$APP_DIR/requirements.txt"

# 3. Перевірка .env (без виводу токена в консоль)
if [ ! -f "$APP_DIR/.env" ]; then
  echo ""
  read -r -s -p "Встав BOT_TOKEN від @BotFather (ввід приховано): " BOT_TOKEN_INPUT
  echo ""
  read -r -p "ADMIN_ID [454891549]: " ADMIN_ID_INPUT
  ADMIN_ID_INPUT="${ADMIN_ID_INPUT:-454891549}"
  read -r -p "LOGS_CHAT_ID [-1004460874413]: " LOGS_CHAT_ID_INPUT
  LOGS_CHAT_ID_INPUT="${LOGS_CHAT_ID_INPUT:--1004460874413}"

  (
    umask 077
    cat > "$APP_DIR/.env" <<ENVEOF
BOT_TOKEN=${BOT_TOKEN_INPUT}
ADMIN_ID=${ADMIN_ID_INPUT}
LOGS_CHAT_ID=${LOGS_CHAT_ID_INPUT}
ENVEOF
  )
fi
chmod 600 "$APP_DIR/.env"

# 4. BASE_DIR у bot.py визначається автоматично через Path(__file__).resolve().parent

# 5. systemd-сервіс (автозапуск 24/7 + перезапуск при падінні)
sudo tee "/etc/systemd/system/${SERVICE_NAME}.service" >/dev/null <<SVCEOF
[Unit]
Description=Yuki Ubiccoo Telegram Bot (@ubiccoo_bot)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=${RUN_USER}
WorkingDirectory=${APP_DIR}
ExecStart=${APP_DIR}/.venv/bin/python3 ${APP_DIR}/bot.py
Restart=always
RestartSec=5
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
SVCEOF

sudo systemctl daemon-reload
sudo systemctl enable --now "${SERVICE_NAME}"

echo ""
echo "=== ГОТОВО! Статус сервісу ==="
sudo systemctl status "${SERVICE_NAME}" --no-pager -l
echo ""
echo "Корисні команди:"
echo "  Логи наживо:     sudo journalctl -u ${SERVICE_NAME} -f"
echo "  Перезапуск:      sudo systemctl restart ${SERVICE_NAME}"
echo "  Зупинити:        sudo systemctl stop ${SERVICE_NAME}"
