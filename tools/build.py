# Inline the processed sprite atlases and sprite table into one self-contained index.html
import base64, json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, 'src', 'atlas')
atl = {f[:-4]: 'data:image/png;base64,' + base64.b64encode(open(os.path.join(A, f), 'rb').read()).decode()
       for f in sorted(os.listdir(A)) if f.endswith('.png')}
sp = json.load(open(os.path.join(A, 'sprites.json')))
html = open(os.path.join(ROOT, 'src', 'game.html')).read()
html = html.replace('__ATLAS__', json.dumps(atl)).replace('__SPRITES__', json.dumps(sp, separators=(',', ':')))
open(os.path.join(ROOT, 'index.html'), 'w').write(html)
print('index.html', len(html) // 1024, 'KB', 'https://' in html)
