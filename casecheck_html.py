"""Portable, script-free HTML reports for Git Casecheck."""
from html import escape
import unicodedata


def visible(path):
    # Keep control characters, directional overrides and invalid bytes visible.
    return escape(''.join(c if c.isprintable() else ascii(c)[1:-1] for c in path))


def group_card(number, paths, known=False):
    """Mark the portion of each name between the shared prefix and suffix."""
    from os.path import commonprefix
    left = len(commonprefix(paths))
    tail = len(commonprefix([p[left:][::-1] for p in paths]))
    rows = []
    for path in paths:
        end = len(path) - tail
        rows.append(f'<li><code>{visible(path[:left])}<mark>{visible(path[left:end])}</mark>'
                    f'{visible(path[end:])}</code></li>')
    label = 'Existing' if known else 'Review'
    kind = 'Unicode normalization' if len({unicodedata.normalize("NFC", p) for p in paths}) == 1 else 'Case folding'
    return (f'<article><div class="meta"><span>{label} &nbsp; {number:02}</span>'
            f'<span>{kind}</span></div><ul>{"".join(rows)}</ul></article>')


def render(report, example=False):
    conflicts = report['conflicts']
    old = report.get('existing', [])
    scope = 'Comparison' if 'existing' in report else 'Full scan'
    if example:
        scope = 'Sample review'
    title = ('Review path conflicts' if conflicts else
             'No new conflicts' if 'existing' in report else 'No conflicts found')
    intro = ('Highlighted names can map to the same location on a case-insensitive volume.'
             if conflicts else 'The selected paths passed the comparison rules.')
    metrics = [(report['paths'], 'Tracked paths'),
               (len(conflicts), 'New groups' if 'existing' in report else 'Conflict groups')]
    if 'existing' in report:
        metrics.append((len(old), 'Existing groups'))
    stats = ''.join(f'<div><dt>{label}</dt><dd>{value:,}</dd></div>' for value, label in metrics)
    cards = ''.join(group_card(i, g) for i, g in enumerate(conflicts, 1))
    if old:
        cards += (f'<details><summary>Existing groups ({len(old)}) · excluded from the result</summary>'
                  + ''.join(group_card(i, g, True) for i, g in enumerate(old, 1)) + '</details>')
    if conflicts:
        cards += ('<aside><strong>How to resolve</strong><p>Inspect both paths on a case-sensitive '
                  'volume. Rename distinct assets with <code>git mv</code>, update references, '
                  'then check the index again.</p></aside>')
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>{title} · Git Casecheck</title><style>{STYLE}</style></head>
<body><main><header><div class="brand"><svg aria-hidden="true" width="32" height="32"
viewBox="0 0 32 32"><rect width="32" height="32" fill="#b7f9cc" rx="9"/>
<path d="M8 9v14m0-7h7q8 0 8-7m-8 7q8 0 8 7" fill="none" stroke="#142c2b" stroke-width="3"/>
</svg>Git Casecheck</div><span class="scope">{scope}</span></header>
<section class="hero"><h1>{title}</h1><p>{intro}</p><dl>{stats}</dl></section>
{cards}<footer>Git Casecheck &nbsp; / &nbsp; Unicode case folding + NFC</footer></main></body></html>"""


STYLE = """
*{box-sizing:border-box}
body{margin:0;background:#f3f6f7;color:#152e32;font:16px/1.5 system-ui,sans-serif}
main{width:min(790px,94%);margin:32px auto}
header,.brand,.meta,dl{display:flex;align-items:center}
header,.meta{justify-content:space-between;gap:8px;flex-wrap:wrap}
header{margin:0 2px 22px}
.brand{font-size:19px;font-weight:720;letter-spacing:-.7px;gap:10px}
.scope,.meta,dt,footer{font:600 12px/1.6 ui-monospace,monospace;text-transform:uppercase;letter-spacing:1px}
.scope,footer{color:#4a6367}
.hero{background:#102e32;color:#fff;padding:clamp(20px,5vw,36px);border-radius:20px}
h1{margin:0;line-height:1.13;font-size:clamp(29px,5vw,44px);letter-spacing:-1.6px}
p{margin:10px 0 0}.hero p{color:#c5d9d9}
dl{margin:28px 0 0;padding-top:20px;border-top:1px solid #406163;gap:12px}
dl>div{flex:1;display:flex;flex-direction:column-reverse}
dd{font-size:32px;line-height:1.3;margin:0;font-weight:620;color:#b7f9cc}
dt{font-weight:500;color:#d0e4e6}
article,details,aside{background:white;border:1px solid #d6e0e1;border-radius:16px;padding:22px;margin-top:16px}
article{break-inside:avoid}
.meta{color:#53696e}.meta span:first-child{color:#a03916}
ul{list-style:none;padding:0;margin:13px 0 0}li{padding:9px 14px;background:#f4f6f8}
li+li{border-top:1px solid #dde5e7}
code{font:600 16px/1.6 ui-monospace,monospace;white-space:pre-wrap;overflow-wrap:anywhere;unicode-bidi:isolate}
mark{background:#ffe0cb;color:#922e08;border-radius:3px;text-decoration:underline}
summary{cursor:pointer;font-weight:600}details .meta span:first-child{color:#526a76}
details mark{background:#dce7ec;color:#294854}
aside{background:#e2f5ee;border-color:#cfe7dd}footer{text-align:center;margin:26px 0}
@media(max-width:500px){main{margin:20px auto}dt{font-size:10px;letter-spacing:0}article,details,aside{padding:15px}.scope{font-size:10px}.brand{font-size:17px}li{padding:8px}dl{align-items:flex-start}}
@media print{body{background:white}.hero{background:white;color:black;border:1px solid}dd,dt,.hero p{color:black}main{width:100%;margin:0}}
"""
