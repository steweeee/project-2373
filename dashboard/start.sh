#!/bin/sh
# Запуск дашборда на tty1 с выбранным консольным шрифтом.
. /etc/default/project2373-dashboard 2>/dev/null || true
FONT="${DASHBOARD_FONT:-CyrAsia-Terminus16}"
setfont -C /dev/tty1 "$FONT" 2>/dev/null || true
exec /usr/bin/python3 /opt/project2373/dashboard/dashboard.py --service --interval 2
