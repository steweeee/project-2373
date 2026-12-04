#!/usr/bin/env bash
# Смена консольного шрифта дашборда на tty1.
set -euo pipefail

FONT="${1:-}"

usage() {
  cat <<'EOF'
Использование: set-font.sh <font>
             set-font.sh --list

Кандидаты (размер экрана на 1024x768):
  CyrAsia-Fixed16          8x16  128x48  классический
  CyrAsia-TerminusBold16   8x16  128x48  жирный Terminus
  CyrSlav-VGA16            8x16  128x48  VGA-стиль
  CyrAsia-Fixed18          8x18  128x42  крупнее, классический
  CyrAsia-Terminus20x10   10x20  102x38  крупнее
  CyrAsia-Terminus24x12   12x24   85x32  ещё крупнее
  CyrAsia-Terminus28x14   14x28   73x27  максимальный
  FullCyrAsia-Terminus16   8x16  128x48  расширенный набор глифов
  CyrSlav-Terminus16       8x16  128x48  альтернативные кириллические формы
EOF
}

if [ "$FONT" = "--list" ] || [ -z "$FONT" ]; then
  usage
  [ "$FONT" = "--list" ] && exit 0 || exit 2
fi

if [ ! -f "/usr/share/consolefonts/$FONT.psf.gz" ]; then
  echo "Шрифт не найден: /usr/share/consolefonts/$FONT.psf.gz" >&2
  usage >&2
  exit 1
fi

printf 'DASHBOARD_FONT=%s\n' "$FONT" > /etc/default/project2373-dashboard
chmod 644 /etc/default/project2373-dashboard
setfont -C /dev/tty1 "$FONT" 2>/dev/null || true
systemctl restart project2373-dashboard
echo "Шрифт дашборда: $FONT"
stty -F /dev/tty1 size 2>/dev/null || true
