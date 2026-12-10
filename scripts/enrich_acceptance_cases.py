#!/usr/bin/env python3
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
data_path = root / 'artifacts' / 'acceptance-cases.json'
data = json.loads(data_path.read_text(encoding='utf-8'))
def mapping(value):
    if isinstance(value, dict): return value
    if isinstance(value, list):
        return {str(x.get('key')): x.get('value', '') for x in value if isinstance(x, dict) and x.get('key')}
    return {}
def is_placeholder(value):
    return isinstance(value, dict) and ('acceptanceCase' in value or 'result' in value)
def structured_assertions(case, status):
    reasons = re.findall(r'`([a-z][a-z0-9-]+)`', case['then'])
    return [{'status': status, 'reasons': reasons, 'fields': {}, 'invariants': [case['then']]}]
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
    case.setdefault('request', {'method': method, 'path': route, 'headers': {}, 'query': {}, 'body': {}})
    case['request'].setdefault('method', method)
    case['request'].setdefault('path', route)
    case['request']['headers'] = mapping(case['request'].get('headers'))
    case['request']['query'] = mapping(case['request'].get('query'))
    case['request'].setdefault('body', {})
    if is_placeholder(case['request']['body']): case['request']['body'] = {}
    case.setdefault('expected', {'status': status, 'headers': {'Content-Type': 'application/json'}, 'body': {}, 'assertions': structured_assertions(case, status)})
    case['expected'].setdefault('status', status)
    case['expected']['headers'] = mapping(case['expected'].get('headers')) or {'Content-Type': 'application/json'}
    case['expected'].setdefault('body', {})
    if is_placeholder(case['expected']['body']): case['expected']['body'] = {}
    case['expected'].setdefault('assertions', structured_assertions(case, status))
    if not isinstance(case['expected']['assertions'], list) or all(isinstance(x, str) for x in case['expected']['assertions']): case['expected']['assertions'] = structured_assertions(case, status)
data_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'enriched {len(data["cases"])} acceptance cases')
