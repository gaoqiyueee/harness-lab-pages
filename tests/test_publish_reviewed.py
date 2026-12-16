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

    def test_different_existing_report_is_left_untouched(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/'weekly').mkdir();(root/'weekly/2026-12-16.md').write_text('older')
            proc=subprocess.CompletedProcess([],0,'older','')
            with patch('scripts.publish_reviewed.subprocess.run',return_value=proc):
                self.assertEqual(publication_action(root,'2026-12-16','new'),'already-published-different')
            self.assertEqual((root/'weekly/2026-12-16.md').read_text(),'older')

    def test_validates_bot_author_and_date_branch(self):
        import json
        from unittest.mock import patch
        info={'state':'OPEN','mergedAt':None,'baseRefName':'main','headRefName':'research/weekly-2026-12-16','author':{'login':'github-actions[bot]'}}
        report='\n'.join(['# Weekly']+['本周摘要：已经人工阅读并确认可以公开。']*35+['<details>','raw','</details>'])
        content={'encoding':'base64','content':__import__('base64').b64encode(report.encode()).decode()}
        with patch('scripts.publish_reviewed.run',side_effect=[json.dumps(info),'research/weekly/2026-12-16.md',json.dumps(content)]):
            info_out, text_out, merged = fetch_reviewed(7,'2026-12-16')
            self.assertEqual(text_out,report)
            self.assertFalse(merged)

    def test_merged_pr_reads_main_report(self):
        import json
        from unittest.mock import patch
        import base64
        from scripts.publish_reviewed import fetch_reviewed
        info={'state':'CLOSED','mergedAt':'2026-12-16T00:00:00Z','baseRefName':'main','headRefName':'research/weekly-2026-12-16','author':{'login':'github-actions[bot]'}}
        report='本周研究周报 ' + '审阅内容。'*150
        content={'encoding':'base64','content':base64.b64encode(report.encode()).decode()}
        with patch('scripts.publish_reviewed.run',side_effect=[json.dumps(info),'research/weekly/2026-12-16.md',json.dumps(content)]) as mocked:
            self.assertTrue(fetch_reviewed(1,'2026-12-16')[2])
            self.assertIn('ref=main',mocked.call_args_list[-1].args[0][-1])

    def test_existing_different_public_report_is_preserved(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/'weekly').mkdir();(root/'weekly/2026-12-16.md').write_text('curated public version')
            proc=subprocess.CompletedProcess([],0,'curated public version','')
            with patch('scripts.publish_reviewed.subprocess.run',return_value=proc):
                self.assertEqual(publication_action(root,'2026-12-16','private merged draft'),'already-published-different')
            self.assertEqual((root/'weekly/2026-12-16.md').read_text(),'curated public version')
