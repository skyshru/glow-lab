"""WCAG contrast checker for Glow Lab design tokens.  Usage: python scripts/contrast.py
Reads the --tokens from frontend/src/styles/tokens.css, checks the pairs in PAIRS, exits 1 on any failure."""
import re, sys, pathlib

css = (pathlib.Path(__file__).resolve().parent.parent / "frontend/src/styles/tokens.css").read_text()
T = {k: v for k, v in re.findall(r"--([a-z0-9-]+):\s*(#[0-9a-fA-F]{6})", css)}

def lum(h):
    r, g, b = (int(h[i:i+2], 16) / 255 for i in (1, 3, 5))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)

def ratio(a, b):
    la, lb = sorted((lum(T[a]), lum(T[b])), reverse=True)
    return (la + 0.05) / (lb + 0.05)

# (foreground, background, minimum ratio, what it is)   4.5 = normal text, 3 = large text / UI parts
PAIRS = [
    ("ink", "peach-500", 4.5, "body text on page peach"),
    ("ink", "peach-200", 4.5, "body text on light peach"),
    ("ink", "cream-50", 4.5, "body text on cards"),
    ("ink-soft", "cream-50", 4.5, "secondary text on cards"),
    ("ink-soft", "peach-200", 4.5, "secondary text on light peach"),
    ("ink-soft", "peach-500", 4.5, "secondary text on page peach"),
    ("gold-text", "cream-50", 4.5, "gold label on cards"),
    ("gold-text", "peach-200", 4.5, "gold label on light peach"),
    ("cream-50", "ink", 4.5, "primary button text"),
    ("ink", "gold-400", 4.5, "gold button text"),
    ("ink", "cream-100", 4.5, "secondary button text"),
    ("danger", "cream-50", 4.5, "error text on cards"),
    ("success", "cream-50", 4.5, "success text on cards"),
    ("focus", "cream-50", 3, "focus ring on cards"),
    ("focus", "peach-500", 3, "focus ring on page peach"),
    ("control", "cream-50", 3, "slider track / control outline on cards"),
    ("control", "peach-200", 3, "control outline on light peach"),
    # charts: marks need 3:1, the lightest ordinal step 2:1 (every chart value is also labelled or in a table view)
    ("chart-1", "cream-50", 3, "chart series mark on cards"),
    ("chart-emphasis", "cream-50", 3, "chart emphasis mark on cards"),
    ("chart-muted", "cream-50", 3, "chart context mark on cards"),
    ("chart-ord-1", "cream-50", 2, "lightest ordinal/sequential step on cards"),
    ("chart-ord-2", "chart-label-dark", 4.5, "dark label on ramp step 2"),
    ("chart-label-dark", "chart-ord-1", 4.5, "dark label on ramp step 1"),
    ("cream-50", "chart-ord-3", 4.5, "light label on ramp step 3"),
    ("cream-50", "chart-ord-4", 4.5, "light label on ramp step 4"),
    ("cream-50", "chart-ord-5", 4.5, "light label on ramp step 5"),
]
bad = 0
for fg, bg, need, what in PAIRS:
    r = ratio(fg, bg); ok = r >= need; bad += not ok
    print(f"{'PASS' if ok else 'FAIL'}  {r:5.2f}  (need {need})  {fg} on {bg}  - {what}")
print(f"\n{len(PAIRS)-bad}/{len(PAIRS)} pairs pass WCAG AA")
sys.exit(1 if bad else 0)
