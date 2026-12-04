# Agent runtime (design only)

The runtime will execute one bounded task at a time, record a sanitized result and stop. An external 64-bit host is the initial design. No autonomous runner is enabled yet. An owner-approved task envelope must specify scope, permitted tools, budget, deadline, human approval gates and stop criteria. Default: read-only or simulation. Keep provider credentials outside repository. Never give the agent access to the independent recovery control plane.
