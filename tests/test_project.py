import ast, json, unittest
from pathlib import Path
root=Path(__file__).resolve().parents[1]
class ProjectTests(unittest.TestCase):
    def setUp(self):
        self.commands=json.loads((root/'src/commands.json').read_text())
    def test_unique(self):
        self.assertEqual(len(self.commands),len({c['id'] for c in self.commands}))
        self.assertGreaterEqual(len(self.commands),15)
    def test_required_fields(self):
        for c in self.commands:
            self.assertTrue(all(c[k] for k in ['source','target','path','note','checks']))
            self.assertIn(c['kind'],['close','approximate','conceptual'])
            if c['launch']: self.assertTrue(c['aliases'])
    def test_sensitive_guidance_only(self):
        for c in self.commands:
            if c['group'] in ('Output','Review'): self.assertFalse(c['launch'])
    def test_build_consistency(self):
        native=root/'fusion/CAMBridge'
        self.assertEqual((root/'index.html').read_bytes(),(native/'palette.html').read_bytes())
        self.assertEqual(self.commands,json.loads((native/'commands.json').read_text()))
        self.assertNotIn('__COMMANDS__',(root/'index.html').read_text())
        ast.parse((native/'CAMBridge.py').read_text())
        self.assertEqual(json.loads((native/'CAMBridge.manifest').read_text())['type'],'addin')
if __name__=='__main__':unittest.main()
