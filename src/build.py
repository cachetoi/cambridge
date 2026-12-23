from pathlib import Path
import json
root=Path(__file__).resolve().parents[1]
data=json.loads((root/'src/commands.json').read_text())
html=(root/'src/template.html').read_text().replace('__COMMANDS__',json.dumps(data,ensure_ascii=False).replace('</','<\\/'))
(root/'index.html').write_text(html)
(root/'fusion/CAMBridge/palette.html').write_text(html)
(root/'fusion/CAMBridge/commands.json').write_text(json.dumps(data,indent=2,ensure_ascii=False))
