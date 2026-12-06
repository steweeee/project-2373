# Инвентаризация оборудования (публичная, обезличенная)

Обновлено: 2026-12-05. Источник: предоставленный владельцем отчёт AIDA64 Engineer 6.60.5900, Windows PE x86 6.1.7601; 2026-12-04 выполнена неразрушающая проверка под Debian 12.15 (Linux 6.1.0-57-686). Дата в отчёте 2027-12-03 противоречит дате обработки; фактическое время сбора не подтверждено. Исходный отчёт хранить вне Git. Подробности и ограничения: [аппаратный профиль](AIDA64-BASELINE.md).

| Компонент | Результат |
|---|---|
| Ноутбук | IBM ThinkPad T41, TYPE 2373-2FG (DMI 23732FG) |
| Состояние | Очень хорошее со слов владельца; физический осмотр не документирован |
| Док-станция | IBM ThinkPad Port Replicator II, идентифицирован по фотографии маркировки (P/N 74P6734, FRU 74P6735); точная работоспособность портов не проверена. Это порт-репликатор без слота PCI, не Dock II. |
| CPU | Intel Pentium M Banias B1, 1400 МГц, CPUID 0x695, микрокод 0x05; x86, MMX, SSE, SSE2; без x86-64, NX, VMX; PAE не заявлен. Linux 6.1.0-57-686: i686, 1 CPU; флаги mmx/sse/sse2, без pae/nx/lm/vmx |
| RAM | 2 × 1 ГБ SK hynix HYMD512M646DFP8J, DDR PC2700 SO-DIMM, оба слота заняты; ОС видит около 2035 МБ. Linux: 2.0 ГиБ, swap 975 МиБ |
| Чипсет | Intel 855PM A3 / ICH4-M A1 |
| GPU | ATI Mobility Radeon 7500 M7, 32 МБ DDR, AGP 4x |
| BIOS | IBM/Phoenix 1RET83WW (2.10), 2003-10-10; размер по DMI 1 МБ, Legacy. Linux `thinkpad_acpi` предупреждает об устаревшей BIOS/EC. По маркировке: U15, ST **M50FW080N5** (`ABS2B 0333 SINGAPORE`), 8 Mbit (1 МБ), 3.0–3.6 В, FWH, TSOP40; на фото — наклейка `93P4051 REV 83`. Схема допускает Intel 82802AB/AC; вывод 1 и VPP требуют сверки |
| EC | ThinkPad EC (ISA 0x66 по AIDA64); версия неизвестна; `thinkpad_acpi`: `EC unknown`; `flashrom` 1.3.0 internal чип не обнаружил. По схеме APOLLO-9: U23, Renesas/Hitachi H8S/2169A, отдельная прошивка EC; на фото — наклейка `93P4052 REV 62`. Рядом U28 — ST 26P1783 PMH4, узел управления питанием |
| Ethernet | Intel PRO/1000 MT Mobile, PCI 8086:101e; Linux: `enp2s1` up, драйвер `e1000`; WLAN `ipw2100` down. На плате маркировка `PC82545EM`; требует сверки с PCI ID |
| WLAN | Intel PRO/Wireless 2100 3B MiniPCI, PCI 8086:1043 |
| CardBus | TI PCI4520, PCI 104c:ac46, две функции. На фото платы видны TI `SN0301520` и ENE QFP; какой из них CardBus, требует подтверждения |
| Аудио | Analog Devices AD1981B(L), AC’97 |
| Накопители | IDE-контроллер и MATSHITA UJDA745 DVD/CD-RW (FW 1.03); на момент AIDA64 внутренний диск не обнаружен; позднее владелец подтвердил установку SSD. Linux: KINGSTON SA400M8240G, 223.6 ГиБ, прошивка SBFK66.5; ext4 219G на `/`, swap 975M. SMART: PASSED, остаток ресурса 98%, 22189 ч, 99 циклов, 38 unsafe shutdowns, 0 reallocated/CRC; short self-test без ошибок; extended/long self-test 2026-12-05 завершён без ошибок при 22205 ч. `hdparm`: активен UDMA2, buffered read ~30.8 МБ/с. Модель моста M.2–IDE и судьба исходного HDD неизвестны. Внешний USB HDD WD Elements 25A2 / WD5000BMVW, 500 ГБ, USB2, NTFS; `ntfs-3g` установлен, HDD сейчас отключён. Планируемый локальный раздел `BACKUP2373` ещё не создан. |
| Внешний носитель | Kingston DataTraveler 3.0, около 28 ГиБ, подключён по USB 2.0; признаки Ventoy/WinPE |
| Батарея | SANYO IBM-08K8193, Li-ion, 47.52 Вт·ч паспортная / 17.92 Вт·ч при полном заряде; износ 62% по отчёту. Linux: 17.9/47.52 Вт·ч, 100% заряда; cycle count 0 недостоверен |
| Охлаждение | CPU 50 °C в момент измерения; нагрузочные тесты не подтверждены. Linux idle: 34–35 °C. `sensors`: acpitz 40 °C, thinkpad 22–43 °C, fan 0 RPM idle |
| ОС / ядро | Debian 12.15, Linux 6.1.0-57-686 i686; 1 CPU, 2.0 ГиБ RAM, swap 975 МиБ |
| SSH / доступ | Вход по отдельному ключу под root и `codex` работает; `codex` (uid 1001) имеет `sudo NOPASSWD`; `PasswordAuthentication no`, root — только по ключу (`prohibit-password`); полное отключение root-входа не выполнено |
| Firewall | `nftables` активен и включён в автозапуск: input `drop`, SSH разрешён из лабораторной подсети, DHCP; `iptables`/`ufw` отсутствуют |
| Состояние системы | 0 failed units; apt cache: 0 pending upgrades; NTP active; `smartmontools` active, `lm-sensors` enabled (oneshot, inactive) |
| FRU / ревизия платы | DMI: board 23732FG, version `Not Available`; по фото платы: PLANAR FRU 91P7370, PCB `93P4009 01`, надпись `MADE IN CHINA`; полная ревизия и шелкография не сняты. LPC — Intel ICH4-M (8086:24cc); ROM по DMI 1 МБ |
| Flash / протокол / напряжение | BIOS/FWH: U15, ST **M50FW080N5** (`ABS2B 0333 SINGAPORE`), 8 Mbit (1 МБ), 3.0–3.6 В, FWH, TSOP40 (схема APOLLO-9, лист 48; допускает Intel 82802AB/AC). Напряжение и вывод 1 не измерялись. `flashrom` 1.3.0 internal не обнаружил чип. Нужен программатор с поддержкой FWH и два совпадающих дампа; обычный SPI CH341A может не подойти. U28 — не BIOS, а ST 26P1783 PMH4 |
| Контроллер восстановления / хост агента | Не выбраны |

## Выводы
- RAM уже установлена в объёме 2 ГБ; увеличение не требуется. DMI содержит противоречивый предел 1 ГБ, но оба модуля обнаружены и ОС видит около 2 ГБ.
- Для целевой ОС проверять i686, отсутствие NX и флага PAE. Поддержка PAE в кремнии и возможность forcepae не доказаны данным отчётом.
- Для современного Codex нужен отдельный совместимый хост. Ethernet работает под Linux (`e1000`), WLAN `ipw2100` выключен. SSH-вход по ключу под root проверен; связь с управляющим хостом есть.
- SSD: KINGSTON SA400M8240G, 223.6 ГиБ, прошивка SBFK66.5; ext4 219G на `/` и swap 975M. SMART PASSED, остаток ресурса 98%, 22189 ч, 99 циклов, 38 unsafe shutdowns, 0 reallocated/CRC; short и extended self-test без ошибок. Соединение ограничено UDMA2 (33 МБ/с) из-за 40-wire cable; buffered read ~30.8 МБ/с. Выяснить модель моста M.2–IDE и судьбу исходного HDD.
- BIOS 2.10 работает, но `thinkpad_acpi` предупреждает об устаревшей BIOS/EC; версия EC неизвестна. Не обновлять BIOS/EC без проверенного восстановления.
- `nftables` активен и включён в автозапуск; SSH разрешён из лабораторной подсети; парольный SSH отключён, root — только по ключу. Пользователь `codex` создан, `sudo NOPASSWD` работает. Extended SMART-тест выполнен без ошибок; нагрузочные тесты не выполнялись.
- Изношенная батарея требует осмотра до длительных автономных запусков; не использовать её как гарантированный резерв питания.
- Не публиковать серийные номера, MAC, UUID и исходные дампы. Этот документ не разрешает покупки и модификации.

## Дополнение от владельца, 2026-12-04
Debian 12 установлен. Архитектура, версия ядра, флаги CPU, схема разделов и состояние SSD проверены агентом 2026-12-04 (ниже). Маркировку порт-репликатора зафиксировали без серийного номера и фото. Изображение и исходный отчёт не публикуются.

## Дополнение агента, 2026-12-04
Выполнены неразрушающая Linux-инвентаризация по SSH, установка пакетов `sudo`, `smartmontools`, `hdparm`, `lm-sensors` (без `upgrade`), создание пользователя `codex` с ключом и `sudo NOPASSWD`, проверка SMART/HDD и датчиков. Подтверждены Debian 12.15, ядро 6.1.0-57-686 i686, 1 CPU, 2 ГиБ RAM, SSD KINGSTON SA400M8240G, Ethernet up, WLAN down, 0 failed units. SMART PASSED, остаток ресурса 98%; short self-test без ошибок. Не выполнялись `apt upgrade`, изменение `sshd`/`nftables`, запись в диск или прошивку. IP, MAC, серийные номера и UUID не публикуются.

## Дополнение агента, 2026-12-05
Выполнены extended SMART self-test (completed without error при 22205 ч) и SSH-hardening: `PasswordAuthentication no`, root только по ключу, `nftables` активен, SSH разрешён из лабораторной подсети. `flashrom` 1.3.0 internal обнаружил ICH4-M, но не нашёл flash-чип; нужна физическая идентификация FWH/EC. Нагрузочные тесты и запись в прошивку не выполнялись. IP, MAC, серийные номера и UUID не публикуются.

## Дополнение агента, 2026-12-05 (фото платы)
Владелец предоставил фото платы с двух сторон и крупные планы; изображения, серийные номера и MAC не публикуются. Визуально подтверждены: PLANAR FRU 91P7370, PCB `93P4009 01`, CPU `SL6F8` (`RH80535 1400/1M`), северный мост Intel 855PM, GPU ATI Mobility Radeon 7500 `M7-CSP32`, видеопамять Samsung `K4D26323BE-GC36`, ICH4-M `FW82801DBM`, тактовый генератор ICS `950810PG`, Super I/O `PC87392VJG`, PMIC `TB62501F`, VRM CPU `ADP3205`, заряд `ADP3806`, `MAX1631AEAI`, `MAX1845`, датчик `MAX1989`, Ethernet `PC82545EM` (сверка с PCI ID 8086:101e), аудио `AD1981B`, TPM `AT97SC3201`, Wi-Fi `WM3B2100`, модем/Bluetooth BMDC200, EEPROM `AT24RF08CN` (U53), трансформаторы Pulse `H0042`. По схеме APOLLO-9 уточнены: **U15** — ST **M50FW080N5** (`ABS2B 0333 SINGAPORE`), 8 Mbit FWH, TSOP40 (наклейка `93P4051`), **U23** — H8S/2169A EC (наклейка `93P4052`), **U28** — ST 26P1783 PMH4 (`PMH4/YAMATO`).

U28 — QFP с маркировкой ST `26P1783`, `PMH4/YAMATO`, `THAI`, `3372B29`. Это **PMH4** (Power Management Hub 4), узел управления питанием, а не BIOS. Схема APOLLO-9 использует U28 как PMH4 (листы 10/17/52). BIOS/FWH — **U15** (ST M50FW080N5, `ABS2B 0333 SINGAPORE`, 8 Mbit FWH, TSOP40; лист 48), EC — **U23** (H8S/2169A, лист 49). Белые наклейки `93P4051`/`93P4052` — IBM part numbers, не FRU. CardBus: в lspci TI PCI4520, на плате видны TI `SN0301520` и ENE QFP; соответствие требует проверки. Электрические измерения, подача питания и запись не выполнялись. Подробности: [EXP-2026-010](../experiments/EXP-2026-010-board-survey.md).
