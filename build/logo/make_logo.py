"""Логотип «Кулевский» (вариант H — росчерк): контуры шрифта Forum + красный росчерк.
Генерирует SVG знака и значков; PNG/ICO — через playwright (build/logo/render.py)."""
import os
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
HERE=os.path.dirname(__file__); OUT=os.path.join(HERE,'out'); os.makedirs(OUT,exist_ok=True)
FONT=TTFont(os.environ.get('FORUM_TTF','/tmp/forum/Forum-Regular.ttf'))
GS=FONT.getGlyphSet(); CMAP=FONT.getBestCmap(); UPM=FONT['head'].unitsPerEm
RED='#c01a25'; RED_L='#a3141d'; INK='#0f0f11'; PAPER='#f5f2ec'
def text_path(txt,size,x0,y0,ls=0.2):
    s=size/UPM; pen=SVGPathPen(GS); x=x0
    for ch in txt:
        g=CMAP[ord(ch)]; tp=TransformPen(pen,(s,0,0,-s,x,y0)); GS[g].draw(tp)
        x+=GS[g].width*s+ls*size
    return pen.getCommands(), x-ls*size-x0
CAP=None
def cap_h(): return FONT['OS/2'].sCapHeight/UPM
def swoosh(x,y,w,h,sw,col):
    # росчерк: C40 3 70 15 110 9 S170 4 196 6 в коробке 200x16
    sx=w/200; sy=h/16; P=lambda a,b:f'{x+a*sx:.2f} {y+b*sy:.2f}'
    return f'<path d="M{P(4,12)} C{P(40,3)} {P(70,15)} {P(110,9)} S{P(170,4)} {P(196,6)}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linecap="round"/>'
def wordmark(fg,red,sub=True):
    size=100; pad=10; top=pad+26; ch=cap_h()*size
    d,w=text_path('КУЛЕВСКИЙ',size,pad,top+ch)
    sy=top+ch+14; sh=26
    H=sy+sh+pad
    parts=[f'<path d="{d}" fill="{fg}"/>',swoosh(pad,sy,w,sh,5.5,red)]
    if sub:
        ss=30; d2,w2=text_path('АДВОКАТ',ss,0,0,ls=0.5)
        sx=pad+(w-w2)/2; sy2=H+18+cap_h()*ss
        d2,_=text_path('АДВОКАТ',ss,sx,sy2,ls=0.5)
        parts.append(f'<path d="{d2}" fill="{fg}" fill-opacity=".62"/>'); H=sy2+pad
    W=w+2*pad
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" width="{W:.0f}" height="{H:.0f}">'+''.join(parts)+'</svg>'
def icon(bg=INK,fg=PAPER,red=RED,radius=0.18,bold=0):
    S=512; size=360; ch=cap_h()*size
    d,w=text_path('К',size,0,0,0)
    x=(S-w)/2; y=S*0.5+ch*0.36
    d,_=text_path('К',size,x,y,0)
    rx=f' rx="{S*radius:.0f}"' if radius else ''
    bgr=f'<rect width="{S}" height="{S}" fill="{bg}"{rx}/>' if bg else ''
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {S} {S}" width="{S}" height="{S}">{bgr}<path d="{d}" fill="{fg}"'+(f' stroke="{fg}" stroke-width="{bold}" stroke-linejoin="round"' if bold else '')+'/>'+swoosh(S*0.18,y+30,S*0.64,60,24+bold*0.6,red)+'</svg>'
files={
 'logo-dark.svg':wordmark(PAPER,RED),          # на тёмном фоне
 'logo-light.svg':wordmark('#1c1c1f',RED_L),   # на светлом фоне
 'logo-dark-nosub.svg':wordmark(PAPER,RED,False),
 'logo-light-nosub.svg':wordmark('#1c1c1f',RED_L,False),
 'logo-mono-black.svg':wordmark('#000','#000'),
 'icon.svg':icon(),
 'icon-square.svg':icon(radius=0),
 'icon-small.svg':icon(bold=22),
 'icon-transparent.svg':icon(bg=None,fg='#1c1c1f',red=RED_L),
}
for n,s in files.items(): open(os.path.join(OUT,n),'w').write(s)
print('ok',list(files))
