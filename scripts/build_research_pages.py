"""Build a static reader from reviewed weekly Markdown. No other inputs are read."""
import argparse
from datetime import date
from html import escape
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
STYLE = '''
:root{color-scheme:dark;--surface:#0e1a2a;--ink:#edf3f7;--dim:#afbecc;--accent:#76e3d7;--line:#293b50}*{box-sizing:border-box}body{margin:0;background:#080f1b;color:var(--ink);font:16px/1.8 system-ui,sans-serif}main,header,footer{max-width:980px;margin:auto;padding:0 26px}header{display:flex;justify-content:space-between;gap:12px;align-items:center;min-height:76px;border-bottom:1px solid var(--line)}header a{font-weight:700;color:var(--ink)}header span,p,footer{color:var(--dim)}main{padding-top:30px;padding-bottom:60px}a{color:var(--accent);text-underline-offset:4px}h1{line-height:1.25;font-size:clamp(28px,6vw,57px);letter-spacing:-.03em;margin:.35em 0}.eyebrow,.pill{color:var(--accent);font-size:13px;letter-spacing:.1em}h2{font-size:clamp(21px,3vw,31px);margin-top:35px}h3{font-size:19px}h4{font-size:17px}.lead{font-size:18px}.issue{padding:22px 26px;background:var(--surface);border:1px solid var(--line);border-radius:15px;margin-top:28px}.issue a{display:block;font-weight:700;font-size:23px}.topics{list-style:none;padding:0;display:flex;gap:8px;flex-wrap:wrap}.topics li{padding:3px 12px;border:1px solid var(--line);border-radius:99px;color:var(--accent);font-size:14px}article{overflow-wrap:anywhere}article li{margin:.65em 0}article h2+ul{padding-left:22px}details{margin:26px 0;padding:14px 18px;border:1px solid var(--line);border-radius:12px;background:var(--surface)}summary{cursor:pointer;color:var(--accent);font-weight:680}blockquote{margin:0;padding-left:15px;border-left:2px solid var(--accent);color:var(--dim)}footer{border-top:1px solid var(--line);padding-top:15px;padding-bottom:22px;font-size:14px}@media(max-width:480px){main,header,footer{padding-left:16px;padding-right:16px}}
'''


def inline(text):
    # Escape every unmatched span; format only known tokens. Never render source HTML.
    token = re.compile(r'<(https?://[^\s<>]+)>|\[([^\]\n]+)\]\((https?://[^\s<>()]+)\)|\*\*([^*\n]+)\*\*')
    parts, pos = [], 0
    for m in token.finditer(text):
        parts.append(escape(text[pos:m.start()]))
        if m[4]:
            parts.append('<strong>'+escape(m[4])+'</strong>')
        else:
            url = m[1] or m[3]
            parsed = urlsplit(url)
            if parsed.hostname and not parsed.username and not parsed.password:
                parts.append(f'<a href="{escape(url,quote=True)}" rel="noopener noreferrer">{escape(m[2] or url)}</a>')
            else:
                parts.append(escape(m[0]))
        pos = m.end()
    return ''.join(parts)+escape(text[pos:])


def render_report(text):
    parts, listing, folding = [], False, False
    for line in text.splitlines():
        line = line.strip()
        if line.startswith('- '):
            if not listing:
                parts.append('<ul>'); listing = True
            parts.append('<li>'+inline(line[2:])+'</li>')
            continue
        if listing:
            parts.append('</ul>'); listing = False
        if line == '<details>' and not folding:
            parts.append('<details><summary>原始检索清单与检索状态</summary>'); folding = True
        elif line == '</details>' and folding:
            parts.append('</details>'); folding = False
        elif line.startswith('<summary>') and folding:
            continue
        elif line.startswith('# '):
            continue  # page heading is supplied by its trusted filename
        elif heading := re.fullmatch(r'(#{2,4}) (.+)', line):
            n = len(heading[1]); parts.append(f'<h{n}>{inline(heading[2])}</h{n}>')
        elif line.startswith('> '):
            parts.append('<blockquote>'+inline(line[2:])+'</blockquote>')
        elif line:
            parts.append('<p>'+inline(line)+'</p>')
    if listing: parts.append('</ul>')
    if folding: parts.append('</details>')
    return '\n'.join(parts)


def page(title, content):
    return f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title><style>{STYLE}</style></head><body><header><a href="index.html">HARNESS LAB / 周报</a><span>公开资料 · 研究笔记</span></header><main>{content}</main><footer>检索与摘要用于筛选线索，不等于项目结果或原文复验。</footer></body></html>'''


def build(source, output):
    output.mkdir(parents=True, exist_ok=True)
    issues = []
    for file in sorted(source.glob('*.md'), reverse=True):
        if file.is_symlink() or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',file.stem):
            continue
        try: date.fromisoformat(file.stem)
        except ValueError: continue
        report = render_report(file.read_text(encoding='utf-8'))
        (output/(file.stem+'.html')).write_text(page('视频研究周报 · '+file.stem,
            f'<div class="eyebrow">每周发布 / {file.stem}</div><h1>视频研究周报</h1><article>{report}</article>'),encoding='utf-8')
        issues.append(file.stem)
    archive = ''.join(f'<div class="issue"><a href="{x}.html">{x} 周报 →</a></div>' for x in issues)
    if not archive: archive = '<p>还没有合并到主分支的周报。待审稿仍可在 PR 中阅读。</p>'
    (output/'index.html').write_text(page('视频研究周报', '<div class="eyebrow">WEEKLY RESEARCH</div><h1>视频研究周报</h1><p class="lead">先读中文要点，再展开原始来源。</p><ul class="topics"><li>视频上下文压缩</li><li>视频标注</li><li>Video-RSI</li></ul><h2>周报归档</h2>'+archive),encoding='utf-8')
    (output/'.nojekyll').touch()
    return len(issues)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,default=ROOT/'research/weekly')
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if a.out.exists(): p.error('--out must be a new directory (no stale pages)')
    print(f'{build(a.source,a.out)} issue(s) rendered')
