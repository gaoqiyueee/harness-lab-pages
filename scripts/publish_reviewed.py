"""Publish exactly one reviewed weekly PR to Pages in a single explicit action.
Requires local git + authenticated gh CLI. No PAT is read or accepted.
"""
import argparse
import base64
from datetime import date
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys

BASE = Path(__file__).resolve().parents[1]
PRIVATE_REPO = 'gaoqiyueee/harness-lab'
PAGES_REPO = 'gaoqiyueee/harness-lab-pages'


def run(args, cwd=None):
    return subprocess.run(args,cwd=cwd,text=True,capture_output=True,check=True).stdout


def fetch_reviewed(pr, day):
    info=__import__('json').loads(run(['gh','pr','view',str(pr),'--repo',PRIVATE_REPO,
      '--json','state,mergedAt,baseRefName,headRefName,author']))
    is_open=info['state']=='OPEN'
    is_merged=bool(info.get('mergedAt'))
    if (not is_open and not is_merged) or info['baseRefName']!='main' or info['author']['login']!='github-actions[bot]':
        raise ValueError('Expected an open or already-merged weekly discovery PR from github-actions[bot] targeting main.')
    branch=f'research/weekly-{day}'
    if info['headRefName']!=branch:
        raise ValueError(f'PR branch must be {branch}; got {info["headRefName"]}.')
    changed=run(['gh','pr','diff',str(pr),'--repo',PRIVATE_REPO,'--name-only']).splitlines()
    expected=f'research/weekly/{day}.md'
    if changed != [expected]:
        raise ValueError(f'PR must change only {expected}; got {changed!r}.')
    source_ref='main' if is_merged else branch
    item=__import__('json').loads(run(['gh','api',f'repos/{PRIVATE_REPO}/contents/{expected}?ref={source_ref}']))
    if item.get('encoding')!='base64':raise ValueError('Unexpected PR file encoding.')
    text=base64.b64decode(item['content']).decode('utf-8')
    if re.search(r'baidu-int\.com|localhost|/Users/|file://|\b(?:ghp_|github_pat_|sk-)[A-Za-z0-9_-]{16,}',text,re.I):
        raise ValueError('Potential private link, path or credential detected; stopped before publication.')
    # Only the executive summary is presented up front; source inventory stays collapsible.
    summary=text.split('<details>',1)[0].strip()
    if len(summary)<500 or not any(k in summary for k in ('本周','每周','视频研究周报')):
        raise ValueError('Expected a readable weekly summary before the source appendix.')
    return info,text,is_merged


def publication_action(repo, day, text):
    target=f'weekly/{day}.md'
    result=subprocess.run(['git','-C',str(repo),'show',f'HEAD:{target}'],text=True,capture_output=True)
    if result.returncode == 0:
        if result.stdout == text:
            return 'already-published'
        return 'already-published-different'
    (repo/'weekly').mkdir(exist_ok=True)
    (repo/target).write_text(text,encoding='utf-8')
    from build_research_pages import build
    build(repo/'weekly',repo/'docs/weekly')
    subprocess.run(['git','-C',str(repo),'add',target,f'docs/weekly/{day}.html','docs/weekly/index.html'],check=True)
    subprocess.run(['git','-C',str(repo),'diff','--cached','--check'],check=True)
    subprocess.run(['git','-C',str(repo),'commit','-m',f'Publish reviewed weekly research {day}'],check=True)
    subprocess.run(['git','-C',str(repo),'push','origin','main'],check=True)
    return 'published'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pr',type=int,required=True,help='weekly discovery PR number')
    p.add_argument('--date',type=date.fromisoformat,help='optional; inferred from the weekly PR branch when omitted')
    p.add_argument('--confirm-public',action='store_true',required=True,
      help='After reviewing the exact PR, explicitly authorize publishing it to the public Internet and merging its source PR.')
    a=p.parse_args()
    if not a.confirm_public:p.error('explicit publication confirmation required')
    try:
        meta=__import__('json').loads(run(['gh','pr','view',str(a.pr),'--repo',PRIVATE_REPO,'--json','headRefName']))
        match=re.fullmatch(r'research/weekly-(\d{4}-\d{2}-\d{2})',meta['headRefName'])
        if not match:raise ValueError('PR branch is not a dated weekly report.')
        day=a.date.isoformat() if a.date else match.group(1)
        if day!=match.group(1):raise ValueError('Date does not match weekly PR branch.')
        _,text,is_merged=fetch_reviewed(a.pr,day)
        if not (BASE/'.git').is_dir():raise ValueError('Run inside the checked-out Pages repository.')
        if run(['git','status','--porcelain'],cwd=BASE).strip():raise ValueError('Pages working tree is not clean.')
        if run(['git','branch','--show-current'],cwd=BASE).strip()!='main':raise ValueError('Pages checkout must be on main.')
        if PAGES_REPO not in run(['git','remote','get-url','origin'],cwd=BASE):raise ValueError('Unexpected Pages remote.')
        run(['git','pull','--ff-only','origin','main'],cwd=BASE)
        result=publication_action(BASE,day,text)
        # The same explicit confirmation authorizes archiving the reviewed source PR after publication.
        run(['gh','pr','merge',str(a.pr),'--repo',PRIVATE_REPO,'--merge'])
        print(f'{result}: reviewed report; archived its private PR.')
        print(f'https://gaoqiyueee.github.io/harness-lab-pages/weekly/{day}.html')
    except (ValueError,subprocess.CalledProcessError) as exc:
        detail=getattr(exc,'stderr','').strip()
        print(f'Publication stopped: {exc}'+(f'\n{detail}' if detail else ''),file=sys.stderr)
        raise SystemExit(1)


if __name__=='__main__':main()
