#!/usr/bin/env python3
"""Make memory card images that open a plugin in the eink-qemu emulator. Needs mkfs.vfat and mtools (Linux).
  cards.py site            cards for every plugin marked "card" in site/plugins.js, plus the CrossPoint firmware
  cards.py ID IMAGE        one card
The Wi-Fi entry is the emulator's own open network."""
import json, os, re, struct, subprocess, sys, tempfile, urllib.request
from concurrent.futures import ThreadPoolExecutor
CATALOG='https://raw.githubusercontent.com/crosspoint-reader/crosspoint-plugin-hub/main/community-catalog.json'
FW='crosspoint-reader/crosspoint-reader'; BOARD='x4c'; START=2048; TOTAL=8*2048   # 8 MB, FAT16
get=lambda u:urllib.request.urlopen(u,timeout=40).read()
slug=lambda n:re.sub(r'[^a-z0-9-]','-',n.lower())

def build(p,out):
    with open(out,'wb') as f:
        f.truncate(TOTAL*512); f.seek(446)
        f.write(struct.pack('<B3sB3sII',0,b'\xfe\xff\xff',0x0E,b'\xfe\xff\xff',START,TOTAL-START)); f.seek(510); f.write(b'\x55\xaa')
    run=lambda *a:subprocess.run(a,check=True,stdout=subprocess.DEVNULL)
    run('mkfs.vfat','-F','16','-s','2','--offset',str(START),out,str((TOTAL-START)//2))
    files={}
    for f in p['files']:
        if '..' in f.split('/') or f.startswith('/'): raise ValueError('bad path '+f)
        files[f"plugins/{slug(p['name'])}/{f}"]=get(p['base']+f)
    files['.crosspoint/settings.json']=json.dumps({'pluginsEnabled':1,'pluginHubPromptHidden':1}).encode()
    files['.crosspoint/wifi.json']=json.dumps({'lastConnectedSsid':'PICSimLabWifi','credentials':[{'ssid':'PICSimLabWifi','password_obf':'','password_len':0}]}).encode()
    dev=f'{out}@@{START*512}'; made=set()
    for path,data in files.items():
        parts=path.split('/')
        for i in range(1,len(parts)):
            d='/'.join(parts[:i])
            if d not in made: run('mmd','-i',dev,'::'+d); made.add(d)
        with tempfile.NamedTemporaryFile() as t:
            t.write(data); t.flush(); run('mcopy','-i',dev,t.name,'::'+path)

if __name__=='__main__':
    P={slug(p['name']):p for p in json.loads(get(CATALOG))['plugins']}
    if sys.argv[1]!='site': build(P[sys.argv[1]],sys.argv[2]); sys.exit()
    s=open('site/plugins.js').read(); want=[p['id'] for p in json.loads(s[s.index('window.PLUGINS=')+15:].rstrip().rstrip(';')) if p['card'] and p['id'] in P]
    os.makedirs('site/try',exist_ok=True)
    with ThreadPoolExecutor(6) as ex: list(ex.map(lambda i:build(P[i],f'site/try/{i}.img'),want))
    tag=subprocess.run(['gh','release','view','-R',FW,'--json','tagName','-q','.tagName'],check=True,capture_output=True,text=True).stdout.strip()
    subprocess.run(['gh','release','download',tag,'-R',FW,'-p',f'crosspoint-{tag}-{BOARD}.bin','-p','LICENSE','-D','site/try','--clobber'],check=True)
    os.replace(f'site/try/crosspoint-{tag}-{BOARD}.bin',f'site/try/crosspoint-{BOARD}.bin'); os.replace('site/try/LICENSE','site/try/crosspoint-LICENSE.txt')
    print(len(want),'cards, CrossPoint',tag)
