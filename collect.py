#!/usr/bin/env python3
"""Collect CrossPoint plugin info and screenshots into site/plugins.json + site/shots/.
Needs: gh (signed in, or GH_TOKEN set), Pillow. Run:  python3 collect.py
notes.tsv holds the hand-written summaries; readers.json holds the reader specs. Everything else is fetched."""
import glob, shutil
import json, re, subprocess, io, os, sys, hashlib, urllib.request, urllib.parse, html, posixpath
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageOps
HERE=os.path.dirname(os.path.abspath(__file__)); SITE=HERE+'/site'; CACHE=HERE+'/cache'
CATALOG='https://raw.githubusercontent.com/crosspoint-reader/crosspoint-plugin-hub/main/community-catalog.json'
FW='crosspoint-reader/crosspoint-reader'; CHECKED_AGAINST=(2,1,0)   # firmware the 'newer' notes were written for
MAX_SHOTS=4; MAX_BYTES=15_000_000
Image.MAX_IMAGE_PIXELS=60_000_000
BADGE=re.compile(r'shields\.io|badge|buymeacoffee|ko-?fi|star-history|contrib\.rocks|paypal|visitor|sponsor|/actions/workflows/|discord|liberapay|repobeats|qr[-_]?code',re.I)
IMG=re.compile(r'\.(png|jpe?g|webp|gif|bmp)$',re.I)

def get(url):
    u=urllib.parse.urlsplit(url)
    if u.scheme!='https': raise ValueError('not https')
    url=urllib.parse.urlunsplit(u._replace(path=urllib.parse.quote(u.path,safe="/%:@+,~!$&'()*;=")))
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'plugin-gallery'}),timeout=40) as r:
        b=r.read(MAX_BYTES+1)
    if len(b)>MAX_BYTES: raise ValueError('too big')
    return b
def api(path):
    r=subprocess.run(['gh','api',path],capture_output=True,text=True,timeout=60)
    return json.loads(r.stdout) if r.returncode==0 else None
def text(url):
    try: return get(url).decode('utf-8','replace')
    except Exception: return ''

def image_urls(md, raw, folder):
    out=[]
    for m in re.finditer(r'!\[[^\]]*\]\(\s*<?([^)\s>]+)|<img[^>]+src=["\']([^"\']+)|<source[^>]+srcset=["\']([^"\'\s]+)|^\s*\[[^\]]+\]:\s*(\S+\.(?:png|jpe?g|webp|gif))',md,re.I|re.M):
        s=html.unescape(next(g for g in m.groups() if g))
        if BADGE.search(s) or s.lower().split('?')[0].endswith('.svg'): continue
        if s.startswith('http'):
            s=re.sub(r'^https://github\.com/([^/]+/[^/]+)/(?:blob|raw)/',r'https://raw.githubusercontent.com/\1/',s).replace('http://','https://')
        elif s.startswith('data:'): continue
        else: s=raw+(s.lstrip('/') if s.startswith('/') else posixpath.normpath(posixpath.join(folder,s)))
        s=s.split('?raw=')[0]
        if s not in out: out.append(s)
    return out

def shot(name,url):
    key=hashlib.sha1(url.encode()).hexdigest()[:10]; f=f'{name}-{key}-l.webp'; p=f'{SITE}/shots/{f}'
    if not os.path.exists(p):
        im=Image.open(io.BytesIO(get(url))); im.seek(0); im=ImageOps.exif_transpose(im)
        w,h=im.size
        if min(w,h)<150 or max(w,h)/min(w,h)>5: return None
        if im.mode in('RGBA','LA','P'):
            im=im.convert('RGBA'); bg=Image.new('RGBA',im.size,'white'); bg.alpha_composite(im); im=bg
        im=im.convert('RGB'); im.thumbnail((1800,1800)); im.save(p,'WEBP',quality=80)
    w,h=Image.open(p).size
    return {'src':'shots/'+f,'w':w,'h':h}

def one(p):
    n=re.sub(r'[^a-z0-9-]','-',p['name'].lower()); repo=p.get('repository')
    o={k:p.get(k) for k in('title','description','author','version','repository','release_url','published_at')}
    o['id']=n; o['compat']=p.get('compatibility') or {}; o['variants']=p.get('variants'); notes=''; urls=[]
    if repo:
        r=api('repos/'+repo) or {}
        o.update(stars=r.get('stargazers_count'),pushed=r.get('pushed_at'),created=r.get('created_at'),homepage=r.get('homepage'),
                 archived=r.get('archived'),issues=r.get('open_issues_count'),license=(r.get('license') or {}).get('spdx_id'),language=r.get('language'))
        br=r.get('default_branch','main'); raw=f'https://raw.githubusercontent.com/{repo}/{br}/'
        rd=api(f'repos/{repo}/readme')
        big=repo in('readest/readest','crosspoint-reader/crosspoint-plugin-hub')
        if rd and not big:
            md=text(rd['download_url']); notes=md; urls+=image_urls(md,raw,posixpath.dirname(rd['path']))
        if not big and len(urls)<2:
            t=api(f'repos/{repo}/git/trees/{br}?recursive=1') or {}
            c=[x['path'] for x in t.get('tree',[]) if IMG.search(x['path']) and x.get('size',0)>1000 and not re.search(r'icon|logo|test|fixture|badge|favicon',x['path'],re.I)]
            c.sort(key=lambda s:(not re.search(r'screen|shot|preview|docs|demo|photo',s,re.I),s))
            urls+=[raw+x for x in c if raw+x not in urls]
    for f in('README.md','DETAILS.md'):
        if f in p['files']:
            md=text(p['base']+f)
            if md and md not in notes:
                notes+='\n\n=== '+f+'\n'+md
                urls+=[u for u in image_urls(md,p['base'],'') if u not in urls]
    o['shots']=[]; o['_fail']=[]; seen=set()
    for u in urls[:14]:
        if len(o['shots'])>=MAX_SHOTS: break
        try:
            s=shot(n,u)
            if s:
                h=hashlib.sha1(open(SITE+'/'+s['src'],'rb').read()).digest()
                if h not in seen: seen.add(h); o['shots'].append(s)
        except Exception as e: o['_fail'].append(f'{u}: {e}'[:200])
    open(f'{CACHE}/{n}.md','w').write(notes)
    dev={}
    if 'device.json' in p['files']:
        try: dev=json.loads(get(p['base']+'device.json'))
        except Exception as e: o['_fail'].append(f'{n} device.json: {e}'[:200])
    o['notes_text']=notes; o['run'],o['ui']=screen(p,dev if isinstance(dev,dict) else {})
    return o

def screen(p,dev):
    """How the plugin runs, and what its first on-reader screen lists, from its own device.json."""
    b=dev.get('browse') if isinstance(dev.get('browse'),dict) else None
    ev=dev.get('events') if isinstance(dev.get('events'),dict) else {}
    run=[k for k,v in (('reader',b or any(f.endswith('app.bin') for f in p['files'])),('web','plugin.js' in p['files']),('auto',ev)) if v]
    if not b: return run,None
    L=b.get('lists') if isinstance(b.get('lists'),list) else []
    rows=[str(x['title'])[:60] for x in L if isinstance(x,dict) and x.get('title')][:9]
    return run,{'title':str(dev.get('title') or p['title'])[:60],'rows':rows,'more':max(0,len(L)-9),'signin':bool(dev.get('auth'))}

def firmware():
    rel=api(f'repos/{FW}/releases/latest')
    if not rel: sys.exit('could not read the latest CrossPoint release')
    tag=rel['tag_name']; src=text(f'https://raw.githubusercontent.com/{FW}/{tag}/src/util/FirmwareIdentity.h')
    m=re.search(r'PLUGIN_CAPABILITIES\s*=(.*?);',src,re.S)
    caps={c for part in re.findall(r'"([^"]*)"',m.group(1)) for c in part.split(',') if c} if m else None
    assets={x.group(1) for a in rel['assets'] if (x:=re.match(r'crosspoint-[\d.]+-(.+)\.bin$',a['name']))}
    return {'version':tag,'date':rel['published_at'],'url':rel['html_url'],'caps':caps,'assets':assets}

if __name__=='__main__':
    cat=json.loads(get(CATALOG)); os.makedirs(SITE+'/shots',exist_ok=True); os.makedirs(CACHE,exist_ok=True)
    if len(cat['plugins'])<20: sys.exit('catalog looks broken, keeping the previous site')
    fw=firmware(); R=json.load(open(HERE+'/readers.json'))
    for a in sorted(fw['assets']-{r['asset'] for r in R}):   # a reader added to CrossPoint since readers.json was written
        print('new reader, no specs yet:',a); R.append({'id':a,'asset':a,'name':a.replace('_',' ').title(),'size':'','w':0,'h':0,'match':re.escape(a),'note':'New in this release. Details are not filled in yet.','new':1})
    for r in R: r['supported']=not fw['assets'] or r['asset'] in fw['assets']
    ver=tuple(int(x) for x in re.findall(r'\d+',fw['version'])[:3])
    with ThreadPoolExecutor(8) as ex: L=list(ex.map(one,cat['plugins']))
    fails=sum((o.pop('_fail') for o in L),[])
    # screens captured in the emulator, for plugins whose authors show none
    for o in L:
        if o['shots']: continue
        for f in sorted(glob.glob(f"captures/{o['id']}-[0-9].webp")):
            shutil.copy(f,f"{SITE}/shots/emu-{os.path.basename(f)}")
            with Image.open(f) as im: o['shots'].append({'src':'shots/emu-'+os.path.basename(f),'w':im.width,'h':im.height,'emu':1})
    used={s['src'] for o in L for s in o['shots']}
    for f in os.listdir(SITE+'/shots'):
        if 'shots/'+f not in used and f.endswith('.webp'): os.remove(f'{SITE}/shots/{f}')
    L.sort(key=lambda o:o['title'].lower())
    # notes.tsv: id, category, fit, summary, needs, fit note (hand-written; new plugins fall back to their own description)
    N={r[0]:r+['']*(6-len(r)) for r in (l.rstrip('\n').split('\t') for l in open(HERE+'/notes.tsv')) if len(r)>1}
    keep=('id','title','author','version','repository','release_url','published_at','stars','license','homepage','archived','shots','run','ui','named','sizes')
    out=[]
    for o in L:
        r=list(N.get(o['id'],[o['id'],'new','unclear',o['description'],'','New in the catalog. This is its own description']))
        r[2],_,extra=r[2].partition(':')   # 'other:CrossNext' names the firmware it needs; 'sized:480x800,528x792' the screens it is drawn for
        only=extra if r[2]=='other' else ''
        miss=set(filter(None,(o['compat'].get('requires') or '').split(',')))-(fw['caps'] or set())
        if fw['caps'] and miss: r[2]='other'
        elif r[2]=='newer' and ver>CHECKED_AGAINST: r[2]='unclear'
        t=o['notes_text']+json.dumps(o['ui'] or '')
        o['named']=[x['id'] for x in R if re.search(x['match'],t,re.I if x['match'].islower() else 0)]
        o['sizes']=sorted({f'{min(a,b)}x{max(a,b)}' for a,b in ((int(a),int(b)) for a,b in re.findall(r'\b(\d{3,4}) ?[x×*] ?(\d{3,4})\b',t))}|set(extra.split(',') if r[2]=='sized' and extra else ()))
        out.append({k:o.get(k) for k in keep}|dict(cat=r[1],fit=r[2],only=only,about=r[3],needs=r[4],fitnote=r[5]))
        if o['id'] not in N: print('no notes yet:',o['id'],'-',o['description'])
    js=lambda x:json.dumps(x,ensure_ascii=False).replace('<','\\u003c').replace('\u2028','').replace('\u2029','')
    with open(SITE+'/plugins.js','w') as f: f.write('window.CHECKED='+js(cat['generated_at'])+';\nwindow.FIRMWARE='+js({k:fw[k] for k in('version','date','url')})+';\nwindow.READERS='+js([{k:v for k,v in r.items() if k not in('match','asset')} for r in R])+';\nwindow.PLUGINS=[\n'+',\n'.join(map(js,out))+'\n];\n')
    print(len(L),'plugins;',sum(bool(o['shots']) for o in L),'with screenshots;',len(used),'images')
    for x in fails: print('skipped',x)
