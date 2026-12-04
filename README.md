# PROJECT 2373 — Autonomous Machine

An experimental AI-operated physical computer built around an IBM ThinkPad T41 (type 2373-2FG). The original machine is the research subject, not merely a terminal for a modern computer.

**Status:** concept / inventory pending. No firmware modifications or hardware experiments have been performed or validated by this repository.

## Mission
Explore how an AI-assisted research system can understand, maintain and experimentally extend a legacy computer, from a minimal operating system to firmware and physical interfaces. Preserve reproducibility, independent recovery and human ownership of the machine.

## Architecture
A legacy x86 target runs a minimal OS. A separate supported 64-bit host runs Codex or another agent and communicates with the target through a dedicated link. An independent recovery controller, offline golden images and physical power limits remain under human control. Cloud inference is optional to the architecture, not equivalent to local inference.

## Start here
- [Russian overview](README.ru.md)
- [Agent instructions](AGENTS.md)
- [Concept and architecture](docs/CONCEPT.md)
- [Roadmap](docs/ROADMAP.md)
- [Current state](docs/STATE.md)
- [Hardware inventory](hardware/INVENTORY.md)
- [Experiment protocol](experiments/README.md)
- [Privacy and publication](docs/PRIVACY.md)
- [Recovery and safety](docs/RECOVERY.md)
- [Contribution guide](CONTRIBUTING.md)

## First milestone
Identify actual motherboard, CPU, dock, BIOS/EC and memory; preserve the original disk; establish read-only baseline and a reproducible recovery path before any modifications.

## Licensing
License selection is pending owner approval. No open-source license is granted yet. Third-party firmware, manuals and dumps are not redistributed here.
