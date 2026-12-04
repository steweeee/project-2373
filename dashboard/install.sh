#!/usr/bin/env bash
# Установка CLI-дашборда PROJECT 2373 на целевой ThinkPad.
# Запускать от root на самой цели.
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "Нужен root." >&2
  exit 1
fi

SRC="$(cd "$(dirname "$0")" && pwd)"
DST="/opt/project2373/dashboard"

# Кириллица на консоли: UTF-8 + шрифт с кириллицей.
if [ -f /usr/share/consolefonts/CyrAsia-Terminus16.psf.gz ] && command -v setupcon >/dev/null 2>&1; then
  if ! grep -q '^CODESET="CyrAsia"' /etc/default/console-setup 2>/dev/null; then
    cp -a /etc/default/console-setup /etc/default/console-setup.bak-2373 2>/dev/null || true
    sed -i 's/^CODESET=.*/CODESET="CyrAsia"/; s/^FONTFACE=.*/FONTFACE="Fixed"/; s/^FONTSIZE=.*/FONTSIZE="16"/' /etc/default/console-setup
    setupcon --force 2>/dev/null || true
  fi
fi

python3 -c 'import curses' 2>/dev/null || {
  echo "Не найден python3-curses. Установите python3 и модуль curses." >&2
  exit 1
}

install -d -m 755 "$DST"
install -m 755 "$SRC/dashboard.py" "$DST/dashboard.py"
install -m 755 "$SRC/start.sh" "$DST/start.sh"
install -m 644 "$SRC/tasks.json" "$DST/tasks.json"
install -m 644 "$SRC/project2373-dashboard.service" /etc/systemd/system/project2373-dashboard.service

# Убрать остатки прежнего переключателя шрифтов.
rm -f "$DST/set-font.sh" /etc/default/project2373-dashboard

systemctl daemon-reload
systemctl enable project2373-dashboard.service
systemctl restart project2373-dashboard.service

echo "Дашборд установлен и запущен на tty1."
echo "Проверка: systemctl status project2373-dashboard --no-pager"
echo "Снимок:  python3 $DST/dashboard.py --once"
echo "Отключить: systemctl disable --now project2373-dashboard; systemctl start getty@tty1"
