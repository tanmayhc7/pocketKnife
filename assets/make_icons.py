"""Draws each tool's app icon (128x128 SVG) in the style of MediaFetch's: a gradient square with a white line symbol.
Writes <tool>/icon.svg and assets/icons/<tool>.svg. Run from the repo root."""
import pathlib
root = pathlib.Path(__file__).resolve().parent.parent
S = 'fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"'
ICONS = {
 'shrink': ('#0f766e', '#2dd4bf', f'<path d="M64 20V50M48 36L64 52L80 36M64 108V78M48 92L64 76L80 92M34 64H94" {S}/>'),
 'scribe': ('#1d4ed8', '#60a5fa', f'<path d="M30 58V70M47 44V84M64 30V98M81 46V82M98 58V70" {S}/>'),
 'sweep': ('#b45309', '#fbbf24', f'<path d="M34 44H94M54 44V32H74V44M42 44L47 98H81L86 44M58 60V82M70 60V82" {S}/>'),
 'ports': ('#9a3412', '#fb923c', f'<path d="M50 22V44M78 22V44M36 44H92V66A28 24 0 0 1 36 66ZM64 90V108" {S}/>'),
 'reporadar': ('#6d28d9', '#c084fc', f'<circle cx="64" cy="64" r="38" {S}/><circle cx="64" cy="64" r="16" {S}/><path d="M64 64L92 36" {S}/><circle cx="90" cy="82" r="4" fill="#fff"/>'),
 'photoprep': ('#be185d', '#fb7185', f'<rect x="26" y="30" width="76" height="68" rx="10" {S}/><circle cx="50" cy="55" r="7" {S}/><path d="M28 90L52 70L68 84L80 72L100 90" {S}/>'),
 'pdfkit': ('#b91c1c', '#f87171', f'<path d="M42 22H70L88 40V106H42ZM70 22V40H88M54 62H76M54 76H76M54 90H68" {S}/>'),
 'stems': ('#4338ca', '#818cf8', f'<path d="M24 64H50M50 64C68 64 68 34 96 34M50 64H96M50 64C68 64 68 94 96 94" {S}/><circle cx="104" cy="34" r="3" fill="#fff"/><circle cx="104" cy="64" r="3" fill="#fff"/><circle cx="104" cy="94" r="3" fill="#fff"/>'),
}
def svg(name, a, b, art):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">'
            f'<defs><linearGradient id="g-{name}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient></defs>'
            f'<rect width="128" height="128" rx="29" fill="url(#g-{name})"/>{art}</svg>\n')
for name, (a, b, art) in ICONS.items():
    text = svg(name, a, b, art)
    (root / name / 'icon.svg').write_text(text)
    (root / 'assets/icons' / (name + '.svg')).write_text(text)
# the banner row: the nine icons side by side
order = ['mediafetch'] + list(ICONS)
tiles = ''
for i, name in enumerate(order):
    inner = (root / 'assets/icons' / (name + '.svg')).read_text().split('viewBox="0 0 128 128">', 1)[1].rsplit('</svg>', 1)[0]
    tiles += f'<g transform="translate({168 + i * 100},214) scale(.625)">{inner}</g>\n'
b = (root / 'assets/banner.svg').read_text()
start = b.index('<g transform="translate(168,214)')
(root / 'assets/banner.svg').write_text(b[:start] + tiles + '</svg>\n')
