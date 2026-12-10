#!/usr/bin/env python3
import json, re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
rows = []
rx = re.compile(r'^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*$')
for path in sorted((root / 'features').glob('*/README.md')):
    lines = path.read_text(encoding='utf-8').splitlines()
    for i, line in enumerate(lines):
        if 'Сценарий' not in line or 'Ожидаемый результат' not in line: continue
        for raw in lines[i + 1:]:
            if not raw.startswith('|'): break
            m = rx.match(raw)
            if not m or set(m.group(2).strip()) <= {'-'}: continue
            cid, name, given, when, then = (x.strip() for x in m.groups())
            if cid != 'ID': rows.append({'id': cid, 'name': name, 'given': given, 'when': when, 'then': then, 'source': str(path.relative_to(root))})
out = root / 'artifacts' / 'acceptance-cases.json'
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps({'version': 1, 'cases': rows}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'generated {len(rows)} acceptance cases')
