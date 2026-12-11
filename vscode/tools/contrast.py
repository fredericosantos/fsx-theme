"""Check text-on-red contrast in the theme. Rule: Red0-Red2 backgrounds take light text, Red3-Red5 take dark text, all >= 4.5:1,
except Red3 (the accent) which is deliberately dark text at >= 3.5:1.
Run: python3 tools/contrast.py          (exit 1 on a violation)
     python3 tools/contrast.py --fix    (rewrite every checked text colour to DARK or LIGHT)
DARK and LIGHT below are the single source for text-on-red colours; change them there."""
DARK, LIGHT = '#0c0f13', '#ffffff'
import json, pathlib, re, sys

root = pathlib.Path(__file__).resolve().parent.parent
text = (root / 'themes/color-theme.json').read_text()
raw = re.sub(r'^\s*//.*$', '', text, flags=re.M)
C = {k: v.lower() for k, v in json.loads(re.sub(r',(\s*[}\]])', r'\1', raw))['colors'].items()}
EXTRA = {'activityBar.activeBackground': 'modernActivityBarItem.activeForeground'}  # pairs whose names don't mirror
RAMP = {'#4a1c1c': 'Red0', '#6f2a2a': 'Red1', '#903b3b': 'Red2', '#bd4242': 'Red3', '#c76b6b': 'Red4', '#d59090': 'Red5'}
DARK_ON = {'Red3', 'Red4', 'Red5'}
FORCE_DARK = {}  # bg key -> min ratio, for dark text the rule would not choose
ALWAYS_DARK = ['scmGraph.historyItemHoverLabelForeground']  # one text colour shared by every graph badge, incl. main on Red2 (2.6:1, chosen)
MIN = {'Red3': 3.5}  # deliberate exception: dark text on the accent red is 3.7:1


def lum(h):
    ch = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    ch = [c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4 for c in ch]
    return .2126 * ch[0] + .7152 * ch[1] + .0722 * ch[2]


def contrast(a, b):
    la, lb = sorted((lum(a[:7]), lum(b[:7])), reverse=True)
    return (la + .05) / (lb + .05)


bad = 0
for bgk, bg in C.items():
    if bg[:7] not in RAMP or len(bg) != 7 or not re.search(r'[Bb]ackground$', bgk):
        continue
    step = RAMP[bg]
    fgk = EXTRA.get(bgk) or re.sub(r'([Bb])ackground$', lambda m: ('F' if m.group(1) == 'B' else 'f') + 'oreground', bgk)
    fg = C.get(fgk)
    if fg is None:
        print(f'?    {bgk} = {step}: no {fgk} set (default text colour is unchecked)'); continue
    want_dark = step in DARK_ON or bgk in FORCE_DARK
    if '--fix' in sys.argv and fg != (DARK if want_dark else LIGHT):
        text = text.replace(f'"{fgk}": "{fg}"', f'"{fgk}": "{DARK if want_dark else LIGHT}"'); fg = DARK if want_dark else LIGHT
    ratio, is_dark = contrast(fg, bg), lum(fg) < lum(bg)
    ok = ratio >= FORCE_DARK.get(bgk, MIN.get(step, 4.5)) and is_dark == want_dark
    bad += not ok
    print(f'{"ok  " if ok else "FAIL"} {bgk} = {step} with {fgk} {fg}: {ratio:.1f}:1, {"dark" if is_dark else "light"} text (want {"dark" if want_dark else "light"})')
if '--fix' in sys.argv:
    for k in ALWAYS_DARK: text = re.sub(r'("%s": )"#\w+"' % re.escape(k), r'\1"%s"' % DARK, text)
    (root / 'themes/color-theme.json').write_text(text)
sys.exit(1 if bad else 0)
