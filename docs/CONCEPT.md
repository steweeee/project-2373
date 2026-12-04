# Concept and architecture

The project treats a legacy laptop as a reproducible physical research subject. The desired outcome is an AI-assisted machine that can characterize itself, develop software tailored to its hardware and recover from bounded failures. This is engineering autonomy, not a claim of consciousness.

```mermaid
flowchart TD
  A[Agent runtime on supported 64-bit host] -->|dedicated SSH link| T[ThinkPad: minimal x86 OS]
  A --> S[Simulation and sanitized research journal]
  O[Owner] --> R[Independent recovery controller]
  R -->|approved recovery operations| T
  G[Offline golden backups] --> R
  T --> D[Optional sensors and test instruments]
```

## Layers
- Target: original ThinkPad platform, provisional Debian 12 i386 or another compatible maintained minimal OS after CPU/boot verification.
- Agent host: external VM or ARM64 SBC initially; possible removable dock/Ultrabay integration after electrical and mechanical validation. Current Codex platform requirements must be verified before installation. Do not assume native i686 support.
- Control: dedicated isolated network, restricted agent host access, explicit lab-only authorization. SSH is a candidate, not an installed service.
- Recovery: independent power/watchdog and compatible firmware recovery, not writable by the agent. Physical emergency stop and offline verified images.
- Knowledge: versioned source and sanitized experiments; private raw observations stored separately.

## Research tracks
A. Inventory, power/thermal characterization, original disk preservation.
B. Minimal OS and reproducible boot; custom kernel and drivers.
C. Self-healing: simulated failures, then approved reversible target failures.
D. Firmware archaeology: ACPI, BIOS/EC identification, offline analysis and emulation. Coreboot port or original boot firmware is a speculative long-term goal, not confirmed compatible.
E. Independent recovery and instrumentation; optional FPGA, digital design, sensor science, artificial life simulation.
F. Bounded research loop and multi-year journal, provider-independent tools and memory.

## Non-goals
Replacing the original motherboard with a modern PC, unrestricted self-modification, production network administration, or claiming the agent runs locally when inference is remote.
