"""Nahaufnahmen von Gelenken auf der Seite: gelenke.py ziel "zeit@übung:winkel:muskel:fett:knochen:halbbreite[:an=…]" …  -> ein Bogen"""
import sys,subprocess,time,base64,json,cv2,numpy as np; from playwright.sync_api import sync_playwright
out=sys.argv[1]; L=[x for x in sys.argv[2:] if not x.startswith('--')]; SP=int(next((x[10:] for x in sys.argv if x.startswith('--spalten=')),'6')); PX=int(next((x[5:] for x in sys.argv if x.startswith('--px=')),'420')); SE=next((x[8:] for x in sys.argv if x.startswith('--seite=')),'/home/claude/m3d/seite4')
import socket; so=socket.socket(); so.bind(('127.0.0.1',0)); PO=str(so.getsockname()[1]); so.close()
s=subprocess.Popen(['python3','-m','http.server',PO,'--bind','127.0.0.1'],cwd=SE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(.7); o=[]
NAM=json.load(open('/home/claude/m3d/w/knochen.json'))
try:
    with sync_playwright() as p:
        b=p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']); pg=b.new_context(viewport={'width':PX,'height':PX},device_scale_factor=1,reduced_motion='reduce').new_page(); pg.on('console',lambda m:print('C',m.text[:1500]) if m.type=='error' else None); pg.on('pageerror',lambda e:print('E',e)); pg.goto(f'http://127.0.0.1:{PO}/index.html'); pg.wait_for_selector('body[data-stufen]',timeout=120000,state='attached'); pg.add_style_tag(content='.panel,.top{visibility:hidden}')
        pg.evaluate("()=>{avatar.szene.updateMatrixWorld;window.__b=[];avatar.szene.traverse(o=>{if(o.isSkinnedMesh&&!window.__b.length)window.__b=o.skeleton.bones})}"); pg.evaluate("w=>avatar.an(w)",[0]*11)
        if '--ohnehaut' in sys.argv: pg.evaluate("()=>{const m=[];avatar.szene.traverse(o=>{for(const q of [].concat(o.material||[])) if(q.uniforms&&q.uniforms.tA) m.push(q)});const c=document.createElement('canvas');c.width=c.height=4;const g=c.getContext('2d');g.fillStyle='#808080';g.fillRect(0,0,4,4);for(const q of m){const t=new (q.uniforms.tM.value.constructor)(c);t.needsUpdate=true;Object.defineProperty(q.uniforms.tA,'value',{get:()=>t,set:()=>{}})}}")
        for x in L:
            q=x.split(':'); t,ex=(q[0]+'@').split('@')[:2]; an=[float(v) for v in q[6][3:].split('/')] if len(q)>6 else [0]*11
            d=pg.evaluate("""([t,w,m,f,e,k,h,an])=>{avatar.set({reset:1,muscle:m,fat:f});avatar.an(an);avatar.puls(.5);avatar.zeige(t,w,e);const p=__b[k].position,F=2000,be=.19198621771937624,a=w*Math.PI/180,X=p.x*Math.cos(a)+p.z*Math.sin(a),Z=-p.x*Math.sin(a)+p.z*Math.cos(a),dy=p.y;
              const z=F+0,cb=Math.cos(be),sb=Math.sin(be);window.__h=[X,dy,Z,h];avatar.nah(X,dy,Z,h);return avatar.el.toDataURL('image/png').split(',')[1]}""",[float(t),float(q[1]),int(q[2]),int(q[3]),ex,NAM.index(q[4]),float(q[5]),an]); im=cv2.imdecode(np.frombuffer(base64.b64decode(d),np.uint8),1); cv2.putText(im,f"{q[4]} {q[0]} {q[1]}",(6,16),0,.42,(200,200,200),1); o.append(im)
        b.close()
finally: s.terminate()
while len(o)%SP: o.append(o[0]*0)
r=np.vstack([np.hstack(o[i:i+SP]) for i in range(0,len(o),SP)]); cv2.imwrite(out,r); print(r.shape)
