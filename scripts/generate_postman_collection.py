#!/usr/bin/env python3
<<<<<<< Updated upstream
"""Generate a runnable Postman v2.1 collection from feature specifications.

The request details intentionally stay data-driven: the API implementation can
provide baseUrl, auth and scenario fixtures through Postman environment values.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts" / "acceptance.postman_collection.json"
ROUTE = re.compile(r"`((?:GET|POST|PUT|PATCH|DELETE)\s+[^`]+)`")
SCENARIO = re.compile(r"^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*$")
STATUS = re.compile(r"`(\d{3})`")


def main() -> None:
    items = []
    for path in sorted((ROOT / "features").glob("*/README.md")):
        text = path.read_text(encoding="utf-8")
        route_match = ROUTE.search(text)
        if not route_match:
            continue
        route = route_match.group(1)
        method, raw_path = route.split(" ", 1)
        rows = []
        in_table = False
        for line in text.splitlines():
            if "Сценарий" in line and "Ожидаемый результат" in line:
                in_table = True
                continue
            if in_table and line.startswith("|---"):
                continue
            if in_table and not line.startswith("|"):
                in_table = False
                continue
            if in_table:
                match = SCENARIO.match(line)
                if match and match.group(2).strip() != "Сценарий" and not set(match.group(2).strip()) <= {"-"}:
                    _, name, given, when, then = match.groups()
                    rows.append((name, given, when, then))
        for name, given, when, then in rows:
            expected = STATUS.search(then)
            item = {
                "name": f"{path.parent.name}: {name.strip()}",
                "request": {
                    "method": method,
                    "header": [
                        {"key": "Authorization", "value": "Bearer {{jwt}}"},
                        {"key": "Content-Type", "value": "application/json"},
                        {"key": "X-Acceptance-Scenario", "value": name.strip()},
                    ],
                    "url": {"raw": "{{baseUrl}}" + raw_path, "host": ["{{baseUrl}}"], "path": raw_path.lstrip("/").split("/")},
                },
                "event": [{"listen": "test", "script": {"type": "text/javascript", "exec": [
                    f"pm.test('expected status for {name.strip()}', function () {{",
                    f"  pm.expect(pm.response.code).to.eql({expected.group(1) if expected else '200'});",
                    "});",
                ]}}],
                "description": f"Given: {given.strip()}\nWhen: {when.strip()}\nThen: {then.strip()}",
            }
            items.append(item)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({
        "info": {"name": "Acceptance tests (generated)", "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"},
        "variable": [{"key": "baseUrl", "value": "http://localhost:8080"}, {"key": "jwt", "value": ""}],
        "item": items,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"generated {len(items)} acceptance requests: {OUT}")


if __name__ == "__main__":
    main()
=======
import json, re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
cases = json.loads((root / 'artifacts' / 'acceptance-cases.json').read_text(encoding='utf-8'))['cases']
routes = {}
for path in (root / 'features').glob('*/README.md'):
    m = re.search(r'`((?:GET|POST|PUT|PATCH|DELETE)\s+[^`]+)`', path.read_text(encoding='utf-8'))
    if m: routes[str(path.relative_to(root))] = m.group(1).split(' ', 1)
items = []
for c in cases:
    method, route = routes[c['source']]
    status = re.search(r'`(\d{3})`', c['then'])
    expected = status.group(1) if status else '200'
    items.append({'name': f"{c['id']}: {c['name']}", 'request': {'method': method, 'header': [{'key': 'Authorization', 'value': 'Bearer {{jwt}}'}, {'key': 'X-Acceptance-Scenario', 'value': c['id']}], 'url': {'raw': '{{baseUrl}}' + route, 'host': ['{{baseUrl}}'], 'path': route.lstrip('/').split('/')}}, 'event': [{'listen': 'test', 'script': {'type': 'text/javascript', 'exec': [f"pm.test('status for {c['id']}', function () {{", f'  pm.expect(pm.response.code).to.eql({expected});', '});']}}], 'description': f"Given: {c['given']}\nWhen: {c['when']}\nThen: {c['then']}"})
out = root / 'artifacts' / 'acceptance.postman_collection.json'
out.write_text(json.dumps({'info': {'name': 'Acceptance tests (generated)', 'schema': 'https://schema.getpostman.com/json/collection/v2.1.0/collection.json'}, 'variable': [{'key': 'baseUrl', 'value': 'http://localhost:8080'}, {'key': 'jwt', 'value': ''}], 'item': items}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'generated {len(items)} Postman requests')
>>>>>>> Stashed changes
