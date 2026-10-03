"""Probe theme: gives EVERY colour key VS Code registers a unique colour, plus probe.html to look a colour up.
Run: python3 tools/probe.py   then pick 'fsx probe' (Preferences: Color Theme) and reload the window."""
import colorsys, json, pathlib, re

root = pathlib.Path(__file__).resolve().parent.parent
bundle = pathlib.Path('/Applications/Visual Studio Code.app/Contents/Resources/app/out/vs/workbench/workbench.desktop.main.js').read_text()
keys = sorted(set(re.findall(r'\bse\("([A-Za-z][A-Za-z0-9]*(?:\.[A-Za-z0-9]+)*)",(?=[^;]{0,400}?\bd\(\d+,null\))', bundle)))
raw = re.sub(r'^\s*//.*$', '', (root / 'themes/color-theme.json').read_text(), flags=re.M)
mine = json.loads(re.sub(r',(\s*[}\]])', r'\1', raw))['colors']
missing = sorted(set(mine) - set(keys))
print(len(keys), 'registered keys; theme keys not found in bundle:', missing)
keys = sorted(set(keys) | set(mine))  # ponytail: also probe any key of the real theme the regex missed

seen, colors = set(), {}
for i, k in enumerate(keys):
    h, l, s = (i * 0.61803398875) % 1, (.42, .55, .68)[i % 3], (.95, .75)[(i // 3) % 2]
    while True:
        hx = '#%02x%02x%02x' % tuple(round(c * 255) for c in colorsys.hls_to_rgb(h, l, s))
        if hx not in seen: break
        h = (h + .0007) % 1
    seen.add(hx); colors[k] = hx
(root / 'themes/probe-theme.json').write_text(json.dumps({'name': 'fsx probe', 'type': 'dark', 'colors': colors}, indent=1))

rows = ''.join(f'<tr data-k="{k.lower()}" data-h="{h}"><td><i style="background:{h}"></i></td><td>{h}</td><td>{k}</td></tr>' for k, h in colors.items())
(root / 'probe.html').write_text(f'''<!doctype html><meta charset=utf-8><title>fsx probe lookup</title>
<style>body{{background:#0c0f13;color:#abb3b9;font:14px/1.5 "Ioskeley Mono",monospace;margin:0;padding:24px}}input{{width:100%;max-width:640px;padding:8px;background:#1a1d25;color:#d4dce4;border:1px solid #707a84;font:inherit}}
table{{border-collapse:collapse;margin-top:16px}}td{{padding:2px 12px 2px 0}}i{{display:block;width:40px;height:16px;border-radius:3px}}</style>
<h1>fsx probe: {len(colors)} keys</h1>
<p>Type a hex (#ff00aa), an rgb(...) from DevTools, or part of a key name.</p><input id=q autofocus placeholder="#7a3fe0  |  rgb(189, 66, 66)  |  tab.active">
<table>{rows}</table>
<script>
const rows=[...document.querySelectorAll('tr')];
q.oninput=()=>{{let v=q.value.trim().toLowerCase();const m=v.match(/rgba?\\((\\d+)[ ,]+(\\d+)[ ,]+(\\d+)/);if(m)v='#'+[1,2,3].map(i=>(+m[i]).toString(16).padStart(2,'0')).join('');
rows.forEach(r=>r.style.display=!v||r.dataset.k.includes(v)||r.dataset.h.includes(v)?'':'none')}}
</script>''')
print('wrote themes/probe-theme.json, probe.html. To use it, register it in your INSTALLED extension (not package.json, so it is not published).')
