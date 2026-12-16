from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from scripts.publish_reviewed import publication_action, fetch_reviewed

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

    def test_validates_bot_author_and_date_branch(self):
        import json
        from unittest.mock import patch
        info={'state':'OPEN','baseRefName':'main','headRefName':'research/weekly-2026-12-16','author':{'login':'github-actions[bot]'}}
        report='\n'.join(['# Weekly']+['本周摘要：已经人工阅读并确认可以公开。']*35+['<details>','raw','</details>'])
        content={'encoding':'base64','content':__import__('base64').b64encode(report.encode()).decode()}
        with patch('scripts.publish_reviewed.run',side_effect=[json.dumps(info),'research/weekly/2026-12-16.md',json.dumps(content)]):
            self.assertEqual(fetch_reviewed(7,'2026-12-16')[1],report)
