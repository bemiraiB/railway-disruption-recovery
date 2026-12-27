"""Packs page/ into one HTML file that opens by double click (no server, no internet). Usage: pack.py PAGE_DIR OUT.html"""
import base64, json, pathlib, re, sys, urllib.request
P = pathlib.Path(sys.argv[1]); read = lambda n: (P / n).read_text()
html = read('index.html')
def one(old, new):
    global html
    assert html.count(old) == 1, old
    html = html.replace(old, new)
safe = lambda js: js.replace('</script', '<\\/script').replace('<!--', '<\\!--')
# fonts: only the Latin files
link = re.search(r'<link rel="stylesheet" href="(https://fonts[^"]+)">', html)
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36'})).read()
css = get(link[1].replace('&amp;', '&')).decode()
faces = [f for name, f in re.findall(r'/\* ([\w-]+) \*/\s*(@font-face \{.*?\})', css, re.S) if name == 'latin']
faces = [re.sub(r'url\((https[^)]+)\)', lambda m: 'url(data:font/woff2;base64,' + base64.b64encode(get(m[1])).decode() + ')', f) for f in faces]
assert faces
one(link[0], '<style>' + '\n'.join(faces) + '</style>')
one('<link rel="stylesheet" href="style.css">', '<style>' + read('style.css') + '</style>')
# the solvers run in workers made from text inside the page
worker = read('worker.js'); a = "importScripts(data.program === 'solve' ? 'solve.js' : 'controller.js');"
assert a in worker
worker = worker.replace(a, '')
app = read('app.js')
for old, new in (("new Worker('worker.js')", "new Worker(URL.createObjectURL(new Blob([$('code-' + m.program).textContent, $('code-worker').textContent], { type: 'text/javascript' })))"),
                 ("const answer = await fetch('line.json');\n    if (!answer.ok) throw new Error(`line.json: ${answer.status}`);\n    Line.load(await answer.json());", "Line.load(JSON.parse($('line').textContent));")):
    assert app.count(old) == 1, old
    app = app.replace(old, new)
for n in ('engine.js', 'line.js', 'draw.js'): one(f'<script src="{n}"></script>', '<script>' + safe(read(n)) + '</script>')
hold = lambda i, t: f'<script type="text/plain" id="{i}">' + t + '</script>\n'
for n in ('solve.js', 'controller.js'): assert '</script' not in read(n) and '<!--' not in read(n), n
one('<script src="app.js"></script>', hold('code-solve', read('solve.js')) + hold('code-controller', read('controller.js')) + hold('code-worker', worker) + hold('line', read('line.json').replace('<', '\\u003c')) + '<script>' + safe(app) + '</script>')
icon = "data:image/svg+xml," + urllib.parse.quote('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" fill="#131415"/><path d="M4 11h24M4 21h24" stroke="#9a9ea1" stroke-width="2"/><path d="M8 7h12l5 4-5 4H8z" fill="#fff"/></svg>')
one('<title>', f'<link rel="icon" href="{icon}">\n<title>')
html = html.replace('<title>SPRINT-Rail live demo</title>', '<title>SPRINT-Rail</title>')
pathlib.Path(sys.argv[2]).write_text(html); print(len(html), len(faces), 'fonts')
