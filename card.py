"""Make a small memory card image holding one plugin. Usage: card.py <plugin> <16|32> <MB> <image>"""
import json,os,struct,subprocess,sys,tempfile,urllib.request
name,bits,mb,out=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
C='https://raw.githubusercontent.com/crosspoint-reader/crosspoint-plugin-hub/main/community-catalog.json'
get=lambda u:urllib.request.urlopen(u,timeout=40).read()
p=next(p for p in json.loads(get(C))['plugins'] if p['name']==name)
start=2048; total=mb*2048
with open(out,'wb') as f:
    f.truncate(total*512); f.seek(446); f.write(struct.pack('<B3sB3sII',0,b'\xfe\xff\xff',0x0C if bits==32 else 0x0E,b'\xfe\xff\xff',start,total-start)); f.seek(510); f.write(b'\x55\xaa')
subprocess.run(['mkfs.vfat','-F',str(bits),'-s','1' if bits==32 else '2','--offset',str(start),out,str((total-start)//2)],check=True)
files={f'plugins/{name}/{f}':get(p['base']+f) for f in p['files']}
files['.crosspoint/settings.json']=json.dumps({'pluginsEnabled':1,'pluginHubPromptHidden':1}).encode()
files['.crosspoint/wifi.json']=json.dumps({'lastConnectedSsid':'PICSimLabWifi','credentials':[{'ssid':'PICSimLabWifi','password_obf':'','password_len':0}]}).encode()
dev=f'{out}@@{start*512}'; made=set()
for path,data in files.items():
    parts=path.split('/')
    for i in range(1,len(parts)):
        d='/'.join(parts[:i])
        if d not in made: subprocess.run(['mmd','-i',dev,'::'+d],check=True); made.add(d)
    with tempfile.NamedTemporaryFile() as t:
        t.write(data); t.flush(); subprocess.run(['mcopy','-i',dev,t.name,'::'+path],check=True)
