"""Build preview.html (style guide) from themes/color-theme.json.  Run: python3 tools/preview.py"""
import json, re, html, pathlib

root = pathlib.Path(__file__).resolve().parent.parent
raw = re.sub(r'^\s*//.*$', '', (root / 'themes/color-theme.json').read_text(), flags=re.M)
theme = json.loads(re.sub(r',(\s*[}\]])', r'\1', raw))
C, TOK = theme['colors'], theme['tokenColors']
SEM = {k: (v['foreground'] if isinstance(v, dict) else v) for k, v in theme['semanticTokenColors'].items()}  # rules may be {foreground, bold}


def tok(scope):
    hit = None
    for r in TOK:
        s = r['scope'] if isinstance(r['scope'], list) else [x.strip() for x in r['scope'].split(',')]
        if scope in s and 'foreground' in r['settings']:
            hit = r['settings']['foreground'].lower()  # last match wins, as in TextMate
    return hit


def lum(h):
    h = h.lstrip('#')[:6]
    ch = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    ch = [c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4 for c in ch]
    return .2126 * ch[0] + .7152 * ch[1] + .0722 * ch[2]


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + .05) / (lb + .05)


# syntax roles (what the code sample uses) -> resolved colour
S = dict(
    kw=tok('keyword'), op=tok('keyword.operator'), const=tok('constant.language'), com=tok('comment'),
    str=tok('string'), num=tok('constant.numeric'), var=tok('variable'), param=tok('variable.parameter'),
    call=tok('meta.function-call'), fn=SEM.get('function.definition', C['editor.foreground']).lower(), cls=SEM.get('class.definition', C['editor.foreground']).lower(),
    builtin=SEM['function.builtin'].lower(), deco=SEM['*.decorator'].lower(), self=SEM['selfParameter'].lower(),
    meth=SEM.get('method.definition', C['editor.foreground']).lower(), hint=tok('support.type'), prop=SEM['property'].lower(), magic=SEM['*.special-method'].lower(),
    plain=C['editor.foreground'].lower(), esc=tok('constant.character.escape'), none=SEM['builtinConstant'].lower(), ro=SEM['variable.readonly'].lower(),
)
SROLE = {  # label shown on the page
    'kw': 'keyword / storage', 'op': 'operator', 'const': 'constant.language', 'com': 'comment', 'str': 'string',
    'num': 'number', 'var': 'variable', 'param': 'parameter', 'call': 'function call', 'fn': 'function declaration',
    'cls': 'class declaration', 'builtin': 'builtin function / exception', 'deco': 'decorator', 'self': 'self parameter',
    'meth': 'method definition', 'hint': 'builtin type', 'prop': 'property', 'magic': 'special method', 'plain': 'plain / punctuation',
    'esc': 'escape', 'none': 'None (builtin constant)', 'ro': 'readonly variable',
}

# palette: every distinct colour, with where it is used
use = {}
for k, v in C.items():
    use.setdefault(v.lower(), []).append(k)
for k, v in S.items():
    use.setdefault(v, []).append('syntax: ' + SROLE[k])
bg = C['editor.background'].lower()


def group(h, keys):
    if all(k.startswith('syntax') for k in keys): return 'Syntax'
    if any('ackground' in k for k in keys) and not any(k.startswith('syntax') for k in keys) and len(h) == 7: return 'Surfaces'
    return 'UI foreground, borders, accents'


def swatch(h, keys):
    c = f'{contrast(h, bg):.1f}:1' if len(h) == 7 else 'alpha'
    ks = ', '.join(keys[:4]) + (f' +{len(keys) - 4}' if len(keys) > 4 else '')
    return (f'<div class="sw"><i style="background:{h}"></i><b>{h}</b><u>{c}</u><span>{html.escape(ks)}</span></div>')


groups = {}
for h, keys in sorted(use.items(), key=lambda kv: -lum(kv[0])):
    groups.setdefault(group(h, keys), []).append(swatch(h, keys))
palette = ''.join(f'<h3>{g} <small>{len(v)}</small></h3><div class="grid">{"".join(v)}</div>'
                  for g, v in (('Surfaces', groups.get('Surfaces', [])), ('UI foreground, borders, accents', groups['UI foreground, borders, accents']), ('Syntax', groups['Syntax'])))

# Hand-coloured copy of examples/preview_sample.py; open that file in VS Code to compare.
code0 = '''<span class="com"># Trial runner — scores one seed.</span>
<span class="kw">from</span> <span class="plain">dataclasses</span> <span class="kw">import</span> <span class="plain">dataclass</span>

<span class="deco">@dataclass</span>
<span class="kw">class</span> <span class="cls">Trial</span><span class="plain">:</span>
    <span class="prop">seed</span><span class="plain">:</span> <span class="hint">int</span> <span class="op">=</span> <span class="num">0</span>
    <span class="prop">tags</span><span class="plain">:</span> <span class="hint">list</span><span class="plain">[</span><span class="hint">str</span><span class="plain">]</span> <span class="op">=</span> <span class="plain">[]</span>
    <span class="ro">MAX_STEPS</span> <span class="op">=</span> <span class="num">1_000</span>

    <span class="kw">def</span> <span class="meth">__init__</span><span class="plain">(</span><span class="self">self</span><span class="plain">,</span> <span class="param">seed</span><span class="plain">:</span> <span class="hint">int</span><span class="plain">)</span> <span class="op">-&gt;</span> <span class="none">None</span><span class="plain">:</span>
        <span class="self">self</span><span class="plain">.</span><span class="prop">seed</span> <span class="op">=</span> <span class="param">seed</span>

    <span class="kw">def</span> <span class="meth">score</span><span class="plain">(</span><span class="self">self</span><span class="plain">,</span> <span class="param">xs</span><span class="plain">:</span> <span class="hint">list</span><span class="plain">[</span><span class="hint">float</span><span class="plain">])</span> <span class="op">-&gt;</span> <span class="hint">float</span><span class="plain">:</span>
        <span class="kw">if</span> <span class="kw">not</span> <span class="param">xs</span><span class="plain">:</span>
            <span class="kw">raise</span> <span class="builtin">ValueError</span><span class="plain">(</span><span class="str">"empty</span><span class="esc">\\n</span><span class="str">input"</span><span class="plain">)</span>
        <span class="var">total</span> <span class="op">=</span> <span class="builtin">sum</span><span class="plain">(</span><span class="param">x</span> <span class="op">*</span> <span class="num">0.5</span> <span class="kw">for</span> <span class="param">x</span> <span class="kw">in</span> <span class="param">xs</span><span class="plain">)</span>
        <span class="kw">return</span> <span class="call">round</span><span class="plain">(</span><span class="var">total</span> <span class="op">/</span> <span class="builtin">len</span><span class="plain">(</span><span class="param">xs</span><span class="plain">),</span> <span class="num">3</span><span class="plain">)</span> <span class="kw">if</span> <span class="const">True</span> <span class="kw">else</span> <span class="num">0.0</span>

<span class="kw">def</span> <span class="fn">run</span><span class="plain">(</span><span class="param">t</span><span class="plain">:</span> <span class="cls">Trial</span><span class="plain">)</span> <span class="op">-&gt;</span> <span class="hint">float</span><span class="plain">:</span>
    <span class="kw">return</span> <span class="param">t</span><span class="plain">.</span><span class="call">score</span><span class="plain">([</span><span class="num">1.0</span><span class="plain">])</span>'''

code = code0
def pastel(h, pct=10):  # lower HSL saturation by pct% (relative), keep hue and lightness
    import colorsys
    r, g, b = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    hh, l, sat = colorsys.rgb_to_hls(r, g, b)
    return '#' + ''.join(f'{round(c * 255):02x}' for c in colorsys.hls_to_rgb(hh, l, sat * (1 - pct / 100)))
AFTER = dict(kw='#c194ff', op='#f78e8e', str='#5bec95', com='#576976', call='#d4dce4', fn='#d4dce4', meth='#d4dce4', builtin=pastel('#ffea6b'),
             magic='#d4dce4', cls=S['cls'], hint='#8490cd', const='#ffa763', num=S['num'], none='#ffa763', ro='#ffa763',
             deco='#fa8edc', esc='#ff8ad1', param=pastel('#6fd3e6'), var='#abb3b9', prop='#abb3b9', plain='#abb3b9', self='#828588')
assert set(AFTER) == set(S), set(S) ^ set(AFTER)
def scoped(scope, m): return ''.join(f'.{scope} .{k}{{color:{v}}}' for k, v in m.items())
CP = {**AFTER, 'builtin': '#f6ed6f', 'magic': '#f6ed6f', 'param': '#0ecee6'}  # CP2077 yellow / cyan / red (third-party hex)
def scoped_var(scope, pre, m): return ''.join(f'.{scope} .{k}{{color:var(--{pre}-{k})}}' for k in m)
def root_vars(pre, m): return ''.join(f'--{pre}-{k}:{v};' for k, v in m.items())
# Proposed C: red / cyan / amber only (+ neutrals), after the Cyberpunk 2077 UI
UI = dict(kw='#ff6a80', op='#e08080', deco='#bd4242', esc='#bd4242', cls='#f6ed6f', builtin='#e0b070', magic='#e0b070', const='#e0b070',
          none='#e0b070', ro='#e0b070', hint='#b8924d', param='#0ecee6', str='#8fe3ee', num='#4fb8c8', fn='#d4dce4', meth='#d4dce4',
          call='#d4dce4', var='#abb3b9', prop='#abb3b9', plain='#abb3b9', self='#828588', com='#576976')
assert set(UI) == set(S), set(UI) ^ set(S)
cmp_css = scoped('before', S) + scoped_var('after', 'af', AFTER) + scoped_var('cp', 'cp', CP) + scoped_var('ui', 'ui', UI) + ':root{' + root_vars('af', AFTER) + root_vars('cp', CP) + root_vars('ui', UI) + '}' + '.after .fn,.after .meth,.cp .fn,.cp .meth,.ui .fn,.ui .meth{font-weight:700}'
def cell(c, ref):
    return f'<td><i style="background:{c}"></i>{c}</td>' if c != ref else '<td class="same">same</td>'
cmp_rows = ''.join(f'<tr><td>{SROLE[k]}</td><td><i style="background:{S[k]}"></i>{S[k]}</td>{cell(AFTER[k], S[k])}{cell(CP[k], AFTER[k])}{cell(UI[k], CP[k])}</tr>' for k in S if k != 'magic')
def pane(title, cls): return f'<div><h3>{title}</h3><div class="win {cls}"><pre>{code}</pre></div></div>'
syncmp = ('<div class="row cmp">' + pane('Before', 'before') + pane('After (Proposed)', 'after') + pane('After (Cyberpunk)', 'cp') + pane('Proposed C: CP77 UI (red / cyan / amber)', 'ui') + '</div>'
          '<table class="st" style="margin-top:16px"><tr><th>role</th><th>before</th><th>after (proposed)</th><th>after (cyberpunk, vs proposed)</th><th>C: CP77 UI (vs cyberpunk)</th></tr>' + cmp_rows + '</table>')
vars_css = ';'.join(f'--{k.replace(".", "-")}:{v}' for k, v in C.items())
syn_css = ''.join(f'.{k}{{color:{v}}}' for k, v in S.items()) + '.com{font-style:normal}'
import colorsys
def odd(h):
    r,g,b=[int(h[i:i+2],16)/255 for i in (1,3,5)]
    _,sat,v=colorsys.rgb_to_hsv(r,g,b)
    return sat>.9 and v>.85
oddhtml=''.join(f'<div class="warn"><i style="background:{h}"></i><b>{h}</b> — '+html.escape(', '.join(k)) +'</div>'
                for h,k in use.items() if len(h)==7 and odd(h) and not any(x.startswith('syntax') for x in k)) or '<p class="note">none</p>'
WORD = dict(kw='if / def', op='+ = &lt;', const='True', com='# note', str='"text"', num='42', var='total', param='xs',
            call='print()', fn='run()', cls='Trial', meth='score()', builtin='len', deco='@dataclass', self='self', hint='int',
            prop='.seed', plain='( ) , :', esc='\\n', none='None', ro='MAX_STEPS', magic='')
byc = {}
for k, v in S.items():
    if k != 'magic': byc.setdefault(v, []).append(k)
rows = ''
for k, v in S.items():
    if k == 'magic': continue
    sh = [SROLE[o] for o in byc[v] if o != k]
    rows += (f'<tr><td><i style="background:{v}"></i></td><td>{SROLE[k]}</td><td style="color:{v}">{WORD[k]}</td><td>{v}</td>'
             f'<td class="{"shr" if sh else ""}">{"shared with " + ", ".join(sh) if sh else ""}</td></tr>')
struct = (f'<p class="note">{len(byc)} distinct colours for {sum(len(x) for x in byc.values())} roles. '
          'Rows marked <b>shared</b> use a colour another role also uses.</p><table class="st">' + rows + '</table>')
GIT = [  # (label, letter, theme key, proposed)
    ('added', 'A', 'added', '#7fc99a'), ('modified', 'M', 'modified', '#e0b070'), ('stage_modified', 'M', 'stageModified', '#f0d28c'),
    ('untracked', 'U', 'untracked', '#7aa8d6'), ('ignored', 'I', 'ignored', '#66717b'), ('conflicting', 'C', 'conflicting', '#e879b0'),
    ('submodule', 'S', 'submodule', '#a592d6'), ('renamed', 'R', 'renamed', '#6db8a8'), ('deleted', 'D', 'deleted', '#b86b6b'),
    ('stage_deleted', 'D', 'stageDeleted', '#e08080')]
def gcol(title, pick):
    rows = ''.join(f'<div class="f" style="color:{pick(k, n)}"><span>{n}.py</span><em>{pick(k, n)} {l}</em></div>' for n, l, k, n2 in GIT for n in [n] for _ in [0])
    return f'<div class="side"><div class="hd">{title}</div>{rows}</div>'
cur = lambda n, _: C[f'gitDecoration.{dict((a, k) for a, _l, k, _p in GIT)[n]}ResourceForeground'].lower()
new = lambda n, _: dict((a, p) for a, _l, _k, p in GIT)[n]
gitcmp = f'<div class="row">{gcol("Explorer", lambda k, n: cur(n, 0))}</div>'
legend = ''.join(f'<span><i style="background:{S[k]}"></i>{SROLE[k]}</span>' for k in S)
nums = ''.join(f'<div>{i}</div>' for i in range(1, code.count('\n') + 2))

FAMS = [  # (family, rule, roles) — hue says WHAT it is, brightness says how active
    ('Structure', 'Keywords that shape the program: purple.', ['kw']),
    ('Classes', 'Classes: soft red, wherever the name appears.', ['cls']),
    ('Builtin types', 'int, str, list: dim teal. Types recede so parameters lead.', ['hint']),
    ('Actions', 'Your functions, methods and calls: near-white. Definitions are bold. Brightness, not hue, marks the verbs.', ['fn', 'meth', 'call']),
    ('Builtin functions', 'len, sum, print and builtin exceptions like ValueError: yellow, the only use of yellow.', ['builtin']),
    ('Values', 'Text is green; fixed values (numbers, True, None, constants) are orange.', ['str', 'num', 'const', 'none', 'ro']),
    ('Meta', 'Things that annotate the code: decorators and string escapes: pink.', ['deco', 'esc']),
    ('Bindings', 'Parameters are bright cyan, the most visible binding; variables and properties stay plain; self recedes.', ['param', 'var', 'prop', 'self']),
    ('Glue', 'Operators are salmon, comments are dim grey.', ['op', 'com']),
]
def fam(n, rule, roles):
    sw = ''.join(f'<span class="lw" style="color:{AFTER[r]}{";font-weight:700" if r in ("fn", "meth") else ""}"><i style="background:{AFTER[r]}"></i>{WORD[r] or SROLE[r]}</span>' for r in roles)
    return f'<div class="fam"><b>{n}</b><p>{rule}</p><div>{sw}</div></div>'
lang = '<div class="fams">' + ''.join(fam(*f) for f in FAMS) + '</div>'
# take 2: canonical (fsgp report style + game rarity) vs the theme's softened versions
CANON = [  # (name, source, canonical hex, theme hex, what it colours)
    ('CP2077 yellow', 'cp2077?', '#fcec0c', AFTER['builtin'], 'builtin functions and exceptions'),
    ('CP2077 cyan', 'cp2077?', '#02d7f2', AFTER['param'], 'parameters (important)'),
    ('CP2077 red', 'cp2077?', '#ff1111', AFTER['cls'], 'classes (Trial): back to the Before colour, editable'),
    ('Builtin types', 'before', S['hint'], AFTER['hint'], 'int, str, list: the teal'),
    ('Decorators', 'before', S['deco'], AFTER['deco'], '@dataclass and string escapes'),
    ('Numbers', 'before', S['num'], AFTER['num'], 'numeric literals: back to cyan'),
    ('Legendary orange', 'rarity', '#ff8000', AFTER['num'], 'True, None, constants'),
    ('Epic purple', 'rarity', '#a335ee', AFTER['kw'], 'keywords'),
    ('Uncommon green', 'rarity', '#1eff00', AFTER['str'], 'strings'),
    ('Poor grey', 'rarity', '#9d9d9d', AFTER['var'], 'plain text, variables'),
]
def hsl(h):
    r, g, b = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    hh, l, sat = colorsys.rgb_to_hls(r, g, b)
    return hh * 360, sat, l
DIFF = [('', '', r'\item 30 runs of each method on each dataset'), ('-', 'removed', r'\item up to 6 hours per run to tune the'),
        ('-', 'removed', r'set<mark>, over a series of trials;</mark>'), ('+', 'inserted', r'\item <mark>one hyperparameter search space</mark> per'),
        ('+', 'inserted', r'\item <mark>up to 6 hours per run to tune the</mark>'), ('', '', r'\item a \emph{final fit} of up to 1 hour')]
GUT = {'inserted': 'added', 'removed': 'deleted'}
drows = ''.join(f'<div class="{k}" style="display:flex;background:var(--diffEditor-{k}LineBackground,none)"><b style="width:4px;background:var(--editorGutter-{GUT.get(k, "x")}Background,none)"></b>'
                f'<span style="width:28px;text-align:center;color:#66717b">{sg}</span><code style="white-space:pre;color:{S["plain"]}">{t}</code></div>' for sg, k, t in DIFF)
def diffrow(k):
    h = C[f'diffEditor.{k}Background']
    hh, sa, li = hsl(h[:7])
    ctrl = ''.join(f'<label>{nm}<input type="range" data-k="{kk}" min="0" max="{mx}" value="{v:.0f}"><output>{v:.0f}</output></label>'
                   for nm, kk, mx, v in (('H', 'h', 360, hh), ('S', 's', 100, sa * 100), ('L', 'l', 100, li * 100), ('A', 'a', 100, int(h[7:], 16) / 2.55)))
    return (f'<div class="cnr" data-roles="{k}Background" data-panes="diffEditor"><span class="sp"><i class="cur" style="background:{h}"></i></span>'
            f'<b style="grid-column:2/5">diffEditor.{k}Background</b><span><span class="curhex">{h}</span></span><em></em><u></u><div class="sl">{ctrl}</div></div>')
diffcmp = ('<style>.inserted mark{background:var(--diffEditor-insertedTextBackground)}.removed mark{background:var(--diffEditor-removedTextBackground)}.win mark{color:inherit}</style>'
           f'<div class="win" style="padding:8px 0;font-size:13px;line-height:1.7"><pre style="background:none;margin:0">{drows}</pre></div>'
           '<div class="cn" style="margin-top:12px">' + ''.join(diffrow(k) for k in ('insertedLine', 'insertedText', 'removedLine', 'removedText')) + '</div>')
TARGET = {  # canon name -> (roles, panes)
    'CP2077 yellow': (['builtin', 'magic'], ['cp']), 'CP2077 cyan': (['param'], ['cp']), 'CP2077 red': (['cls'], ['af', 'cp']),
    'Builtin types': (['hint'], ['af', 'cp']), 'Decorators': (['deco', 'esc'], ['af', 'cp']),
    'Numbers': (['num'], ['af', 'cp']), 'Legendary orange': (['const', 'none', 'ro'], ['af', 'cp']), 'Epic purple': (['kw'], ['af', 'cp']),
    'Uncommon green': (['str'], ['af', 'cp']), 'Poor grey': (['var', 'prop', 'plain'], ['af', 'cp'])}
def row(n, src, c, t, what):
    roles, panes = TARGET[n]
    if panes == ['cp']: t = CP[roles[0]]  # sliders start from the pane they control
    hh, sa, li = hsl(t)
    ctrl = ''.join(f'<label>{nm}<input type="range" data-k="{k}" min="0" max="{mx}" value="{v:.0f}"><output>{v:.0f}</output></label>'
                   for nm, k, mx, v in (('H', 'h', 360, hh), ('S', 's', 100, sa * 100), ('L', 'l', 100, li * 100)))
    where = 'both panes' if len(panes) == 2 else 'Cyberpunk pane'
    return (f'<div class="cnr" data-roles="{",".join(roles)}" data-panes="{",".join(panes)}"><span class="sp"><i style="background:{c}"></i><i class="cur" style="background:{t}"></i></span>'
            f'<b>{n}</b><span class="src">{src}</span><span>{c} → <span class="curhex">{t}</span></span><em>{what}</em>'
            f'<u>sat {hsl(c)[1]:.0%} → {hsl(t)[1]:.0%}</u><div class="sl">{ctrl}<small>→ {where}</small></div></div>')
canon_html = '<button id="copy">Copy picks as JSON</button><div class="cn">' + ''.join(row(*c) for c in CANON) + '</div>'
reds = [(h, k) for h, k in use.items() if len(h) == 7 and (hsl(h)[0] < 15 or hsl(h)[0] > 340) and hsl(h)[1] > .3 and .15 < hsl(h)[2] < .8]
reds_html = '<div class="grid">' + ''.join(swatch(h, k) for h, k in sorted(reds, key=lambda x: -lum(x[0]))) + '</div>'
take2 = (f'<p class="note">Left swatch: the canonical colour. Right: the one this theme uses (same hue family, lower saturation, so it sits in the UI). <b>cp2077?</b> = from third-party palette sites, not CD Projekt documentation.</p>{canon_html}'
         )

# named reds: UI = chrome, CODE = syntax text and states
REDS = [('UI reds', [('Red2', '#903b3b', 'selections, deep surfaces'), ('Red3', '#bd4242', 'active indicators, buttons, badges, selected activity item')]),
        ('Code reds', [('CodeRed0', '#e08080', 'operators; links and git deleted borrow it'), ('CodeRed1', '#ff6a80', 'classes, tags, errors, git staged-deleted')])]
def redcard(name, h, what):
    ks = [k for k in use.get(h, []) if not k.startswith('syntax')]
    return (f'<div class="steps"><div><i style="background:{h}"></i><b>{name} <small>{h} · {contrast(h, bg):.1f}:1</small></b><span>{what}</span>'
            f'<span>{html.escape(", ".join(ks[:3]) + (f" +{len(ks) - 3}" if len(ks) > 3 else ""))}</span></div></div>')
reds2 = ''.join(f'<h3>{g}</h3><div class="row">' + ''.join(redcard(*r) for r in rs) + '</div>' for g, rs in REDS) + \
    '<p class="note" style="margin-top:12px">Translucent reds not folded in: editor.inactiveSelectionBackground (#903b3b70, Red2 at 44%), editorIndentGuide.activeBackground1 (#d53e3e7c).</p>'


PROP = {'editor.inactiveSelectionBackground': '#20406270', 'editor.findMatchHighlightBackground': '#e0808038', 'editor.wordHighlightBackground': '#abb3b920'}
propvars = ';'.join(f'--{k.replace(".", "-")}:{v}' for k, v in PROP.items())
propchanges = '; '.join(f'{k}: {C[k]} → {v}' for k, v in PROP.items())
PROPB = {'editor.selectionBackground': '#903b3b', 'editor.inactiveSelectionBackground': '#903b3b70', 'editor.findMatchBackground': '#6b5424',
         'editor.findMatchHighlightBackground': '#e0b07038', 'editor.wordHighlightBackground': '#abb3b920'}
propvarsb = ';'.join(f'--{k.replace(".", "-")}:{v}' for k, v in PROPB.items())
propchangesb = '; '.join(f'{k}: {C[k]} → {v}' for k, v in PROPB.items())
GROUPS = [('Keywords', ['kw']), ('Operators', ['op']), ('Classes', ['cls']), ('Builtins: functions, exceptions, constants', ['builtin', 'magic', 'const', 'none', 'ro']),
          ('Builtin types', ['hint']), ('Parameters', ['param']), ('Strings', ['str']), ('Numbers', ['num']), ('Decorators and escapes', ['deco', 'esc']),
          ('Functions and calls (near-white, defs bold)', ['fn', 'meth', 'call']), ('Variables and properties', ['var', 'prop', 'plain'])]
def uirow(name, roles):
    t = UI[roles[0]]; hh, sa, li = hsl(t)
    ctrl = ''.join(f'<label>{nm}<input type="range" data-k="{k}" min="0" max="{mx}" value="{v:.0f}"><output>{v:.0f}</output></label>'
                   for nm, k, mx, v in (('H', 'h', 360, hh), ('S', 's', 100, sa * 100), ('L', 'l', 100, li * 100)))
    return (f'<div class="cnr" data-roles="{",".join(roles)}" data-panes="ui"><span class="sp"><i class="cur" style="background:{t}"></i></span>'
            f'<b style="grid-column:2/5">{name}</b><span><span class="curhex">{t}</span></span><em></em><u></u><div class="sl">{ctrl}</div></div>')
CHROME = {  # UI chrome overrides for the CP77 UI window mock: links/focus/progress cyan, modified amber, git in the three hues
    'textLink.foreground': '#8fe3ee', 'focusBorder': '#0ecee6', 'progressBar.background': '#0ecee6', 'extensionButton.prominentBackground': '#0ecee6',
    'statusBar.debuggingBackground': '#e0b070', 'editorLineNumber.activeForeground': '#f6ed6f', 'editorInlayHint.foreground': '#4fb8c8',
    'gitDecoration.addedResourceForeground': '#8fe3ee', 'gitDecoration.modifiedResourceForeground': '#e0b070',
    'gitDecoration.stageModifiedResourceForeground': '#f6ed6f', 'gitDecoration.untrackedResourceForeground': '#4fb8c8',
    'gitDecoration.ignoredResourceForeground': '#66717b', 'gitDecoration.conflictingResourceForeground': '#ff6a80',
    'gitDecoration.submoduleResourceForeground': '#0ecee6', 'gitDecoration.renamedResourceForeground': '#b8924d',
    'gitDecoration.deletedResourceForeground': '#e08080', 'gitDecoration.stageDeletedResourceForeground': '#ff6a80'}
uivars = ';'.join(f'--{k.replace(".", "-")}:{v}' for k, v in CHROME.items())
uisec = ('<p class="note">Everything restricted to the three Cyberpunk 2077 UI hues: red (danger, structure), cyan (data), amber and yellow (system, headline), plus neutral greys. '
         'Sliders edit the CP77 UI pane only.</p><div class="cn">' + ''.join(uirow(n, r) for n, r in GROUPS) + '</div>')
# UI red ramp: one hue (red), six lightness levels
RAMP = [('r1', 'Red0', '#4a1c1c', 'hover fills, subtle surfaces'), ('r2', 'Red1', '#6f2a2a', 'inactive selection, dim fills'),
        ('r3', 'Red2', '#903b3b', 'editor selection, current branch (graph badge text is dark, 2.6:1)'), ('r4', 'Red3', '#bd4242', 'indicators, buttons, status bar, selected activity item, remote indicator, graph lane 1'),
        ('r5', 'Red4', '#c76b6b', 'hover and active accents'), ('r6', 'Red5', '#d59090', 'focus outlines, highlighted text')]
def ramprow(i, name, h, what):
    hh, sa, li = hsl(h)
    ctrl = ''.join(f'<label>{nm}<input type="range" data-k="{k}" min="0" max="{mx}" value="{v:.0f}"><output>{v:.0f}</output></label>'
                   for nm, k, mx, v in (('H', 'h', 360, hh), ('S', 's', 100, sa * 100), ('L', 'l', 100, li * 100)))
    return (f'<div class="cnr" data-roles="{i}" data-panes="rr"><span class="sp"><i class="cur" style="background:{h}"></i></span>'
            f'<b>{name}</b><span class="src"></span><span class="curhex">{h}</span><em>{what}</em><u></u><div class="sl">{ctrl}</div></div>')
DARK_IDS = {'r4', 'r5', 'r6'}  # Red3-Red5 take dark text; Red0-Red2 take light text (see tools/contrast.py)
txt = lambda i: '#0c0f13' if i in DARK_IDS else '#ffffff'
ramp_vars = ''.join(f'--rr-{i}:{h};' for i, _n, h, _w in RAMP)
ramp_demo = ('<div class="rrs">' + ''.join(f'<div style="background:var(--rr-{i});color:{txt(i)}"><b>{n}</b><span>{contrast(txt(i), h):.1f}:1 {"dark" if i in DARK_IDS else "light"} text</span></div>' for i, n, h, _w in RAMP) + '</div>'
             '<div class="rrs mock"><span style="background:var(--rr-r1);color:#fff">hover</span><span style="background:var(--rr-r2);color:#fff">inactive selection</span>'
             '<span style="background:var(--rr-r3);color:#fff">selection</span><span style="background:var(--rr-r4);color:#0c0f13">button</span>'
             '<span style="background:var(--rr-r5);color:#0c0f13">hover accent</span><span style="background:var(--rr-r6);color:#0c0f13">tint</span>'
             '<span style="border:1px solid var(--rr-r5)">outline</span></div>')
ramp2 = ('<p class="note">One hue (red) at six lightness levels, Red0 (darkest) to Red5. '
         'Code reds stay separate: more saturated and slightly pink.</p>' + ramp_demo + '<div class="cn" style="margin-top:12px">' + ''.join(ramprow(*r) for r in RAMP) + '</div>')
# source control graph badges: one text colour (scmGraph.historyItemHoverLabelForeground) is shared by every badge
BT = C.get('scmGraph.historyItemHoverLabelForeground', '#0c0f13')  # default observed dark in VS Code 1.139; unset in the theme
GB = [('main (current)', C['scmGraph.historyItemRefColor']), ('origin/main', C['scmGraph.historyItemRemoteRefColor']), ('base ref', C['scmGraph.historyItemBaseRefColor'])] + \
     [(f'lane {i}', C[f'scmGraph.foreground{i}']) for i in range(1, 6)]
gchips = ''.join(f'<div class="gb"><span style="background:{c};color:var(--bt)">{n}</span><small>dark {contrast("#0c0f13", c):.1f}:1 · light {contrast("#ffffff", c):.1f}:1</small></div>' for n, c in GB)
graph2 = ('<p class="note">VS Code uses ONE text colour for every graph badge, so the badge for main (Red2) and the bright lane badges can not have opposite text colours. '
          'Try both:</p><p><button class="btn2" onclick="document.documentElement.style.setProperty(\'--bt\',\'#0c0f13\')">Dark text</button> '
          '<button class="btn2" onclick="document.documentElement.style.setProperty(\'--bt\',\'#ffffff\')">Light text</button></p><div class="gbs">' + gchips + '</div>')
# LaTeX: current server rules (before) vs proposed, same colour language
TX_ROLES = [('cm', 'Comments', '#576976', '#576976'), ('kw', 'Structure: \\documentclass, \\usepackage, \\begin, \\end', '#ba8ef7', '#c194ff'),
            ('env', 'Environment names: figure, itemize', '#abb3b9', '#f6ed6f'), ('sec', 'Section titles', '#ffea6b', '#ff6a80'),
            ('fmt', 'Formatting commands: \\textbf, \\emph', '#ba8ef7', '#d4dce4'), ('ref', 'Refs, cites, labels, urls', '#89ddff', '#0ecee6'),
            ('arg', 'Optional arguments [width=...]', '#abb3b9', '#8fe3ee'), ('math', 'Math content', '#ffa763', '#ffa763'),
            ('mop', 'Math operators and ^ _ & \\\\', '#ffa763', '#e08080'), ('delim', 'Math delimiters $ \\( \\)', '#576976', '#576976'),
            ('verb', 'Verbatim', '#abb3b9', '#5bec95'), ('txt', 'Body text', '#abb3b9', '#abb3b9')]
TXB = {k: b for k, _n, b, _a in TX_ROLES}; TXA = {k: a for k, _n, _b, a in TX_ROLES}
TXCODE = r'''<span class="cm">% proposal draft: sample paper</span>
<span class="kw">\documentclass</span><span class="arg">[11pt]</span>{<span class="env">article</span>}
<span class="kw">\usepackage</span><span class="arg">[utf8]</span>{<span class="env">inputenc</span>}

<span class="kw">\begin</span>{<span class="env">document</span>}
<span class="sec">\section{Introduction}</span><span class="kw"></span>
<span class="txt">We study </span><span class="fmt">\textbf{symbolic regression}</span><span class="txt"> as in </span><span class="ref">\cite{koza1992}</span><span class="txt">, see Fig.~</span><span class="ref">\ref{fig:a}</span><span class="txt">.</span>
<span class="txt">Inline math </span><span class="delim">$</span><span class="math">f(x)</span><span class="mop"> = </span><span class="math">x</span><span class="mop">^</span><span class="math">2</span><span class="mop"> + </span><span class="math">\alpha</span><span class="delim">$</span><span class="txt"> and code </span><span class="verb">\verb|run_one()|</span><span class="txt">.</span>

<span class="kw">\begin</span>{<span class="env">equation</span>}<span class="ref">\label{eq:a}</span>
  <span class="math">y</span><span class="mop"> = </span><span class="math">\sum_{i=1}^{n} w_i x_i</span>
<span class="kw">\end</span>{<span class="env">equation</span>}

<span class="kw">\begin</span>{<span class="env">tabular</span>}{<span class="env">lcr</span>}
  <span class="txt">a </span><span class="mop">&amp;</span><span class="txt"> b </span><span class="mop">&amp;</span><span class="txt"> c </span><span class="mop">\\</span>
<span class="kw">\end</span>{<span class="env">tabular</span>}
<span class="kw">\end</span>{<span class="env">document</span>}'''
tx_css = ''.join(f'.txb .{k}{{color:{v}}}' for k, v in TXB.items()) + ''.join(f'.txa .{k}{{color:var(--tx-{k})}}' for k in TXA) + ':root{' + ''.join(f'--tx-{k}:{v};' for k, v in TXA.items()) + '}.txa .sec{font-weight:700}.txb .sec{font-weight:700}.txa .fmt{font-weight:700}'
def txrow(k, name, h):
    hh, sa, li = hsl(h)
    ctrl = ''.join(f'<label>{nm}<input type="range" data-k="{kk}" min="0" max="{mx}" value="{v:.0f}"><output>{v:.0f}</output></label>' for nm, kk, mx, v in (('H', 'h', 360, hh), ('S', 's', 100, sa * 100), ('L', 'l', 100, li * 100)))
    return (f'<div class="cnr" data-roles="{k}" data-panes="tx"><span class="sp"><i style="background:{TXB[k]}"></i><i class="cur" style="background:{h}"></i></span>'
            f'<b style="grid-column:2/5">{name}</b><span><span class="curhex">{h}</span></span><em></em><u></u><div class="sl">{ctrl}</div></div>')
tex2 = ('<div class="row cmp"><div><h3>Before (current rules)</h3><div class="win txb"><pre>' + TXCODE + '</pre></div></div>'
        '<div><h3>Proposed</h3><div class="win txa"><pre>' + TXCODE + '</pre></div></div></div>'
        '<div class="cn" style="margin-top:12px">' + ''.join(txrow(k, n, a) for k, n, _b, a in TX_ROLES) + '</div>')

# explained rules: every syntax rule and the colour keys added to the theme, with a reason
RULE_WHY = {
    'Keys (JSON, YAML)': 'object keys are labels, so they take the light cyan, the same in JSON and YAML.',
    'JSON Key': 'JSON keys: light cyan (was purple, which is the keyword colour).',
    'YAML constants': 'true, false and null in the literal orange, like JSON.', 'YAML anchors and aliases': '&anchor and *alias are references: pink, like decorators.',
    'Markdown headings': 'headings in the class red, bold, like LaTeX sections.', 'Markdown bold and italic': 'bold text is plain colour in bold (not purple).',
    'Markdown italic': 'italic text is plain colour in italic.', 'Markdown links': 'link targets in cyan, underlined.', 'Markdown inline code': 'inline code in string green.',
    'Markdown list markers': 'bullets and numbers in the keyword purple.', 'Markdown quotes': 'quotes dimmed and italic.', 'Markdown code fence language': 'the language name after the fence: builtin yellow.',
    'Shell commands': 'command names and calls to your functions: near-white, like function calls.', 'Shell function names': 'function definitions: near-white bold.',
    'Shell options': '-f and --flag options: light cyan.', 'Shell variables': 'variables and $ in the parameter cyan.', 'Shell plain arguments': 'unquoted words are not strings, so they stay plain.',
    'Shell test operators': '-f, -gt inside [[ ]]: operator soft red.',
    'C++ types and classes': 'class, struct and template type names: class red.', 'C++ builtin types': 'int, double, bool: builtin type blue.',
    'C++ functions': 'calls: near-white.', 'C++ function definitions': 'definitions and constructors: near-white bold.', 'C++ preprocessor': '#include, #define and macro names: pink, like decorators.',
    'C++ pointers and references': '* and & in declarations: operator soft red.',
    'Rust keywords': 'use, fn, impl, mod: the grammar tags them keyword.other, which the parameter rule coloured cyan. This puts them back to keyword purple.',
    'Rust types': 'structs, enums and generics: class red.', 'Rust primitive types': 'i32, f64, bool: builtin type blue.', 'Rust lifetimes': "'a lifetimes: light cyan.",
    'Rust attributes': '#[derive(...)] is a decorator: pink.', 'Rust macros': 'println! and vec!: builtin yellow.', 'Rust functions': 'calls: near-white.', 'Rust function definitions': 'definitions: near-white bold.',
    'Rust self': 'self and Self recede, like Python self.', 'Rust constants': 'ALL_CAPS constants: literal orange.',
    'Builtin exception': 'ValueError and the other builtin exceptions use the same yellow as builtin functions (scope support.type.exception).',
    'Decorators': 'one colour for the whole decorator. The scope meta.function.decorator support.type is more specific than the builtin-type rule, so @property is not split in two colours.',
    'Builtin function': 'len, sum, print: builtin yellow.',
    'Type': 'builtin types (int, str, list).',
    'Variable Parameter': 'parameters (and unit keywords) in the parameter cyan.',
    'Escape Characters': 'string escapes like \\n in pink.',
    'LaTeX structure': 'commands that shape the document (\\begin, \\usepackage, \\item, \\newcommand) and any command the grammar does not know (\\gls): keyword purple.',
    'LaTeX names and environments': 'names inside braces after a command (figure, inputenc): builtin yellow.',
    'LaTeX section titles': 'section commands and their titles: class red, bold.',
    'LaTeX formatting commands': '\\textbf, \\emph, \\texttt, \\footnote: near-white bold, like function names.',
    'LaTeX refs, cites, labels, urls': 'anything that points elsewhere (\\ref, \\cite, \\label, \\url): parameter cyan.',
    'LaTeX optional arguments': 'the [..] arguments: light cyan.',
    'LaTeX math': 'math content and math commands: literal orange.',
    'LaTeX math operators and separators': '^, _, & and \\\\ : operator soft red.',
    'LaTeX math delimiters': '$ and \\( \\): dim grey so the math itself stands out.',
    'LaTeX verbatim': '\\verb, verbatim and \\texttt: string green.',
    'LaTeX bold text': 'the text inside \\textbf is plain text colour, bold. Without this rule the markdown bold-purple rule applies to it.',
    'LaTeX italic text': 'the text inside \\emph and \\textit is plain text colour, italic.',
}
SEM_WHY = {
    'class.definition': 'ty reports class names with the modifier "definition" (not "declaration"), so the rule must say definition.',
    'function.definition': 'same: definition, near-white bold.', 'method.definition': 'same: methods in near-white bold.',
    'magicFunction.definition': 'unused by ty today, kept for other servers.', 'decorator': 'ty reports decorators as token type "decorator", so a plain decorator rule is needed.',
    '*.decorator': 'decorator modifier (other servers).', 'class.decorator': 'decorator modifier on classes (other servers).',
    'function.builtin': 'builtin functions in builtin yellow.', 'builtinConstant': 'None, True, False in literal orange.', 'property': 'attributes in plain text colour.',
}
KEY_GROUPS = [
    ('Graph badge text: one shared key for every badge, so it is dark', ['scmGraph.historyItemHoverLabelForeground']),
    ('Source control graph: current branch Red2, lanes red, cyan, amber, soft red, light cyan', ['scmGraph.']),
    ('New tab style (VS Code 1.139): modernTab keys, plus selected-tab keys', ['modernTab.', 'modernEditorTab.', 'tab.selected']),
    ('Activity bar selected item: box Red3, dark icon', ['activityBar.activeBackground', 'modernActivityBarItem.']),
    ('Remote indicator (SSH): Red3, dark text, lighter on hover', ['statusBarItem.remote', 'extensionBadge.remote']),
    ('Selection is red, find match is amber so they differ', ['editor.selectionBackground', 'editor.inactiveSelectionBackground', 'editor.findMatch', 'editor.wordHighlightBackground']),
    ('Dark text on Red3 buttons (tools/contrast.py keeps these in step)', ['button.foreground', 'checkbox.foreground', 'statusBar.noFolderForeground']),
    ('Ghost text, placeholders, inlay hints: dimmed text colour, not purple', ['editorGhostText.', 'editorInlayHint.']),
    ('Activity bar badge: cyan, so it stands out on the red selected item', ['activityBarBadge.']),
    ('Terminal ANSI palette: 16 colours from the language (also in the Ghostty config)', ['terminal.ansi']),
    ('Matched letters in the command palette and lists: Red4 (5.3:1), not the default blue', ['list.highlightForeground', 'list.focusHighlightForeground']),
    ('Git file states: one hue each, staged brighter than unstaged', ['gitDecoration.']),
    ('Diff: added = git added mint, removed = git deleted soft red, at low alpha; gutter bars use the solid colour', ['diffEditor', 'editorGutter.', 'minimapGutter.']),
]
rows = ''
for r in theme['tokenColors']:
    nm = r.get('name', '')
    sc = r['scope'] if isinstance(r['scope'], list) else [x.strip() for x in str(r['scope']).split(',')]
    fg = r['settings'].get('foreground', '')
    why = RULE_WHY.get(nm) or ('<span class="why">from the original theme</span>' if nm not in RULE_WHY else '')
    rows += f'<tr><td><i style="display:inline-block;width:12px;height:12px;background:{fg};border-radius:2px"></i> {html.escape(nm)}</td><td><code>{html.escape(", ".join(sc[:4]) + (" +%d" % (len(sc) - 4) if len(sc) > 4 else ""))}</code></td><td>{why}</td></tr>'
srows = ''.join(f'<tr><td><i style="display:inline-block;width:12px;height:12px;background:{(v["foreground"] if isinstance(v, dict) else v)};border-radius:2px"></i> {html.escape(k)}</td><td></td><td>{SEM_WHY.get(k, "<span class=why>from the original theme</span>")}</td></tr>' for k, v in theme['semanticTokenColors'].items())
claimed, grows = set(), ''
for why, prefixes in KEY_GROUPS:
    ks = [k for k in C if k not in claimed and any(k == q or k.startswith(q) for q in prefixes)]
    claimed.update(ks)
    sw = ' '.join(f'<span style="white-space:nowrap"><i style="display:inline-block;width:10px;height:10px;background:{C[k]};border-radius:2px"></i> {html.escape(k)}</span>' for k in ks)
    grows += f'<tr><td>{why}</td><td colspan="2" class="why">{sw}</td></tr>'
rules = ('<p class="note">Every syntax rule and every colour key this project added or changed, with the reason. Rules marked "from the original theme" are older than this work.</p>'
         '<h3>Syntax rules (tokenColors)</h3><table class="rl">' + rows + '</table><h3>Semantic rules</h3><table class="rl">' + srows + '</table>'
         '<h3>Colour keys</h3><table class="rl">' + grows + '</table>')


ANSI_NAMES = ['black', 'red', 'green', 'yellow', 'blue', 'magenta', 'cyan', 'white']
ansi = [C[f'terminal.ansi{n.capitalize()}'] for n in ANSI_NAMES] + [C[f'terminal.ansiBright{n.capitalize()}'] for n in ANSI_NAMES]
ansi_sw = ''.join(f'<div class="asw"><i style="background:{c}"></i><b>{i}</b><span>{("bright " if i > 7 else "") + ANSI_NAMES[i % 8]}</span><small>{c}</small></div>' for i, c in enumerate(ansi))
a = lambda i, tx: f'<span style="color:{ansi[i]}">{tx}</span>'
ansi_demo = ('<div class="win"><pre style="padding:12px 16px;font-size:13px;line-height:1.6;background:none">'
             + a(10, 'fsx@server') + a(7, ':') + a(12, '~/repos/theme') + a(7, '$ ') + 'ls -la\n'
             + a(4, 'drwxr-xr-x') + '  ' + a(6, 'themes/') + '  ' + a(5, 'tools/') + '  ' + a(2, 'run.sh') + '  ' + a(1, 'broken.link') + '  ' + a(3, 'README.md') + '  ' + a(8, '.gitignore') + '\n'
             + a(2, 'ok') + ' build passed   ' + a(3, 'warn') + ' 2 deprecated   ' + a(1, 'error') + ' 1 failed   ' + a(6, 'info') + ' 14 files   ' + a(13, 'hint') + ' try --fix\n'
             + ' '.join(f'<span style="background:{c};color:#0c0f13"> {i:>2} </span>' for i, c in enumerate(ansi))
             + '</pre></div>')
ansi_html = '<p class="note">The same 16 colours are in the theme (terminal.ansi*) and in the Ghostty config (palette = 0..15). Normal colours use the language colours; bright ones are lighter or more vivid.</p><div class="asws">' + ansi_sw + '</div>' + ansi_demo

page = (root / 'tools/preview.tpl.html').read_text()
for k, v in dict(VARS=vars_css, SYN=syn_css + cmp_css, SYNCMP=syncmp, LANG=lang, TAKE2=take2, ANSI=ansi_html, RULES=rules, TEX2=tex2, TXCSS=tx_css, GRAPH2=graph2, BTVAR=BT, RAMP2=ramp2, RAMPVARS=ramp_vars, UISEC=uisec, PROPVARS=propvars, PROPVARSB=propvarsb, PROPCHANGESB=propchangesb, PROPCHANGES=propchanges, REDS2=reds2, ODDSEC=('<h2>Review: odd colours</h2>' + oddhtml) if 'warn' in oddhtml else '', NFAM=str(len({v for k, v in AFTER.items() if k != 'magic'})), PALETTE=palette, CODE=code, NUMS=nums, LEGEND=legend, ODD=oddhtml, GIT=gitcmp + diffcmp, STRUCT=struct,
                 NAME=theme['name']).items():
    page = page.replace('{{' + k + '}}', v)
import re as _re
CLOSED = ('Syntax: before', 'Picks', 'Proposed C', 'Palette', 'Review', 'UI red ramp')
def wrap(m):
    title = m.group(1); op = '' if title.startswith(CLOSED) else ' open'
    return f'<details class="sec"{op}><summary>{title}</summary>{m.group(2)}</details>'
head, _, rest = page.partition('<h2>')
rest = '<h2>' + rest
main_end = rest.index('</main>')
body, tail = rest[:main_end], rest[main_end:]
body = _re.sub(r'<h2>(.*?)</h2>(.*?)(?=<h2>|$)', wrap, body, flags=_re.S)
bar = '<p class="bar"><button class="btn2" onclick="document.querySelectorAll(\'details.sec\').forEach(d=>d.open=true)">Expand all</button><button class="btn2" onclick="document.querySelectorAll(\'details.sec\').forEach(d=>d.open=false)">Collapse all</button></p>'
page = head + bar + body + tail
(root / 'preview.html').write_text(page)
print('wrote', root / 'preview.html', len(use), 'colours')
