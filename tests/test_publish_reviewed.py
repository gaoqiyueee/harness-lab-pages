from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from scripts.publish_reviewed import publication_action

class Publish(unittest.TestCase):
    def test_idempotent_after_pages_push_before_pr_merge(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/'weekly').mkdir();(root/'weekly/2026-12-16.md').write_text('reviewed')
            proc=subprocess.CompletedProcess([],0,'reviewed','')
            with patch('scripts.publish_reviewed.subprocess.run',return_value=proc):
                self.assertEqual(publication_action(root,'2026-12-16','reviewed'),'already-published')

    def test_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/'weekly').mkdir();(root/'weekly/2026-12-16.md').write_text('older')
            proc=subprocess.CompletedProcess([],0,'older','')
            with patch('scripts.publish_reviewed.subprocess.run',return_value=proc):
                with self.assertRaisesRegex(ValueError,'refusing to overwrite'):
                    publication_action(root,'2026-12-16','new')
