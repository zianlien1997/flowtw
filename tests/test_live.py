import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from pipeline import live
class Live(unittest.TestCase):
    def check(self,**response):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'latest.json';path.write_text('{"version":"aaaaaaaaaaaa"}')
            with patch.object(live,'download',**response):return live.changed(path)
    def test_same_live_version_is_not_redeployed(self):
        self.assertFalse(self.check(return_value=json.dumps({'version':'aaaaaaaaaaaa'}).encode()))
    def test_new_version_is_deployed(self):
        self.assertTrue(self.check(return_value=b'{"version":"bbbbbbbbbbbb"}'))
    def test_unreadable_live_site_still_deploys(self):
        self.assertTrue(self.check(side_effect=TimeoutError('isolated')))
        self.assertTrue(self.check(return_value=b'<html>'))
        self.assertTrue(self.check(return_value=b'{}'))
