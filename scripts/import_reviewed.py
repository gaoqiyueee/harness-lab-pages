"""Copy exactly one publication-approved report from a private main commit; rebuild the site."""
import argparse
from datetime import date
from pathlib import Path
import re
import subprocess

from build_research_pages import build
from subprocess import CalledProcessError

BASE = Path(__file__).resolve().parents[1]


def git(repo, *args):
    return subprocess.run(['git','-C',str(repo),*args], check=True, capture_output=True, text=True).stdout


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private-repo',type=Path,required=True)
    p.add_argument('--date',type=date.fromisoformat,required=True)
    p.add_argument('--confirm-public',action='store_true',required=True,
                   help='Attest that the report was read and approved for public Internet distribution.')
    args=p.parse_args()
    repo=args.private_repo.expanduser().resolve()
    day=args.date.isoformat()
    try:
        git(repo,'fetch','origin','main')
        head=git(repo,'rev-parse','--verify','FETCH_HEAD^{commit}').strip()
        report=git(repo,'show',head+':research/weekly/'+day+'.md')
    except CalledProcessError as exc:
        if exc.cmd[-1].endswith('.md') or 'path' in exc.stderr.lower():
            p.error(f'research/weekly/{day}.md is not on private origin/main. Review and merge that day’s private research PR first; this exporter intentionally refuses unmerged PR branches.')
        p.error('Could not read latest private origin/main. Check network and private-repo access, then retry.')
    # Basic guard, not a substitute for the explicit human publication review.
    if re.search(r'baidu-int\.com|localhost|/Users/|file://|\b(?:ghp_|github_pat_|sk-)[A-Za-z0-9_-]{16,}',report,re.I):
        p.error('suspected private link, path or credential; redact and re-review before exporting')
    if not report.strip(): p.error('empty report')
    if '<!-- publication-status: reviewed -->' not in report:
        p.error('report is a discovery draft. A human must curate a readable brief, verify primary sources, and mark publication-status: reviewed before export.')
    summary=report.split('<details>',1)[0]
    if len(summary.strip()) < 700 or '本周' not in summary:
        p.error('public summary is too thin; write a readable weekly brief before export')
    (BASE/'weekly').mkdir(exist_ok=True)
    (BASE/'weekly'/f'{day}.md').write_text(report,encoding='utf-8')
    print(f'{build(BASE/"weekly",BASE/"docs/weekly")} issue(s) rendered; inspect and commit explicitly.')


if __name__=='__main__': main()
