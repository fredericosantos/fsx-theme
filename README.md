# fsx theme

One colour system for every fsx surface: the VS Code theme, the terminal (Ghostty / Rex),
web pages, plots and reports.

```
tokens/                     design tokens, W3C DTCG format 2025.10
  fsx.resolver.json         how the files combine: base set + "mode" modifier
  primitives.tokens.json    raw colours: color.red.600, color.gray.300, ...
  semantic.tokens.json      what a colour is for: background, foreground, primary, chart.*, terminal.*
  modes/<mode>.tokens.json  variants that replace semantic tokens in place
build.py                    writes dist/ from tokens/ (stdlib Python)
dist/                       generated: terminal/, claude-code/, css/, json/, matplotlib/, plotly/, preview/
vscode/                     the VS Code extension (published as fsx.fsx-theme), hand-tuned
```

## Tokens

- **Primitives** are raw colours on numbered scales: a higher step is darker (`color.red.900` → `color.red.400`).
- **Semantic tokens** alias primitives (`"$value": "{color.red.600}"`) and use shadcn/ui-style names:
  `background`, `surface`, `foreground`, `foreground-muted`, `primary`, `secondary`, `border`, `chart.1`…
- **Modes** are the contexts of the resolver's `mode` modifier. `default` has no overrides;
  `sith` (fsgp reports), `site` (personal site) and `print` (paper figures, light) replace some
  semantic tokens and inherit the rest. A mode cannot add a token the base does not have.

Colours use the DTCG object form: `{"colorSpace": "srgb", "components": [r, g, b], "alpha": a, "hex": "#rrggbb"}`.
`build.py` fails if `hex` and `components` disagree, and prints the components for the hex.

## Build

```sh
uv run build.py          # write dist/
uv run build.py --check  # fail on bad tokens, stale dist/, or VS Code anchor drift
```

## Publish the VS Code extension

```sh
cd vscode
npx @vscode/vsce package   # local .vsix
npx @vscode/vsce publish   # Marketplace, publisher "fsx"
```

## Claude Code

Copy `dist/claude-code/fsx.json` to `~/.claude/themes/fsx.json`, then pick **fsx** in `/theme`
(restart once if `~/.claude/themes/` is new).

## Rex

Rex stores imported themes in its preferences, not in a file. After a change to the terminal
tokens, re-import `dist/terminal/fsx` (Settings > Themes > Import Theme).
