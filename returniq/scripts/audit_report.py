"""Read-only PBIR inventory and malformed JSON diagnostics."""
import json
from pathlib import Path
for p in Path('ReturnIQ-360.Report/definition/pages').glob('*/page.json'):
    page=json.loads(p.read_text(encoding='utf-8-sig'))
    print('\nPAGE',page['displayName'], page.get('width'),page.get('height'))
    for v in p.parent.glob('visuals/*/visual.json'):
        try:
            obj=json.loads(v.read_text(encoding='utf-8-sig'))
            visual=obj.get('visual',{})
            print(v.parent.name,visual.get('visualType'),obj.get('position'),[x.get('nativeQueryRef') for q in visual.get('query',{}).get('queryState',{}).values() for x in q.get('projections',[])])
        except Exception as e:
            print('INVALID',str(v),str(e),repr(v.read_text(encoding='utf-8-sig')))
