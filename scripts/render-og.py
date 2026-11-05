"""Render current, public Ciki share cards from built HTML, without a browser.
Install generator-only dependencies: python3 -m pip install -r scripts/requirements-og.txt
The site build itself still only needs its existing Node dependencies.
"""
from pathlib import Path
from html.parser import HTMLParser
from html import escape
import json,math,re,os
import resvg_py
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
ROOT=Path(__file__).resolve().parent.parent;DIST=ROOT/'dist';OUT=ROOT/'public/og';CACHE=ROOT/'scripts/.cache/og-v1';CACHE.mkdir(parents=True,exist_ok=True)
class Page(HTMLParser):
 def __init__(self,p):super().__init__();self.meta={};self.title='';self.h1='';self.in_title=False;self.in_h1=False;self.feed(p.read_text())
 def handle_starttag(self,t,attrs):
  d=dict(attrs)
  if t=='meta':self.meta[d.get('property') or d.get('name')]=d.get('content','')
  if t=='title':self.in_title=True
  if t=='h1':self.in_h1=True
 def handle_data(self,s):
  if self.in_title:self.title+=s
  if self.in_h1:self.h1+=s
 def handle_endtag(self,t):
  if t=='title':self.in_title=False
  if t=='h1':self.in_h1=False
# Copy/font-outline only glyphs used in public page metadata. No private data is loaded.
font_index={};fonts={};glyph_cache={}
for family,pattern in [('sans','noto-sans-sc.*.woff2'),('serif','noto-serif-sc.*.woff2')]:
 for path in sorted((ROOT/'public/fonts').glob(pattern)):
  font=TTFont(path);cmap=font.getBestCmap()
  for cp in cmap:font_index[(family,cp)]=(path,cmap[cp])
# Match the site's system-font fallback when a metadata-only character is absent from its web subset.
fallbacks=[os.environ.get('OG_FALLBACK_FONT'),'/System/Library/Fonts/STHeiti Medium.ttc','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc']
for candidate in fallbacks:
 if candidate and Path(candidate).is_file():
  fp=Path(candidate);fallback=TTFont(fp,fontNumber=0)
  for cp,name in fallback.getBestCmap().items():
   for family in ['sans','serif']:font_index.setdefault((family,cp),(fp,name))
  break
def glyph(ch,family,weight):
 key=(ch,family,weight)
 if key in glyph_cache:return glyph_cache[key]
 info=font_index.get((family,ord(ch))) or font_index.get(('sans',ord(ch)))
 if not info:raise ValueError(f'Local site fonts do not contain U+{ord(ch):04X} ({ch})')
 path,name=info;fk=(str(path),weight)
 if fk not in fonts:
  f=TTFont(path,fontNumber=0) if path.suffix.lower()==".ttc" else TTFont(path)
  if 'fvar' in f:f=instantiateVariableFont(f,{'wght':weight},inplace=True)
  fonts[fk]=f
 f=fonts[fk];gs=f.getGlyphSet();pen=SVGPathPen(gs);gs[name].draw(pen);upm=f['head'].unitsPerEm;advance=f['hmtx'][name][0]/upm
 glyph_cache[key]=(pen.getCommands(),advance,upm);return glyph_cache[key]
def width(text,size,family='sans',weight=400):return sum(glyph(ch,family,weight)[1]*size for ch in text)
def text_svg(text,x,y,size,color,family='sans',weight=400):
 parts=[]
 for ch in text:
  d,advance,upm=glyph(ch,family,weight)
  if d:parts.append(f'<path fill="{color}" d="{d}" transform="translate({x:.3f} {y:.3f}) scale({size/upm:.6f} {-size/upm:.6f})"/>')
  x+=advance*size
 return ''.join(parts)
def lines(text,size,max_width,family='sans',weight=400):
 tokens=re.findall(r'[A-Za-z0-9]+(?:[ .:/-][A-Za-z0-9]+)*|.',text);result=[];current=''
 for token in tokens:
  if current and width(current+token,size,family,weight)>max_width and token not in '，。！？：；、）】？”’':result.append(current.strip());current=token
  else:current+=token
 if current:result.append(current.strip())
 return result
routes=[('/', 'site','人才发展 · AI · 教练'),('/about/','about','关于我'),('/now/','now','近况'),('/resume/','resume','工作经历'),('/systems/','practices','实践'),('/writing/','thoughts','一些思考')]
for p in sorted((DIST/'systems').glob('*/index.html')):routes.append(('/systems/'+p.parent.name+'/','system-'+p.parent.name,'实践'))
selected=re.findall(r'id:\s*["\']([^"\']+)["\']', (ROOT/'src/data/selected-writings.mjs').read_text())
for slug in selected:routes.append(('/writing/'+slug+'/','writing-'+slug,'一些思考'))
manifest=[];written=[]
for route,name,category in routes:
 p=DIST/route.lstrip('/')/'index.html' if route!='/' else DIST/'index.html';page=Page(p)
 title=re.sub(r'\s*·\s*Ciki$','',page.title).strip();description=page.meta.get('description','').strip()
 if route=='/':title=re.sub(r'\s+','',page.h1).strip();description='Ciki · 从人的问题出发'
 assert not any(n in title+description for n in ['龚文熙','熙熙','文熙'])
 family='sans' if name=='site' or name.startswith('writing-') else 'serif';size=62
 title_lines=lines(title,size,960,family,700)
 if name=='site' and '，' in title:
  first,sep,rest=title.partition('，');title_lines=[first+sep,rest]
 while len(title_lines)>2 and size>42:size-=2;title_lines=lines(title,size,960,family,700)
 assert len(title_lines)<=2,(route,title_lines)
 sub_lines=lines(description,23,960)
 if len(sub_lines)>3:
  sub_lines=sub_lines[:3];last=sub_lines[-1]
  while width(last+'…',23)>960:last=last[:-1]
  sub_lines[-1]=last+'…'
 th=len(title_lines)*size*1.42;sh=len(sub_lines)*32;start=170+max(0,(310-th-sh-24)/2)
 svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630"><title>{escape(title)} · Ciki</title><desc>{escape(description)}</desc>', '<rect width="1200" height="630" fill="#faf8f4"/><rect width="1200" height="8" fill="#b8492a"/><circle cx="1120" cy="60" r="240" fill="#f3e9dc" opacity=".65"/>',text_svg(category,110,100,23,'#96341b')]
 y=start+size
 for line in title_lines:svg.append(text_svg(line,110,y,size,'#241b15',family,700));y+=size*1.42
 y=start+th+24+23
 for line in sub_lines:svg.append(text_svg(line,110,y,23,'#786f66'));y+=32
 svg.extend(['<path d="M110 510H1090" stroke="#eae4d9" stroke-width="2"/>',text_svg('Ciki',110,564,24,'#241b15'),text_svg('hiciki.me',944,564,20,'#786f66'),'</svg>'])
 raw=''.join(svg);out=OUT/(name+'-ciki-v1.png');out.write_bytes(resvg_py.svg_to_bytes(svg_string=raw, skip_system_fonts=True));(CACHE/(name+'.svg')).write_text(raw)
 manifest.append({'route':route,'output':'/og/'+out.name,'title':title,'description':description,'rendered_description_lines':sub_lines,'author':'Ciki','size':[1200,630],'template':'existing warm-paper/clay stripe and circle, no new imagery','text_source':'current built page title and description; home uses existing headline and short tagline','title_lines':title_lines,'title_size':size});written.append(out.name)
# Old named cards were backed up before this task. Do not leave obsolete name-bearing PNGs public.
for p in OUT.glob('*.png'):
 if p.name not in written:p.unlink()
(CACHE/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2));print(f'Rendered {len(manifest)} Ciki share cards, 1200x630, from current public pages.')
