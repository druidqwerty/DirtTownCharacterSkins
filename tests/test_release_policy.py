"""Offline tests for the Workshop preflight. Never initialize Steam or send requests."""
from contextlib import redirect_stdout
from io import BytesIO, StringIO
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

STAGE = Path(__file__).resolve().parents[1] / 'workshop'
sys.path.insert(0, str(STAGE))
import dt_skins_wsupload as ws


class GuidePolicy(unittest.TestCase):
    def test_only_the_existing_public_guide(self):
        clean = dict(result=1, banned=0, visibility=0, publishedfileid=str(ws.WORKSHOP_ID),
                     consumer_app_id=5275590, creator=str(ws.OWNER_ID))
        self.assertTrue(ws.can_update(clean))
        for key, wrong in [('result', 9), ('banned', 1), ('visibility', 1), ('publishedfileid', 0),
                           ('consumer_app_id', 1), ('creator', 'other')]:
            with self.subTest(key=key):
                self.assertFalse(ws.can_update({**clean, key: wrong}))
                self.assertFalse(ws.can_update({k: v for k, v in clean.items() if k != key}))

    def test_unavailable_does_not_start_a_submission(self):
        rows = [{'result': 9, 'publishedfileid': str(ws.WORKSHOP_ID)}]
        data = json.dumps({'response': {'publishedfiledetails': rows}}).encode()
        with patch.object(sys, 'argv', ['ws', str(STAGE), 'no submission', '--desc-only']), \
             patch.object(ws.urllib.request, 'urlopen', return_value=BytesIO(data)), \
             patch.object(ws, 'init_steam') as init, redirect_stdout(StringIO()):
            with self.assertRaises(SystemExit):
                ws.main()
            init.assert_not_called()

    def test_draft_metadata(self):
        for lang in ('en', 'ru'):
            with self.subTest(lang=lang):
                page = ws.read_page(STAGE / f'workshop_{lang}.txt')
                text = page['description']
                self.assertLessEqual(len(text.encode('utf-8')), 7999)
                self.assertIn('Save-Guard', text)
                self.assertIn('VirusTotal', text)
                self.assertIn('MIT', text.splitlines()[-1])


if __name__ == '__main__':
    unittest.main()
