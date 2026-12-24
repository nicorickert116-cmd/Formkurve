"""Gelenke groß in der Seite: nah.py seite px "ex:t:winkel:knochen:halb[:muskel:fett]" … --sp=n -> /tmp/a.png  (halb = halbe Bildhöhe in Figurpixeln)"""
import sys,subprocess,time,base64,cv2,numpy as np; from playwright.sync_api import sync_playwright
SE=sys.argv[1]; PX=int(sys.argv[2]); A=[a for a in sys.argv[3:] if not a.startswith('--')]; sp=int(next((a.split('=')[1] for a in sys.argv if a.startswith('--sp=')),min(len(A),4))); aus=next((a.split('=')[1] for a in sys.argv if a.startswith('--aus=')),'/tmp/a.png')
s=subprocess.Popen(['python3','-m','http.server','8815','--bind','127.0.0.1'],cwd=SE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(.6); B=None
import json; sys.path.insert(0,'/home/claude/m3d')
ORD=json.load(open('/tmp/ordnung.json'))
JS="""([ex,t,w,b,h,m,f])=>{avatar.set({reset:1,muscle:m,fat:f});avatar.lauf(t,w,ex);const v=avatar.bones[b].position.clone();return avatar.lupe(v,h)}"""
try:
    with sync_playwright() as p:
        b=p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']); pg=b.new_context(viewport={'width':700,'height':700},device_scale_factor=2).new_page(); pg.on('pageerror',lambda e:print('E',str(e)[:900])); pg.goto('http://127.0.0.1:8815/'); pg.wait_for_function("document.body.dataset.stufen",timeout=90000); o=[]
        for a in A:
            q=a.split(':'); m,f=(q[5],q[6]) if len(q)>6 else (50,50); d=pg.evaluate(JS,[q[0],float(q[1]),float(q[2]),ORD.index(q[3]),float(q[4]),float(m),float(f)]); im=cv2.imdecode(np.frombuffer(base64.b64decode(d.split(',')[1]),np.uint8),1); h,w=im.shape[:2]; n=min(h,w); im=im[(h-n)//2:(h+n)//2,(w-n)//2:(w+n)//2]; im=cv2.resize(im,(PX,PX),interpolation=cv2.INTER_AREA); cv2.putText(im,a,(6,16),0,.42,(150,150,150),1,cv2.LINE_AA); o.append(im)
        b.close()
finally: s.terminate()
while len(o)%sp: o.append(o[0]*0)
r=np.vstack([np.hstack(o[i:i+sp]) for i in range(0,len(o),sp)]); f=min(1,2000/r.shape[1]); cv2.imwrite(aus,cv2.resize(r,None,fx=f,fy=f,interpolation=cv2.INTER_AREA))
