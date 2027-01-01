import requests, re, json, pathlib, concurrent.futures
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from PIL import Image
from io import BytesIO
base='https://dearstage.co.jp/artistall/'
root=pathlib.Path('photos'); root.mkdir(exist_ok=True)
html=pathlib.Path('index.html').read_text(); seed=json.loads(re.search(r'const seed=(\{.*?\});',html).group(1)); names=[n for ns in seed.values() for n in ns]
def get(url):
 r=requests.get(url,timeout=30,headers={'User-Agent':'DEARSTAGE ELEVEN profile photo sync'});r.raise_for_status();return r
soup=BeautifulSoup(get(base).content,'html.parser')
def norm(s):return re.sub(r'\s+','',s).casefold()
profiles={}
for a in soup.select('a[href]'):
 u=urljoin(base,a['href']); p=urlparse(u)
 if p.netloc!='dearstage.co.jp' or not p.path.startswith('/artistall/') or p.path.rstrip('/')=='/artistall':continue
 t=norm(a.get_text(' ',strip=True))
 for n in names:
  if t==norm(n) or ('dearstage' in t and norm(n) in t):profiles.setdefault(n,u)
def work(item):
 n,u=item
 try:
  s=BeautifulSoup(get(u).content,'html.parser'); candidates=[]
  for im in s.select('img'):
   if norm(im.get('alt',''))!=norm(n):continue
   for key in ('data-src','data-lazy-src','src'):
    if im.get(key):candidates.append(im[key])
   for a in [im.find_parent('a')]:
    if a and re.search(r'\.(jpg|jpeg|png|webp)(\?|$)',a.get('href',''),re.I):candidates.insert(0,a['href'])
  for src in candidates:
   try:
    url=urljoin(u,src)
    if not url.startswith('https://'):continue
    im=Image.open(BytesIO(get(url).content)).convert('RGB')
    if min(im.size)<100:continue
    im.thumbnail((640,800)); dest=root/(str(names.index(n)+1)+'.jpg');im.save(dest,quality=90);return n,str(dest)
   except Exception:continue
 except Exception as e:print(n,e)
 return n,None
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool: data={n:p for n,p in pool.map(work,profiles.items()) if p}
pathlib.Path('photos.json').write_text(json.dumps(data,ensure_ascii=False));print('取得:',len(data),'/',len(names),'未取得:',[n for n in names if n not in data]);
if not data:raise SystemExit('No verified profile images found')
