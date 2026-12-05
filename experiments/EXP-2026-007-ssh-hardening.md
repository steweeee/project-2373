# EXP-2026-007 — SSH-hardening и nftables

- Статус: завершён с ограничениями.
- ID этапа: M2.
- Дата: 2026-12-05; Debian 12.15, Linux 6.1.0-57-686 i686; OpenSSH 9.2p1, nftables.
- Гипотеза: отключение парольного SSH, root только по ключу и input-фильтр nftables уменьшат поверхность атаки, не разрывая ключевой доступ агента.
- Область работы и разрешение владельца: владелец распорядился перейти к боевым задачам и принял риск потери доступа; резервная копия не создавалась. Работа только на цели; существующий ключевой доступ и локальная консоль использовались как путь восстановления.
- Предусловия: root-ключ `project2373` работает; `codex` с sudo; SSH слушает 22; nftables установлен, но выключен; DHCP-клиент и SSH — единственные слушатели.
- Риски и условия остановки: потеря SSH при неверном фильтре, блокировка DHCP, синтаксическая ошибка nftables, ошибка sshd. Остановка при потере нового ключевого входа; откат через существующую сессию или физическую консоль.
- Ограничения времени и стоимости: минуты; внешних расходов нет.
- Критерии успеха: новый SSH по ключу работает; password-auth выключен; root только по ключу; nftables активен; DNS/NTP/SSH не сломаны; дашборд работает.
- Воспроизводимая процедура:
  1. `/etc/ssh/sshd_config.d/10-project2373.conf`: `PasswordAuthentication no`, `KbdInteractiveAuthentication no`, `PermitRootLogin prohibit-password`, `PubkeyAuthentication yes`; `sshd -t`; `systemctl reload ssh`.
  2. `/etc/nftables.conf`: input `drop`, разрешить loopback, established, ICMP, SSH из лабораторной подсети, DHCP; forward `drop`; output `accept`.
  3. Перед применением запустить watchdog `sleep 300; nft flush ruleset`.
  4. `nft -c -f`, `nft -f`, `systemctl enable --now nftables`; проверить новый SSH; отменить watchdog.
- Восстановление и откат: удалить drop-in и `systemctl reload ssh`; `nft flush ruleset`; `systemctl disable --now nftables`; при потере SSH — физическая консоль tty2.
- Наблюдаемые результаты:
  - `PasswordAuthentication no`, `KbdInteractiveAuthentication no`, `PermitRootLogin without-password`.
  - Новый SSH по ключу с хоста агента работает.
  - `nftables` active/enabled; input drop; SSH разрешён из лабораторной подсети; DHCP разрешён; ICMP разрешён.
  - Дашборд остался активен.
- Выполненные / невыполненные тесты: выполнены reload sshd, синтаксис/применение nftables, новый ключевой SSH, проверка правил и слушателей. Не выполнены: ограничение SSH одним хостом, полное отключение root, проверка изоляции, restore.
- Ссылки: [STATE.md](../docs/STATE.md), [SETUP.md](../docs/SETUP.md), [RECOVERY.md](../docs/RECOVERY.md).
- Ограничения и следующий шаг: root ещё разрешён по ключу; SSH открыт всей лабораторной подсети, а не одному хосту; firewall может заблокировать новый источник. Нужны ограничение одним управляющим хостом, полное отключение root (переход на `codex`+sudo), проверка изоляции и restore.
- Проверка перед публикацией: IP, MAC, UUID и серийные номера исключены; указана только «лабораторная подсеть».
