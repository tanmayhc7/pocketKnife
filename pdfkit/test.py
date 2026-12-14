import pathlib, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'shared'))
from harness import App, Checks

check = Checks()
d = pathlib.Path(tempfile.mkdtemp())
def pdf(name, n):
    subprocess.run(['gs', '-q', '-sDEVICE=pdfwrite', '-o', str(d / name), '-c', 'showpage ' * n], check=True)
    return str(d / name)
count = lambda p: int(subprocess.run(['qpdf', '--show-npages', str(p)], capture_output=True, text=True).stdout or 0)
a, b = pdf('a.pdf', 2), pdf('b.pdf', 3)

with App('pdfkit') as app:
    app.picks = [[a, b]]
    app.page.click('#add'); app.pump(); app.page.click('#go'); app.pump(2500)
    check('merges', count(d / 'merged.pdf') == 5, app.page.inner_text('body'))
    app.page.select_option('#op', 'pick'); app.page.fill('#pages', '2,1'); app.page.click('#go'); app.pump(2500)
    check('reorders pages', count(d / 'a pages.pdf') == 2 and count(d / 'b pages.pdf') == 2)
    app.page.select_option('#op', 'split'); app.page.click('#go'); app.pump(3000)
    check('splits', len(list((d / 'b split').glob('*.pdf'))) == 3)
    app.page.select_option('#op', 'rotate'); app.page.click('#go'); app.pump(2500)
    check('rotates', count(d / 'a rotated.pdf') == 2)
    app.page.select_option('#op', 'compress'); app.page.click('#go'); app.pump(3000)
    text = app.page.inner_text('#results')
    check('compress reports a result', 'a.pdf' in text or 'compressed' in text, text)
    check('leaves originals', count(a) == 2 and count(b) == 3)
    check('no page errors', not app.errors, app.errors)
check.done()
