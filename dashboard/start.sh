#!/bin/sh
# Запуск дашборда на tty1 с фиксированным шрифтом.
setfont -C /dev/tty1 CyrAsia-Fixed16 2>/dev/null || true
exec /usr/bin/python3 /opt/project2373/dashboard/dashboard.py --service --interval 2
