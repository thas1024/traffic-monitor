"""Summarize go test -json output, counting top-level tests separately from subtests."""
import json
from collections import Counter
import sys

counts = Counter()
failed = []
for line in open(sys.argv[1]):
    item=json.loads(line)
    name=item.get('Test','')
    action=item['Action']
    if action=='build-output' and 'error' in item.get('Output','').lower():
        print('::warning::'+item['Output'][:200].strip())
    if action in ('pass','skip','fail'):
        kind='packages' if not name else 'subtests' if '/' in name else 'tests'
        counts[kind,action]+=1
        if action=='fail' and kind!='subtests':
            failed.append(item['Package'] + ' ' + name)
for kind in ('packages','tests','subtests'):
    print('::notice::'+kind+' '+', '.join(f'{k}={counts[kind,k]}' for k in ('pass','fail','skip')))
for name in failed[:20]:
    print('::error::'+name)
if not counts['tests','pass'] or failed:
    sys.exit(1)
