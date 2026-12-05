# CLI-дашборд PROJECT 2373

Лёгкий полноэкранный дашборд для tty1 целевого ThinkPad. Интерфейс — на
английском; данные задач в `tasks.json` тоже английские. Показывает железо,
систему, прошивку, SMART, питание, сеть и задачи дорожной карты. Обновляется
каждые 2 секунды; часы — каждую секунду.

Зависимости: Python 3 (stdlib, `curses`), `smartctl`, `systemd`. Внешние
библиотеки и сеть не используются.

## Что на экране

- **HARDWARE:** CPU, frequency, load average, RAM/swap, SSD (life, temperature,
  SMART, hours, realloc), battery (charge, wear, AC), temperature and fan.
- **SYSTEM / FIRMWARE:** Debian, kernel, architecture, BIOS/EC, board, disk,
  Ethernet/WLAN, SSH sessions, failed units, APT, NTP, uptime.
- **TASKS:** M0–M8 with progress and notes from `tasks.json`.
- **CURRENT:** active operation or the `current` string; during
  `dd if=/dev/sda` it shows live progress from `/proc/<pid>/io`.
- **DETAILS:** SMART attributes, power, disk, RAM, backup status.

Консоль tty1 имеет размер 128×48; дашборд адаптируется к 80×24 и широкому
SSH-терминалу. На Linux-консоли используется ASCII-рамка, на SSH — Unicode.

## Установка

На цели от root:

```bash
bash install.sh
```

Скрипт копирует файлы в `/opt/project2373/dashboard`, ставит systemd-службу
`project2373-dashboard` на tty1 и включает её в автозапуск. `getty@tty1`
останавливается; SSH и tty2–tty6 остаются доступны.

Для английского интерфейса `install.sh` при необходимости переключает консоль
на `CODESET="Lat15"`, `FONTFACE="Fixed"`, `FONTSIZE="16"` и выполняет
`setupcon`; исходный файл сохраняется как
`/etc/default/console-setup.bak-2373`. Служба загружает на tty1 выбранный
латинский шрифт (по умолчанию `Lat15-Fixed16`).

Перед установкой можно посмотреть снимок без запуска службы:

```bash
python3 dashboard.py --once
python3 dashboard.py --json
```

## Управление

- `q` — выход (только в интерактивном режиме; в службе `q` отключён).
- `r` — принудительно обновить данные.
- `f` — следующий шрифт, `F` — предыдущий. Выбор сохраняется в
  `/etc/default/project2373-dashboard`; во время `dd` шрифт меняется, но не
  сохраняется.
- В режиме `--service` `q` отключён, `f`/`F` работают с клавиатуры tty1.

## Шрифт

Доступны латинские консольные шрифты с разным характером и размером:

| Шрифт | Стиль | Экран |
|---|---|---|
| `Lat15-Fixed16` | классический растровый | 128×48 |
| `Lat15-VGA16` | VGA-стиль | 128×48 |
| `Lat15-TerminusBoldVGA16` | жирный VGA | 128×48 |
| `Lat15-TerminusBold16` | жирный Terminus | 128×48 |
| `Lat15-Fixed18` | крупный классический | 128×42 |
| `Lat15-Terminus20x10` | крупный | 102×38 |
| `Lat15-Terminus24x12` | ещё крупнее | 85×32 |
| `Lat15-Terminus28x14` | максимальный | 73×27 |
| `Lat15-VGA28x16` | крупный VGA | 73×27 |

Перебор — клавишей `f`, назад — `F`. Прямой выбор:

```bash
/opt/project2373/dashboard/set-font.sh Lat15-VGA16
/opt/project2373/dashboard/set-font.sh --list
```

На узких экранах дашборд автоматически переходит в одноколоночный режим,
скрывает панель деталей и сокращает список задач.

## Задачи и прогресс

`tasks.json` — обычный JSON. Поля:

- `current` — строка «текущее»;
- `backup` — состояние компактного/полного образа и проверки восстановления;
- `tasks[]` — `id`, `name`, `progress` (0–100), `status`
  (`active`/`planned`/`research`), `note`.

Файл читается при изменении mtime; перезапуск не нужен. Прогресс — оценка,
а не измеренная метрика.

## Источники данных

- `/proc/cpuinfo`, `/proc/meminfo`, `/proc/stat`, `/proc/uptime`, `/proc/<pid>/io`
- `/sys/class/dmi/id/*`, `/sys/class/thermal`, `/sys/class/hwmon`
- `/sys/class/power_supply/BAT0`, `/sys/class/power_supply/AC`
- `/sys/class/net/enp2s1`, `/sys/class/net/wlp2s2`
- `smartctl -j -H -A -i /dev/sda` (раз в 60 с; при активном `dd` — из кэша)
- `systemctl --failed`, `timedatectl`, `who`, `apt-get -s upgrade` (кэш)

`smartctl` и `apt-get` не запускаются во время `dd if=/dev/sda`, чтобы не
мешать полному образу.

## Приватность

Дашборд не выводит IP, MAC, серийные номера, UUID и имена пользователей.
Показываются только модели, версии, состояния и обезличенные метрики.

## Отключение и восстановление

```bash
systemctl disable --now project2373-dashboard
systemctl start getty@tty1
# если install.sh менял шрифт:
cp /etc/default/console-setup.bak-2373 /etc/default/console-setup 2>/dev/null || true
setupcon
```

Если служба не запускается, смотрите журнал:

```bash
journalctl -u project2373-dashboard -n 50 --no-pager
```

SSH-доступ при этом не затрагивается.
