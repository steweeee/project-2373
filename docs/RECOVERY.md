# Safety and recovery

Use an isolated lab network with no route to production or personal infrastructure. Start on spare storage, preserve the original disk offline. Inspect battery for swelling or damage; do not modify lithium battery packs or mains circuitry. Use current-limited, correctly rated supplies and validate pinouts/voltage before connecting hardware.

Before firmware writing: identify actual chip, protocol, voltage, board revision and write protections; validate programmer compatibility; obtain repeat matching reads and hashes; preserve original BIOS/EC images offline and private; establish a tested recovery path using suitable spare hardware or another reversible method. Do not assume SPI or CH341A compatibility. Avoid in-circuit backfeeding and bus contention. If restore cannot be demonstrated, do not flash the only working board.

Before fault injection: confirm spare media, verified backup, restore test, owner approval, expected failure and stop conditions. Never automate EC/thermal protections, charging or unsafe power modifications. A physical emergency stop must be independent of software. Controller firmware and golden backups are not agent-writable.

Incident response: stop the experiment, isolate power/network when safe, preserve evidence privately, notify owner, restore known-good state, document sanitized findings. Never conceal errors or repeatedly retry unsafe operations.
