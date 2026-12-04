#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PROJECT 2373 — компактный CLI-дашборд для целевого ThinkPad.

Только стандартная библиотека Python 3. Читает локальные /proc, /sys,
smartctl и systemd; ничего не изменяет. Рассчитан на tty1 128x48,
но адаптируется к 80x24 и широкому SSH-терминалу.

Режимы:
  dashboard.py                 интерактивный curses-дашборд
  dashboard.py --service       то же для systemd (q не завершает)
  dashboard.py --once          текстовый снимок и выход
  dashboard.py --json          JSON-снимок и выход
"""

from __future__ import annotations

import argparse
import curses
import json
import locale
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from collections import deque
from pathlib import Path

VERSION = "1.0"
DISK = "/dev/sda"
ETH = "enp2s1"
WLAN = "wlp2s2"
DEFAULT_TASKS = Path(__file__).resolve().with_name("tasks.json")
FONT_CONF = Path("/etc/default/project2373-dashboard")
FONT_CYCLE = [
    "CyrAsia-Terminus16",
    "CyrAsia-Fixed16",
    "CyrSlav-VGA16",
    "CyrAsia-TerminusBold16",
    "CyrAsia-Fixed18",
    "CyrAsia-Terminus20x10",
    "CyrAsia-Terminus24x12",
    "CyrAsia-Terminus28x14",
    "FullCyrAsia-Terminus16",
    "CyrSlav-Terminus16",
]


# --------------------------------------------------------------------------
# утилиты
# --------------------------------------------------------------------------

def read(path, default=""):
    try:
        return Path(path).read_text(errors="replace").strip()
    except OSError:
        return default


def read_int(path, default=None):
    try:
        return int(read(path))
    except (TypeError, ValueError):
        return default


def run(cmd, timeout=5.0):
    try:
        r = subprocess.run(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, timeout=timeout,
        )
        return r.returncode, r.stdout.strip(), r.stderr.strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 127, "", str(exc)


def human_bytes(n):
    n = float(n)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if abs(n) < 1024.0 or unit == "TiB":
            return f"{n:.1f} {unit}" if unit != "B" else f"{int(n)} B"
        n /= 1024.0


def uptime_str(seconds):
    seconds = int(max(0, seconds))
    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes = rem // 60
    return f"{days}d {hours:02d}:{minutes:02d}" if days else f"{hours}h {minutes:02d}m"


def pct(part, total):
    return 0.0 if not total else max(0.0, min(100.0, part / total * 100.0))


def shorten(text, limit):
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: max(0, limit - 1)] + "…"


def model_pretty(model):
    model = (model or "").strip()
    if len(model) == 7 and model.isalnum():
        return f"{model[:4]}-{model[4:]}"
    return model


def detect_unicode(force_ascii, force_unicode):
    if force_ascii:
        return False
    if force_unicode:
        return True
    if os.environ.get("TERM") == "linux":
        return False
    enc = (locale.getpreferredencoding(False) or "").upper()
    return "UTF-8" in enc or "UTF8" in enc


def _sigterm(_signum, _frame):
    raise KeyboardInterrupt


def read_font():
    try:
        for line in FONT_CONF.read_text(encoding="utf-8").splitlines():
            if line.startswith("DASHBOARD_FONT="):
                return line.split("=", 1)[1].strip().strip("\"'")
    except OSError:
        pass
    return FONT_CYCLE[0]


def write_font(font):
    try:
        FONT_CONF.parent.mkdir(parents=True, exist_ok=True)
        temporary = FONT_CONF.with_suffix(".tmp")
        temporary.write_text(f"DASHBOARD_FONT={font}\n", encoding="utf-8")
        os.replace(temporary, FONT_CONF)
        return True
    except OSError:
        return False


def set_console_font(font):
    setfont = shutil.which("setfont") or "/usr/bin/setfont"
    try:
        result = subprocess.run(
            [setfont, "-C", "/dev/tty1", font],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5.0,
        )
        return result.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


# --------------------------------------------------------------------------
# сбор данных
# --------------------------------------------------------------------------

class Data:
    def __init__(self, tasks_path: Path):
        self.tasks_path = tasks_path
        self.disk_size = read_int("/sys/block/sda/size", 0) * 512
        self.static = self._static()
        self.hwmon = self.static.pop("hwmon", {})
        self.cache = {}
        self.load_hist = deque(maxlen=30)
        self.temp_hist = deque(maxlen=30)
        self.dd_prev = None
        self.tasks_mtime = None
        self.tasks = self._load_tasks()
        self.snapshot = {}

    # ---- статические сведения ----
    def _static(self):
        dmi = lambda name, default="?": read(f"/sys/class/dmi/id/{name}", default)
        dmesg = run(["dmesg"], timeout=2.0)[1]

        cpu_model = ""
        flags = ""
        for line in read("/proc/cpuinfo").splitlines():
            if line.lower().startswith("model name"):
                cpu_model = line.split(":", 1)[1].strip()
            elif line.lower().startswith("flags"):
                flags = line.split(":", 1)[1].strip()

        match = re.search(r"Pentium\(R\) M processor (\d+)MHz", cpu_model)
        if match:
            cpu_short = f"Pentium M {int(match.group(1)) / 1000:.2f}GHz"
        else:
            cpu_short = shorten(cpu_model or "CPU", 26)

        product_name = dmi("product_name")
        product_version = dmi("product_version").strip()
        product_short = f"{product_version.replace('ThinkPad ', '')} {model_pretty(product_name)}".strip()

        bios_version = re.sub(r"\s+\)", ")", dmi("bios_version")).strip()
        debian = (read("/etc/debian_version", "?") or "?").splitlines()[0]
        if not self.disk_size:
            self.disk_size = 240057409536

        hwmon = {}
        for path in Path("/sys/class/hwmon").glob("hwmon*"):
            name = read(path / "name")
            if name:
                hwmon[name] = path

        return {
            "cpu_model": cpu_model,
            "cpu_short": cpu_short,
            "cpu_flags": flags,
            "product_version": product_version,
            "product_name": product_name,
            "product_short": product_short,
            "model_raw": product_name,
            "model_pretty": model_pretty(product_name),
            "board": dmi("board_name"),
            "bios_vendor": dmi("bios_vendor"),
            "bios_version": bios_version,
            "bios_date": dmi("bios_date"),
            "ec": "unknown" if "EC unknown" in dmesg else "н/д",
            "fw_warning": "Outdated ThinkPad BIOS/EC firmware" in dmesg,
            "debian": debian,
            "kernel": os.uname().release,
            "arch": os.uname().machine,
            "hwmon": hwmon,
            "eth": ETH,
            "wlan": WLAN,
        }

    # ---- кэш с TTL ----
    def _cached(self, key, ttl, fn, force=False):
        now = time.monotonic()
        item = self.cache.get(key)
        if force or item is None or now - item[0] >= ttl:
            try:
                value = fn()
            except Exception as exc:  # noqa: BLE001 - дашборд не должен падать
                value = {"error": str(exc)[:90]}
            self.cache[key] = (now, value)
            return value
        return item[1]

    # ---- задачи ----
    def _load_tasks(self):
        fallback = {
            "updated": "—",
            "current": "tasks.json недоступен",
            "tasks": [],
            "backup": {},
        }
        try:
            stat = self.tasks_path.stat()
            if self.tasks_mtime == stat.st_mtime and self.tasks:
                return self.tasks
            data = json.loads(self.tasks_path.read_text(encoding="utf-8"))
            self.tasks_mtime = stat.st_mtime
            self.tasks = data
            return data
        except (OSError, ValueError, TypeError):
            self.tasks = fallback
            return fallback

    # ---- быстрые показатели ----
    def _mem(self):
        info = {}
        for line in read("/proc/meminfo").splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                try:
                    info[key] = int(value.strip().split()[0])
                except (ValueError, IndexError):
                    pass
        total = info.get("MemTotal", 0) / 1048576.0
        available = info.get("MemAvailable", 0) / 1048576.0
        swap_total = info.get("SwapTotal", 0) / 1048576.0
        swap_free = info.get("SwapFree", 0) / 1048576.0
        used = max(0.0, total - available)
        swap_used = max(0.0, swap_total - swap_free)
        return {
            "total": total,
            "used": used,
            "available": available,
            "used_pct": pct(used, total),
            "swap_total": swap_total,
            "swap_used": swap_used,
            "swap_pct": pct(swap_used, swap_total),
        }

    def _battery(self):
        base = Path("/sys/class/power_supply/BAT0")
        energy_now = (read_int(base / "energy_now", 0) or 0) / 1e6
        energy_full = (read_int(base / "energy_full", 0) or 0) / 1e6
        design = (read_int(base / "energy_full_design", 0) or 0) / 1e6
        power = (read_int(base / "power_now", 0) or 0) / 1e6
        voltage = (read_int(base / "voltage_now", 0) or 0) / 1e6
        capacity = read_int(base / "capacity", 0) or 0
        wear = 100.0 - (energy_full / design * 100.0) if design else 0.0
        return {
            "now": energy_now,
            "full": energy_full,
            "design": design,
            "power": power,
            "voltage": voltage,
            "pct": capacity,
            "status": read(base / "status", "?"),
            "ac": read_int("/sys/class/power_supply/AC/online", 0) == 1,
            "wear": max(0.0, min(100.0, wear)),
        }

    def _net(self):
        return {
            "eth": read(f"/sys/class/net/{ETH}/operstate", "?"),
            "speed": read_int(f"/sys/class/net/{ETH}/speed", 0) or 0,
            "wlan": read(f"/sys/class/net/{WLAN}/operstate", "?"),
        }

    def _disk(self):
        try:
            stat = os.statvfs("/")
            total = stat.f_blocks * stat.f_frsize / 1073741824.0
            free = stat.f_bfree * stat.f_frsize / 1073741824.0
        except OSError:
            total = free = 0.0
        used = max(0.0, total - free)
        return {"total": total, "used": used, "free": free, "pct": pct(used, total)}

    def _failed(self):
        code, out, err = run(["systemctl", "--failed", "--no-legend", "--plain"], timeout=4.0)
        lines = [line for line in out.splitlines() if line.strip()]
        return {"count": len(lines), "error": err if code not in (0, 1) else ""}

    def _ntp(self):
        code, out, _ = run(["timedatectl", "show", "-p", "NTPSynchronized", "--value"], timeout=4.0)
        if code != 0:
            return {"ok": None}
        return {"ok": out.strip().lower() == "yes"}

    def _who(self):
        code, out, _ = run(["who"], timeout=2.0)
        return {"count": len([line for line in out.splitlines() if line.strip()])}

    def _apt(self):
        code, out, err = run(["apt-get", "-s", "upgrade"], timeout=25.0)
        match = re.search(r"^(\d+) upgraded", out, re.MULTILINE)
        if match:
            return {"pending": int(match.group(1))}
        return {"pending": None, "error": (err or out or "apt: нет данных")[:90]}

    def _smart(self):
        smartctl = shutil.which("smartctl") or "/usr/sbin/smartctl"
        code, out, err = run([smartctl, "-j", "-H", "-A", "-i", DISK], timeout=8.0)
        if not out:
            return {"error": (err or "smartctl: нет данных")[:90]}
        try:
            payload = json.loads(out)
        except ValueError:
            return {"error": "smartctl: неверный JSON"}

        table = {
            item["id"]: item
            for item in payload.get("ata_smart_attributes", {}).get("table", [])
            if "id" in item
        }

        def attr(number, default=0):
            item = table.get(number)
            try:
                return int(item["raw"]["value"])
            except (KeyError, TypeError, ValueError):
                return default

        passed = payload.get("smart_status", {}).get("passed")
        temperature = payload.get("temperature", {}).get("current")
        if temperature is None:
            temperature = attr(194, 0)
        model = payload.get("model_name") or "SSD"
        model_short = model.replace("KINGSTON ", "")
        return {
            "model": model,
            "model_short": shorten(model_short, 16),
            "fw": payload.get("firmware_version") or "?",
            "passed": passed,
            "temp": temperature,
            "life": attr(231, 100),
            "hours": attr(9, 0),
            "cycles": attr(12, 0),
            "realloc": attr(5, attr(196, 0)),
            "crc": attr(199, attr(218, 0)),
            "unsafe": attr(192, 0),
            "writes": attr(241, 0),
            "reads": attr(242, 0),
        }

    def _dd(self):
        """Прогресс dd if=/dev/sda по /proc/<pid>/io."""
        now = time.monotonic()
        found = None
        for proc in Path("/proc").iterdir():
            if not proc.name.isdigit():
                continue
            try:
                raw = (proc / "cmdline").read_bytes().split(b"\0")
            except OSError:
                continue
            if not raw or not raw[0]:
                continue
            if os.path.basename(raw[0].decode(errors="ignore")) != "dd":
                continue
            args = [part.decode(errors="ignore") for part in raw[1:]]
            if not any(part == "if=/dev/sda" or part.startswith("if=/dev/sda") for part in args):
                continue
            try:
                io = {}
                for line in (proc / "io").read_text().splitlines():
                    if ": " in line:
                        key, value = line.split(": ", 1)
                        io[key] = int(value)
                read_bytes = max(io.get("read_bytes", 0), io.get("rchar", 0))
            except (OSError, ValueError):
                read_bytes = 0
            found = (proc.name, read_bytes)
            break

        if not found:
            self.dd_prev = None
            return {"active": False, "percent": 0.0, "rate": 0.0, "bytes": 0}

        pid, read_bytes = found
        rate = 0.0
        if self.dd_prev and self.dd_prev[0] == pid and now > self.dd_prev[2]:
            delta = now - self.dd_prev[2]
            if delta > 0:
                rate = max(0.0, (read_bytes - self.dd_prev[1]) / delta)
        self.dd_prev = (pid, read_bytes, now)
        percent = pct(read_bytes, self.disk_size) if self.disk_size else 0.0
        return {"active": True, "percent": percent, "rate": rate, "bytes": read_bytes}

    # ---- полный снимок ----
    def sample(self, force=False):
        dd = self._dd()
        mem = self._mem()
        battery = self._battery()
        net = self._net()
        disk = self._disk()

        load = os.getloadavg()[0] if hasattr(os, "getloadavg") else 0.0
        freq = (read_int("/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq", 0) or 0) / 1000.0
        if not freq:
            match = re.search(r"cpu MHz\s*:\s*([\d.]+)", read("/proc/cpuinfo"))
            freq = float(match.group(1)) if match else 0.0

        hwmon = self.hwmon
        acpitz = hwmon.get("acpitz")
        thinkpad = hwmon.get("thinkpad")
        temperature = (read_int(acpitz / "temp1_input", 0) or 0) / 1000.0 if acpitz else 0.0
        if not temperature:
            temperature = (read_int("/sys/class/thermal/thermal_zone0/temp", 0) or 0) / 1000.0
        fan = read_int(thinkpad / "fan1_input", 0) if thinkpad else 0

        if dd["active"]:
            smart = self.cache.get("smart", (0, {"error": "dd активен"}))[1]
            apt = self.cache.get("apt", (0, {"pending": None, "error": "dd активен"}))[1]
        else:
            smart = self._cached("smart", 60.0, self._smart, force)
            apt = self._cached("apt", 900.0, self._apt, force)

        failed = self._cached("failed", 30.0, self._failed, force)
        ntp = self._cached("ntp", 60.0, self._ntp, force)
        who = self._cached("who", 30.0, self._who, force)

        self.load_hist.append(load)
        self.temp_hist.append(temperature)

        uptime_raw = read("/proc/uptime", "0").split()
        uptime_seconds = float(uptime_raw[0]) if uptime_raw else 0.0

        self.snapshot = {
            "static": self.static,
            "cpu": {"load": load, "freq": freq},
            "mem": mem,
            "battery": battery,
            "net": net,
            "disk": disk,
            "temp": {"cpu": temperature, "fan": fan or 0},
            "smart": smart,
            "sys": {
                "failed": failed.get("count", 0),
                "ntp": ntp.get("ok"),
                "apt": apt.get("pending"),
                "ssh": who.get("count", 0),
                "uptime": uptime_str(uptime_seconds),
            },
            "dd": dd,
            "tasks": self._load_tasks(),
            "hist_load": list(self.load_hist),
            "hist_temp": list(self.temp_hist),
        }
        return self.snapshot


# --------------------------------------------------------------------------
# отрисовка
# --------------------------------------------------------------------------

class View:
    def __init__(self, screen, unicode_mode, color, service, interval):
        self.scr = screen
        self.uni = unicode_mode
        self.color = color
        self.service = service
        self.interval = interval
        self.notice_text = ""
        self.notice_until = 0.0
        self.h, self.w = screen.getmaxyx()
        if color:
            try:
                curses.start_color()
                try:
                    curses.use_default_colors()
                    background = -1
                except curses.error:
                    background = curses.COLOR_BLACK
                for number, fg in (
                    (1, curses.COLOR_CYAN),
                    (2, curses.COLOR_GREEN),
                    (3, curses.COLOR_YELLOW),
                    (4, curses.COLOR_RED),
                    (5, curses.COLOR_MAGENTA),
                    (6, curses.COLOR_BLUE),
                    (7, curses.COLOR_WHITE),
                ):
                    curses.init_pair(number, fg, background)
            except curses.error:
                self.color = False

    # ---- примитивы ----
    def attr(self, pair=7, bold=False, dim=False):
        value = curses.color_pair(pair) if self.color else 0
        if bold:
            value |= curses.A_BOLD
        if dim:
            value |= curses.A_DIM
        return value

    def put(self, y, x, text, attr=0):
        if y < 0 or y >= self.h or x < 0 or x >= self.w:
            return
        try:
            self.scr.addnstr(y, x, str(text), self.w - x, attr)
        except curses.error:
            pass

    def segs(self, y, x, parts, end=None):
        if end is None:
            end = self.w - 1
        for text, attr in parts:
            if text is None or text == "":
                continue
            if x >= end:
                break
            text = str(text)[: max(0, end - x)]
            self.put(y, x, text, attr)
            x += len(text)
        return x

    def bar(self, y, x, width, value, kind="use", end=None):
        if end is None:
            end = self.w - 1
        width = max(0, min(width, end - x - 2))
        if width <= 0:
            return x
        value = max(0.0, min(100.0, float(value)))
        fill = int(round(value / 100.0 * width))
        fill_char = "█" if self.uni else "#"
        empty_char = "░" if self.uni else "-"
        if kind == "charge":
            colour = 2 if value >= 50 else 3 if value >= 20 else 4
        elif kind == "progress":
            colour = 1
        else:
            colour = 2 if value < 70 else 3 if value < 85 else 4
        self.put(y, x, "[", self.attr(7, dim=True))
        self.put(y, x + 1, fill_char * fill, self.attr(colour, bold=True))
        self.put(y, x + 1 + fill, empty_char * (width - fill), self.attr(7, dim=True))
        self.put(y, x + 1 + width, "]", self.attr(7, dim=True))
        return x + width + 2

    def spark(self, values, width):
        chars = "▁▂▃▄▅▆▇█" if self.uni else ".:-=+*#@"
        values = list(values)[-width:]
        if not values:
            return " " * width
        low, high = min(values), max(values)
        if high == low:
            return chars[len(chars) // 2] * len(values)
        scale = (len(chars) - 1) / (high - low)
        return "".join(chars[int((value - low) * scale)] for value in values)

    def frame(self, y, x, height, width, title=""):
        if height < 2 or width < 4:
            return
        if self.uni:
            tl, tr, bl, br, hz, vt = "┌", "┐", "└", "┘", "─", "│"
        else:
            tl, tr, bl, br, hz, vt = "+", "+", "+", "+", "-", "|"
        self.put(y, x, tl + hz * (width - 2) + tr, self.attr(1))
        for row in range(y + 1, y + height - 1):
            self.put(row, x, vt, self.attr(1, dim=True))
            self.put(row, x + width - 1, vt, self.attr(1, dim=True))
        self.put(y + height - 1, x, bl + hz * (width - 2) + br, self.attr(1))
        if title:
            self.put(y, x + 2, f" {title} ", self.attr(1, bold=True))

    def sep(self, y, title):
        if self.uni:
            left, right, hz = "├", "┤", "─"
        else:
            left, right, hz = "+", "+", "-"
        self.put(y, 0, left + hz * (self.w - 2) + right, self.attr(1, dim=True))
        self.put(y, 2, f" {title} ", self.attr(1, bold=True))

    # ---- блоки ----
    def hw_lines(self, data, y, x, end):
        cpu = data["cpu"]
        mem = data["mem"]
        battery = data["battery"]
        smart = data["smart"]
        temp = data["temp"]

        load_colour = 4 if cpu["load"] > 1.5 else 3 if cpu["load"] > 0.8 else 2
        self.segs(
            y, x,
            [
                ("CPU  ", self.attr(7, dim=True)),
                (data["static"]["cpu_short"], self.attr(7)),
                ("  cur ", self.attr(7, dim=True)),
                (f"{cpu['freq']:.0f}MHz", self.attr(7)),
                ("  load ", self.attr(7, dim=True)),
                (f"{cpu['load']:.2f}", self.attr(load_colour, bold=True)),
                ("  ", self.attr(7)),
                (self.spark(data["hist_load"], 14), self.attr(2, dim=True)),
            ],
            end,
        )

        x2 = self.segs(y + 1, x, [("RAM  ", self.attr(7, dim=True))], end)
        x3 = self.bar(y + 1, x2, 12, mem["used_pct"], "use", end)
        self.segs(
            y + 1, x3,
            [(f" {mem['used_pct']:3.0f}%  {mem['used']:.1f}/{mem['total']:.1f} GiB  swap {mem['swap_used']:.1f}/{mem['swap_total']:.1f}", self.attr(7))],
            end,
        )

        if "error" in smart:
            self.segs(
                y + 2, x,
                [("SSD  ", self.attr(7, dim=True)), (shorten(smart["error"], 46), self.attr(4))],
                end,
            )
        else:
            passed = smart.get("passed")
            health = "PASSED" if passed is True else "FAILED" if passed is False else "н/д"
            health_colour = 2 if passed is True else 4 if passed is False else 3
            life = smart.get("life", 0)
            life_colour = 2 if life >= 80 else 3 if life >= 50 else 4
            temp_colour = 2 if smart.get("temp", 0) < 50 else 3 if smart.get("temp", 0) < 65 else 4
            self.segs(
                y + 2, x,
                [
                    ("SSD  ", self.attr(7, dim=True)),
                    (smart.get("model_short", "SSD"), self.attr(7)),
                    (f"  {life}%  ", self.attr(life_colour, bold=True)),
                    (f"{smart.get('temp', '?')}C  ", self.attr(temp_colour)),
                    (health + "  ", self.attr(health_colour, bold=True)),
                    (f"{smart.get('hours', '?')}h  realloc {smart.get('realloc', '?')}", self.attr(7, dim=True)),
                ],
                end,
            )

        x2 = self.segs(y + 3, x, [("BATT ", self.attr(7, dim=True))], end)
        x3 = self.bar(y + 3, x2, 12, battery["pct"], "charge", end)
        self.segs(
            y + 3, x3,
            [
                (f" {battery['pct']:3d}%  {battery['now']:.1f}/{battery['full']:.1f} Wh  ", self.attr(7)),
                (f"wear {battery['wear']:.0f}%  ", self.attr(3 if battery["wear"] > 50 else 7)),
                ("AC" if battery["ac"] else "BAT", self.attr(2 if battery["ac"] else 4, bold=True)),
            ],
            end,
        )

        temp_colour = 2 if temp["cpu"] < 55 else 3 if temp["cpu"] < 70 else 4
        self.segs(
            y + 4, x,
            [
                ("TEMP ", self.attr(7, dim=True)),
                (f"{temp['cpu']:.0f}C", self.attr(temp_colour, bold=True)),
                ("  fan ", self.attr(7, dim=True)),
                (f"{temp['fan']} RPM", self.attr(7)),
                ("  ", self.attr(7)),
                (self.spark(data["hist_temp"], 10), self.attr(2, dim=True)),
            ],
            end,
        )

    def sys_lines(self, data, y, x, end):
        static = data["static"]
        net = data["net"]
        sysinfo = data["sys"]
        disk = data["disk"]

        warning = "  !" if static["fw_warning"] else ""
        self.segs(
            y, x,
            [
                ("BIOS ", self.attr(7, dim=True)),
                (f"{static['bios_vendor']} {static['bios_version']}", self.attr(7)),
                (f"  {static['bios_date']}  EC ", self.attr(7, dim=True)),
                (static["ec"], self.attr(3 if static["ec"] == "unknown" else 7)),
                (warning, self.attr(3, bold=True)),
            ],
            end,
        )

        self.segs(
            y + 1, x,
            [
                ("Плата ", self.attr(7, dim=True)),
                (static["model_raw"], self.attr(7)),
                ("  |  диск ", self.attr(7, dim=True)),
                (f"{disk['used']:.1f}/{disk['total']:.0f} GiB ({disk['pct']:.0f}%)", self.attr(7)),
            ],
            end,
        )

        failed_colour = 4 if sysinfo["failed"] else 2
        self.segs(
            y + 2, x,
            [
                ("Сеть  ", self.attr(7, dim=True)),
                ("eth ", self.attr(7, dim=True)),
                (net["eth"], self.attr(2 if net["eth"] == "up" else 4)),
                (f" {net['speed']}Mb/s", self.attr(7)),
                ("  |  wlan ", self.attr(7, dim=True)),
                (net["wlan"], self.attr(2 if net["wlan"] == "up" else 7, dim=net["wlan"] != "up")),
                ("  |  SSH ", self.attr(7, dim=True)),
                (str(sysinfo["ssh"]), self.attr(7)),
            ],
            end,
        )

        apt = sysinfo["apt"]
        apt_text = "?" if apt is None else str(apt)
        apt_colour = 2 if apt == 0 else 3 if apt else 7
        ntp = sysinfo["ntp"]
        if ntp is True:
            ntp_text, ntp_colour = "да", 2
        elif ntp is False:
            ntp_text, ntp_colour = "нет", 4
        else:
            ntp_text, ntp_colour = "?", 7
        self.segs(
            y + 3, x,
            [
                ("APT ", self.attr(7, dim=True)),
                (apt_text, self.attr(apt_colour, bold=apt not in (0, None))),
                ("  |  NTP ", self.attr(7, dim=True)),
                (ntp_text, self.attr(ntp_colour)),
                ("  |  uptime ", self.attr(7, dim=True)),
                (sysinfo["uptime"], self.attr(7)),
            ],
            end,
        )

        self.segs(
            y + 4, x,
            [
                ("ОС  ", self.attr(7, dim=True)),
                (f"Debian {static['debian']}  {static['kernel']}  {static['arch']}", self.attr(7, dim=True)),
            ],
            end,
        )

    def task_lines(self, data, y, x, end, max_tasks, notes=True):
        tasks = data["tasks"].get("tasks", []) if isinstance(data["tasks"], dict) else []
        if not tasks:
            self.segs(y, x, [("tasks.json не найден или пуст", self.attr(4))], end)
            return

        for index, task in enumerate(tasks[:max_tasks]):
            row = y + index
            status = task.get("status", "planned")
            colour = 2 if status == "active" else 7
            dim = status in ("planned", "research")
            progress = int(task.get("progress", 0))
            self.segs(
                row, x,
                [
                    (f"{task.get('id', '--'):<2} ", self.attr(5, bold=True)),
                    (f"{shorten(task.get('name', '?'), 20):<20}", self.attr(colour, dim=dim)),
                    (" ", self.attr(7)),
                ],
                end,
            )
            x2 = x + 24
            x3 = self.bar(row, x2, 12, progress, "progress", end)
            self.segs(row, x3, [(f" {progress:3d}%", self.attr(colour, dim=dim))], end)
            if notes and task.get("note"):
                self.segs(row, x3 + 5, [(f"  {task['note']}", self.attr(7, dim=True))], end)

        if len(tasks) > max_tasks:
            self.segs(
                y + max_tasks, x,
                [("… остальные этапы скрыты", self.attr(7, dim=True))],
                end,
            )

    def details(self, data, y, x, end):
        static = data["static"]
        smart = data["smart"]
        battery = data["battery"]
        disk = data["disk"]
        mem = data["mem"]
        backup = data["tasks"].get("backup", {}) if isinstance(data["tasks"], dict) else {}

        middle = x + (end - x) // 2
        left_end = middle - 2
        right_x = middle + 2

        if "error" in smart:
            self.segs(y, x, [("SMART  ", self.attr(7, dim=True)), (shorten(smart["error"], 48), self.attr(4))], left_end)
        else:
            self.segs(y, x, [("SMART  ", self.attr(7, dim=True)), (smart.get("model", "?"), self.attr(7)), ("  FW ", self.attr(7, dim=True)), (smart.get("fw", "?"), self.attr(7))], left_end)
            self.segs(y + 1, x, [("life ", self.attr(7, dim=True)), (f"{smart.get('life', '?')}%", self.attr(2 if smart.get("life", 0) >= 80 else 3)), ("  temp ", self.attr(7, dim=True)), (f"{smart.get('temp', '?')}C", self.attr(7)), ("  ", self.attr(7)), ("PASSED" if smart.get("passed") else "FAILED", self.attr(2 if smart.get("passed") else 4, bold=True))], left_end)
            self.segs(y + 2, x, [("hours ", self.attr(7, dim=True)), (str(smart.get("hours", "?")), self.attr(7)), ("  cycles ", self.attr(7, dim=True)), (str(smart.get("cycles", "?")), self.attr(7))], left_end)
            self.segs(y + 3, x, [("realloc ", self.attr(7, dim=True)), (str(smart.get("realloc", "?")), self.attr(7)), ("  CRC ", self.attr(7, dim=True)), (str(smart.get("crc", "?")), self.attr(7)), ("  unsafe ", self.attr(7, dim=True)), (str(smart.get("unsafe", "?")), self.attr(7))], left_end)
            self.segs(y + 4, x, [("writes ", self.attr(7, dim=True)), (f"{smart.get('writes', '?')} GiB", self.attr(7)), ("  reads ", self.attr(7, dim=True)), (f"{smart.get('reads', '?')} GiB", self.attr(7))], left_end)

        self.segs(y, right_x, [("ПИТАНИЕ  ", self.attr(7, dim=True)), (f"design {battery['design']:.1f} Wh  full {battery['full']:.1f} Wh", self.attr(7))], end)
        self.segs(y + 1, right_x, [("now ", self.attr(7, dim=True)), (f"{battery['now']:.1f} Wh  {battery['pct']}%  ", self.attr(7)), (f"wear {battery['wear']:.0f}%  ", self.attr(3 if battery["wear"] > 50 else 7)), ("AC" if battery["ac"] else "BAT", self.attr(2 if battery["ac"] else 4, bold=True))], end)
        self.segs(y + 2, right_x, [("voltage ", self.attr(7, dim=True)), (f"{battery['voltage']:.2f} V", self.attr(7)), ("  power ", self.attr(7, dim=True)), (f"{battery['power']:.1f} W", self.attr(7))], end)
        self.segs(y + 3, right_x, [("ДИСК  ", self.attr(7, dim=True)), (f"{disk['used']:.1f}/{disk['total']:.0f} GiB ({disk['pct']:.0f}%)", self.attr(7))], end)
        self.segs(y + 4, right_x, [("RAM  ", self.attr(7, dim=True)), (f"{mem['used']:.1f}/{mem['total']:.1f} GiB  swap {mem['swap_used']:.1f}/{mem['swap_total']:.1f}", self.attr(7))], end)

        if backup:
            self.segs(y + 6, x, [("БЭКАП  ", self.attr(7, dim=True)), (f"компактный: {backup.get('compact', '—')}", self.attr(7))], end)
            self.segs(y + 7, x, [("       ", self.attr(7, dim=True)), (f"полный: {backup.get('full', '—')}  |  восстановление: {backup.get('restore', '—')}", self.attr(7, dim=True))], end)
        else:
            self.segs(y + 6, x, [("БЭКАП  ", self.attr(7, dim=True)), ("нет данных в tasks.json", self.attr(7, dim=True))], end)

        flags = static.get("cpu_flags", "")
        if flags:
            interesting = [flag for flag in ("mmx", "sse", "sse2", "pae", "nx", "lm", "vmx") if flag in flags.split()]
            self.segs(y + 8, x, [("CPU флаги  ", self.attr(7, dim=True)), (" ".join(interesting) or "—", self.attr(7, dim=True))], end)

    def current_line(self, data, y, x, end):
        dd = data["dd"]
        if dd["active"]:
            x2 = self.segs(y, x, [("ОБРАЗ dd  ", self.attr(5, bold=True))], end)
            x3 = self.bar(y, x2, 24, dd["percent"], "progress", end)
            self.segs(y, x3, [ (f" {dd['percent']:5.1f}%  {dd['rate'] / 1048576:5.1f} MiB/s", self.attr(5, bold=True))], end)
        else:
            current = data["tasks"].get("current", "—") if isinstance(data["tasks"], dict) else "—"
            self.segs(y, x, [(" " + current, self.attr(6))], end)

    def footer(self, y, x, end):
        if self.notice_text and time.time() < self.notice_until:
            self.segs(y, x, [(self.notice_text, self.attr(5, bold=True))], end)
            return
        separator = " · " if self.uni else "  |  "
        if self.service:
            text = f"f — шрифт{separator}обновление {self.interval:g} с{separator}q отключён"
        else:
            text = f"q — выход{separator}r — обновить{separator}f — шрифт"
        self.segs(y, x, [(text, self.attr(7, dim=True))], end)

    def set_notice(self, text, seconds=3.0):
        self.notice_text = text
        self.notice_until = time.time() + seconds

    # ---- компоновки ----
    def render(self, data):
        self.scr.erase()
        self.h, self.w = self.scr.getmaxyx()
        if self.h < 22 or self.w < 60:
            self.put(0, 0, "PROJECT 2373 — терминал слишком мал", self.attr(3, bold=True))
            self.put(1, 0, f"нужно минимум 60x22, сейчас {self.w}x{self.h}", self.attr(7, dim=True))
            self.scr.refresh()
            return

        self.frame(0, 0, self.h, self.w, "PROJECT 2373")
        clock = time.strftime("%H:%M:%S")
        self.put(0, max(2, self.w - len(clock) - 3), clock, self.attr(1, bold=True))
        subtitle = f" {data['static']['product_short']}  |  Debian {data['static']['debian']}  |  {data['static']['arch']}  |  {data['static']['kernel']}"
        self.put(1, 2, subtitle, self.attr(7, dim=True))

        if self.w >= 100 and self.h >= 24:
            self.render_wide(data)
        else:
            self.render_narrow(data)
        self.scr.refresh()

    def render_wide(self, data):
        top_height = 10
        half = self.w // 2
        self.frame(2, 0, top_height, half, "ЖЕЛЕЗО")
        self.frame(2, half, top_height, self.w - half, "СИСТЕМА / ПРОШИВКА")
        self.hw_lines(data, 3, 2, half - 2)
        self.sys_lines(data, 3, half + 2, self.w - 2)

        tasks_y = 2 + top_height
        show_details = self.h >= 40
        tasks_height = 12 if show_details else max(8, self.h - tasks_y - 4)
        self.frame(tasks_y, 0, tasks_height, self.w, "ЗАДАЧИ")
        max_tasks = max(1, min(9, tasks_height - 2))
        self.task_lines(data, tasks_y + 1, 2, self.w - 3, max_tasks, notes=True)

        if show_details:
            details_y = tasks_y + tasks_height
            details_height = self.h - details_y - 4
            if details_height >= 6:
                self.frame(details_y, 0, details_height, self.w, "ДЕТАЛИ")
                self.details(data, details_y + 1, 2, self.w - 3)
        self.current_line(data, self.h - 4, 2, self.w - 3)
        self.footer(self.h - 2, 2, self.w - 3)

    def render_narrow(self, data):
        y = 2
        self.sep(y, "ЖЕЛЕЗО")
        y += 1
        self.hw_lines(data, y, 1, self.w - 2)
        y += 5
        self.sep(y, "СИСТЕМА / ПРОШИВКА")
        y += 1
        self.sys_lines(data, y, 1, self.w - 2)
        y += 5
        self.sep(y, "ЗАДАЧИ")
        y += 1
        max_tasks = 3 if self.h < 23 else 4
        self.task_lines(data, y, 1, self.w - 2, max_tasks, notes=False)
        y += max_tasks + 1
        self.sep(y, "ТЕКУЩЕЕ")
        y += 1
        self.current_line(data, y, 1, self.w - 2)
        self.footer(self.h - 2, 1, self.w - 2)


# --------------------------------------------------------------------------
# текстовый и JSON режимы
# --------------------------------------------------------------------------

def plain_snapshot(data):
    static = data["static"]
    cpu = data["cpu"]
    mem = data["mem"]
    battery = data["battery"]
    smart = data["smart"]
    temp = data["temp"]
    net = data["net"]
    sysinfo = data["sys"]
    disk = data["disk"]
    dd = data["dd"]
    lines = []
    lines.append(f"PROJECT 2373 | {static['product_short']} | Debian {static['debian']} | {static['arch']} | {static['kernel']}")
    lines.append(f"CPU  {static['cpu_short']}  cur {cpu['freq']:.0f} MHz  load {cpu['load']:.2f}")
    lines.append(f"RAM  {mem['used']:.1f}/{mem['total']:.1f} GiB ({mem['used_pct']:.0f}%)  swap {mem['swap_used']:.1f}/{mem['swap_total']:.1f} GiB")
    if "error" in smart:
        lines.append(f"SSD  н/д: {smart['error']}")
    else:
        lines.append(f"SSD  {smart.get('model', '?')} {smart.get('fw', '?')}  {smart.get('life', '?')}%  {smart.get('temp', '?')}C  {'PASSED' if smart.get('passed') else 'FAILED'}  {smart.get('hours', '?')}h  realloc {smart.get('realloc', '?')}")
    lines.append(f"BATT {battery['now']:.1f}/{battery['full']:.1f} Wh  {battery['pct']}%  wear {battery['wear']:.0f}%  {'AC' if battery['ac'] else 'BAT'}  {battery['status']}")
    lines.append(f"TEMP {temp['cpu']:.0f}C  fan {temp['fan']} RPM")
    lines.append(f"BIOS {static['bios_vendor']} {static['bios_version']} {static['bios_date']}  EC {static['ec']}{'  ! BIOS/EC' if static['fw_warning'] else ''}")
    ntp = sysinfo["ntp"]
    ntp_text = "да" if ntp is True else "нет" if ntp is False else "?"
    lines.append(f"NET  eth {net['eth']} {net['speed']}Mb/s  wlan {net['wlan']}  SSH {sysinfo['ssh']}  failed {sysinfo['failed']}  apt {sysinfo['apt']}  NTP {ntp_text}")
    lines.append(f"DISK {disk['used']:.1f}/{disk['total']:.0f} GiB ({disk['pct']:.0f}%)  uptime {sysinfo['uptime']}")
    for task in data["tasks"].get("tasks", []):
        lines.append(f"{task.get('id', '--')} {task.get('name', '?')}: {task.get('progress', 0)}%  {task.get('note', '')}".rstrip())
    if dd["active"]:
        lines.append(f"CURRENT dd: {dd['percent']:.1f}%  {dd['rate'] / 1048576:.1f} MiB/s")
    else:
        lines.append(f"CURRENT {data['tasks'].get('current', '—')}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="PROJECT 2373 CLI dashboard")
    parser.add_argument("--once", action="store_true", help="напечатать снимок и выйти")
    parser.add_argument("--json", action="store_true", help="вывести JSON и выйти")
    parser.add_argument("--service", action="store_true", help="режим systemd: q не завершает")
    parser.add_argument("--ascii", action="store_true", help="только ASCII")
    parser.add_argument("--unicode", action="store_true", help="разрешить Unicode")
    parser.add_argument("--no-color", action="store_true", help="без цветов")
    parser.add_argument("--interval", type=float, default=2.0, help="интервал обновления, с")
    parser.add_argument("--tasks", type=Path, default=DEFAULT_TASKS, help="путь к tasks.json")
    args = parser.parse_args()

    try:
        locale.setlocale(locale.LC_ALL, "")
    except locale.Error:
        pass

    data = Data(args.tasks)
    data.sample(force=True)

    if args.json:
        print(json.dumps(data.snapshot, ensure_ascii=False, indent=2, default=str))
        return 0
    if args.once:
        print(plain_snapshot(data.snapshot))
        return 0

    unicode_mode = detect_unicode(args.ascii, args.unicode)
    color = not args.no_color
    signal.signal(signal.SIGTERM, _sigterm)

    def runner(screen):
        curses.curs_set(0)
        screen.keypad(True)
        screen.timeout(500)
        view = View(screen, unicode_mode, color, args.service, args.interval)
        last_sample = time.monotonic()
        last_render = 0.0
        while True:
            now = time.monotonic()
            if now - last_sample >= args.interval:
                data.sample()
                last_sample = now
            if now - last_render >= 1.0:
                view.render(data.snapshot)
                last_render = now
            try:
                key = screen.getch()
            except curses.error:
                key = -1
            if key in (ord("q"), ord("Q")) and not args.service:
                break
            if key in (ord("r"), ord("R")):
                data.sample(force=True)
                last_sample = time.monotonic()
                view.render(data.snapshot)
                last_render = last_sample
            if key in (ord("f"), ord("F")):
                current = read_font()
                delta = 1 if key == ord("f") else -1
                if current in FONT_CYCLE:
                    index = FONT_CYCLE.index(current)
                else:
                    index = -1 if delta > 0 else 0
                next_font = FONT_CYCLE[(index + delta) % len(FONT_CYCLE)]
                if set_console_font(next_font):
                    saved = False
                    frozen = bool(data.snapshot.get("dd", {}).get("active"))
                    if not frozen:
                        saved = write_font(next_font)
                    try:
                        size = os.get_terminal_size(0)
                        curses.resizeterm(size.lines, size.columns)
                    except (OSError, AttributeError, curses.error):
                        pass
                    screen.clear()
                    note = f"Шрифт: {next_font}"
                    if frozen:
                        note += " (без сохранения)"
                    elif not saved:
                        note += " (не сохранён)"
                    view.set_notice(note)
                else:
                    view.set_notice(f"Шрифт недоступен: {next_font}")
                view.render(data.snapshot)
                last_render = time.monotonic()
            if key == curses.KEY_RESIZE:
                view.render(data.snapshot)
                last_render = time.monotonic()

    try:
        curses.wrapper(runner)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:
        sys.exit(0)
