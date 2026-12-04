# Data classification and publication

Assume every commit, issue, pull request, branch, tag, release, CI log and artifact in this repository may eventually be public.

| Public after review | Private outside Git |
|---|---|
| Generic architecture, source code, sanitized configuration examples | API keys, SSH keys, passwords, tokens, certificates with private keys |
| Component model and public FRU information | Serial numbers, UUIDs, MACs, asset identifiers |
| Sanitized results, aggregate metrics | Raw firmware/disk dumps, logs, memory images, photos with identifiers |
| Public references and original diagrams | Network addresses/topology, access URLs, personal or employer information |

Use a separate local directory such as `../project-2373-private/`, with restrictive permissions and encrypted backups. Never use a private branch of this repository as a secrecy mechanism. If private Git storage is required, use a separately controlled repository, with no automatic synchronization. Do not place secrets in prompts, issue text, commit messages, CI output, filenames or screenshots. Raw third-party firmware may contain protected material and identifiers; keep it private even if secrets are absent.

Before every commit: inspect staged content and filenames, run a secret scanner where available, review logs and images manually. Before making the repository public: audit all refs/history, PRs/issues, releases, Actions logs/artifacts and settings; rotate any exposed credentials. Deletion in a later commit does not erase historical exposure. If a leak occurs, stop publishing, notify owner, revoke/rotate credentials and coordinate history cleanup. Do not assume scanning proves absence of private data.
