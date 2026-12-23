from pathlib import Path
import json

root = Path(__file__).resolve().parents[1]
native = root / 'fusion/CAMBridge'
data = json.loads((root/'src/commands.json').read_text(encoding='utf-8'))
version = json.loads((native/'CAMBridge.manifest').read_text(encoding='utf-8'))['version']
html = (root/'src/template.html').read_text(encoding='utf-8').replace('__VERSION__', version).replace('__COMMANDS__', json.dumps(data, ensure_ascii=False).replace('</', '<\\/'))
(root/'index.html').write_bytes(html.encode('utf-8'))
(native/'palette.html').write_bytes(html.encode('utf-8'))
(native/'commands.json').write_bytes(json.dumps(data, indent=2, ensure_ascii=False).encode('utf-8'))
