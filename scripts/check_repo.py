#!/usr/bin/env python3
"""Базовая проверка структуры; не заменяет сканирование секретов и ручную проверку."""
from pathlib import Path
import json, re, sys
root = Path(__file__).resolve().parents[1]
required = ['README.md','AGENTS.md','docs/STATE.md','docs/PRIVACY.md','docs/RECOVERY.md','docs/ROADMAP.md','experiments/TEMPLATE.md']
errors = [f'Отсутствует {p}' for p in required if not (root/p).is_file()]
for p in root.rglob('*.md'):
    if '.git' in p.parts: continue
    for dest in re.findall(r'\]\(([^)]+)\)', p.read_text(encoding='utf-8')):
        if '://' in dest or dest.startswith('#'): continue
        if not (p.parent/dest.split('#')[0]).exists(): errors.append(f'{p.relative_to(root)}: нерабочая ссылка {dest}')
try:
    cfg = json.loads((root/'config/task.example.json').read_text(encoding='utf-8'))
    if cfg['allow_hardware_writes'] or cfg['allow_network_expansion']: errors.append('Небезопасные значения примера конфигурации')
except (ValueError, KeyError) as e: errors.append(str(e))
print('\n'.join(errors) if errors else 'Структура репозитория и локальные Markdown-ссылки: OK')
sys.exit(bool(errors))
