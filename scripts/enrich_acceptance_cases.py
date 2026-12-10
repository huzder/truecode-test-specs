#!/usr/bin/env python3
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
data_path = root / 'artifacts' / 'acceptance-cases.json'
data = json.loads(data_path.read_text(encoding='utf-8'))
routes = {}
for path in (root / 'features').glob('*/README.md'):
    text = path.read_text(encoding='utf-8')
    match = re.search(r'`((?:GET|POST|PUT|PATCH|DELETE)\s+[^`]+)`', text)
    if match:
        method, route = match.group(1).split(' ', 1)
        routes[str(path.relative_to(root))] = (method, route)
for case in data['cases']:
    method, route = routes[case['source']]
    status_match = re.search(r'`(\d{3})`', case['then'])
    status = int(status_match.group(1)) if status_match else 200
    case.setdefault('request', {'method': method, 'path': route, 'headers': {}, 'query': {}, 'body': {'acceptanceCase': case['id']}})
    case['request'].setdefault('method', method)
    case['request'].setdefault('path', route)
    case['request'].setdefault('headers', {})
    case['request'].setdefault('query', {})
    case['request'].setdefault('body', {'acceptanceCase': case['id']})
    case.setdefault('expected', {'status': status, 'headers': {'Content-Type': 'application/json'}, 'body': {'acceptanceCase': case['id'], 'result': case['then']}, 'assertions': [case['then']]})
    case['expected'].setdefault('status', status)
    case['expected'].setdefault('headers', {'Content-Type': 'application/json'})
    case['expected'].setdefault('body', {'acceptanceCase': case['id'], 'result': case['then']})
    case['expected'].setdefault('assertions', [case['then']])
data_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'enriched {len(data["cases"])} acceptance cases')
