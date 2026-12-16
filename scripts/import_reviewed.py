"""Copy exactly one publication-approved report from a private main commit; rebuild the site."""
import argparse
from datetime import date
from pathlib import Path
import re
import subprocess

from build_research_pages import build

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
    head=git(args.private_repo,'rev-parse','--verify','refs/remotes/origin/main^{commit}').strip()
    day=args.date.isoformat()
    report=git(args.private_repo,'show',head+':research/weekly/'+day+'.md')
    # Basic guard, not a substitute for the explicit human publication review.
    if re.search(r'baidu-int\.com|localhost|/Users/|file://|\b(?:ghp_|github_pat_|sk-)[A-Za-z0-9_-]{16,}',report,re.I):
        p.error('suspected private link, path or credential; redact and re-review before exporting')
    if not report.strip(): p.error('empty report')
    (BASE/'weekly').mkdir(exist_ok=True)
    (BASE/'weekly'/f'{day}.md').write_text(report,encoding='utf-8')
    print(f'{build(BASE/"weekly",BASE/"docs/weekly")} issue(s) rendered; inspect and commit explicitly.')


if __name__=='__main__': main()
