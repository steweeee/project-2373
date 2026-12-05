#!/bin/sh
# Start the dashboard on tty1 with the selected font.
. /etc/default/project2373-dashboard 2>/dev/null || true
FONT="${DASHBOARD_FONT:-Lat15-Fixed16}"
setfont -C /dev/tty1 "$FONT" 2>/dev/null || true
exec /usr/bin/python3 /opt/project2373/dashboard/dashboard.py --service --interval 2
