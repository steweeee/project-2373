# ADR 0001 — Preserve original target and separate control plane

Status: proposed for owner review.

Decision: original motherboard remains research target; agent runtime uses a separate supported host; independent recovery and golden backups remain owner-controlled. Public Git excludes private raw data from inception.

Rationale: legacy CPU compatibility, reproducibility, ability to recover from target failure, eventual public visibility.

Tradeoffs: more equipment and integration work; cloud inference requires a network connection; exact dock and firmware interfaces unknown. Revisit after M0 inventory.
