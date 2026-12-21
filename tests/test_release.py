import json,tempfile,unittest
from pathlib import Path
from pipeline.release import validate_release
class Release(unittest.TestCase):
 def test_current_release_references(self):
  result=validate_release(Path(__file__).resolve().parents[1])
  self.assertGreaterEqual(result['stocks'],1500)
 def test_empty_data_rejected(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);folder=root/'public/data';folder.mkdir(parents=True)
   (folder/'latest.json').write_text(json.dumps({'rows':[]}))
   with self.assertRaises(ValueError):validate_release(root)
