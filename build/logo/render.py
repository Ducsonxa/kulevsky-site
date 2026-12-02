"""PNG и ICO из SVG логотипа (playwright + Chrome). Запуск: python3 build/logo/render.py"""
import os, io
from playwright.sync_api import sync_playwright
from PIL import Image
HERE=os.path.abspath(os.path.dirname(__file__)); OUT=os.path.join(HERE,'out'); SITE=os.path.join(HERE,'..','..','site')
def shot(pg,svg,w,h,path,bg='transparent'):
    pg.set_viewport_size({'width':w,'height':h})
    open(f'{OUT}/_t.html','w').write(f'<html><body style="margin:0;background:{bg}"><img src="{svg}" style="width:{w}px;height:{h}px;display:block"></body></html>')
    pg.goto(f'file://{OUT}/_t.html')
    pg.wait_for_timeout(150); pg.screenshot(path=path,omit_background=(bg=='transparent'))
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--allow-file-access-from-files'])
    pg=b.new_page()
    for s in (16,32,48): shot(pg,'icon-small.svg',s,s,f'{OUT}/icon-{s}.png')
    for s in (180,512): shot(pg,'icon.svg',s,s,f'{OUT}/icon-{s}.png')
    shot(pg,'icon-square.svg',180,180,f'{OUT}/apple-180.png')
    for n in ('logo-dark','logo-light','logo-mono-black'):
        import re; svg=open(f'{OUT}/{n}.svg').read(); W,H=map(float,re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"',svg).groups())
        w=1600; h=round(w*H/W); shot(pg,f'{n}.svg',w,h,f'{OUT}/{n}.png')
    b.close()
img=Image.open(f'{OUT}/icon-48.png')
img.save(f'{SITE}/favicon.ico',sizes=[(16,16),(32,32),(48,48)],append_images=[Image.open(f'{OUT}/icon-{s}.png') for s in (16,32)])
Image.open(f'{OUT}/icon-32.png').save(f'{SITE}/assets/img/favicon-32x32.png')
Image.open(f'{OUT}/apple-180.png').convert('RGB').save(f'{SITE}/assets/img/apple-touch-icon.png')
Image.open(f'{OUT}/icon-512.png').save(f'{SITE}/assets/img/icon-512.png')
import shutil; shutil.copy(f'{OUT}/icon.svg',f'{SITE}/assets/img/favicon.svg')
print('ok')
