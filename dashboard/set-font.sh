#!/usr/bin/env bash
# Switch the dashboard console font on tty1.
set -euo pipefail

FONT="${1:-}"

usage() {
  cat <<'EOF'
Usage: set-font.sh <font>
       set-font.sh --list

Candidates (screen size on 1024x768):
  Lat15-Fixed16            8x16  128x48  classic bitmap
  Lat15-VGA16              8x16  128x48  VGA style
  Lat15-TerminusBoldVGA16  8x16  128x48  bold VGA
  Lat15-TerminusBold16     8x16  128x48  bold
  Lat15-Fixed18            8x18  128x42  larger classic
  Lat15-Terminus20x10     10x20  102x38  larger
  Lat15-Terminus24x12     12x24   85x32  larger still
  Lat15-Terminus28x14     14x28   73x27  maximum
  Lat15-VGA28x16          14x28   73x27  large VGA
EOF
}

if [ "$FONT" = "--list" ] || [ -z "$FONT" ]; then
  usage
  if [ "$FONT" = "--list" ]; then exit 0; else exit 2; fi
fi

if [ ! -f "/usr/share/consolefonts/$FONT.psf.gz" ]; then
  echo "Font not found: /usr/share/consolefonts/$FONT.psf.gz" >&2
  usage >&2
  exit 1
fi

printf 'DASHBOARD_FONT=%s\n' "$FONT" > /etc/default/project2373-dashboard
chmod 644 /etc/default/project2373-dashboard
setfont -C /dev/tty1 "$FONT" 2>/dev/null || true
systemctl restart project2373-dashboard
echo "Dashboard font: $FONT"
stty -F /dev/tty1 size 2>/dev/null || true
