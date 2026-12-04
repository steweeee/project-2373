# Roadmap

| ID | Stage | Exit criteria | State |
|---|---|---|---|
| M0 | Inventory | Actual component IDs, dock type, baseline, original disk preserved | Next |
| M1 | Minimal OS | Reproducible boot and tested restore on spare media | Planned |
| M2 | Agent bridge | Dedicated lab connection, read-only smoke test, bounded task runner | Planned |
| M3 | Recovery | Independent watchdog, offline verified backups, owner-tested restore | Planned |
| M4 | Instrumentation | Calibrated telemetry and safe electrical interfaces | Planned |
| M5 | Self-healing | Recover from simulated and approved reversible failures | Planned |
| M6 | Firmware research | Identify flash protocol and map firmware offline; prove recovery before writes | Planned |
| M7 | Custom OS / FPGA | Emulator-first boot or HDL tests, then approved hardware validation | Research |
| M8 | Long-running agent | Bounded tasks, auditable memory, human stop control and cost limits | Research |

Dependencies: M0 → M1 → M2; M3 before destructive target experiments; M4 before electrical manipulation. M6–M8 are optional research directions. No deadlines or budget assumed.
