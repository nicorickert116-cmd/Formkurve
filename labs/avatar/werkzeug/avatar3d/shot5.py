"""Bilder der neuen Seite: python3 shot4.py ziel "zeit:winkel:muskel:fett[:Gruppe=Wert/…][:an=0,1,…]" … -- W,H,S [panelzu]"""
import sys,subprocess,time,base64,json; from playwright.sync_api import sync_playwright
out=sys.argv[1]; a=sys.argv[2:]; k=a.index('--') if '--' in a else len(a); L=a[:k]; W,H,S=[int(x) for x in (a[k+1] if k<len(a) else '432,760,2').split(',')]; SE='/home/claude/m3d/seite4'; PO='8803'
s=subprocess.Popen(['python3','-m','http.server',PO,'--bind','127.0.0.1'],cwd=SE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(.7)
try:
    with sync_playwright() as p:
        b=p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']); c=b.new_context(viewport={'width':W,'height':H},device_scale_factor=S,reduced_motion='reduce'); pg=c.new_page(); pg.on('console',lambda m:print('C',m.text[:1500]) if m.type=='error' else None); pg.on('pageerror',lambda e:print('E',e)); pg.goto(f'http://127.0.0.1:{PO}/'); pg.wait_for_selector('body[data-stufen]',timeout=120000,state='attached')
        if '--voll' in a: pg.add_style_tag(content='.panel,.top{visibility:hidden}'); 
        if '--ohnehaut' in a or '--ohneao' in a: pg.evaluate("(w)=>{const m=[];avatar.szene.traverse(o=>{for(const q of [].concat(o.material||[])) if(q.uniforms&&q.uniforms.tA) m.push(q)});const c=document.createElement('canvas');c.width=c.height=4;const g=c.getContext('2d');g.fillStyle=w=='tA'?'#808080':'#fff';g.fillRect(0,0,4,4);for(const q of m){const t=new (q.uniforms.tM.value.constructor)(c);t.needsUpdate=true;Object.defineProperty(q.uniforms[w],'value',{get:()=>t,set:()=>{}})}}",'tA' if '--ohnehaut' in a else 'tO')
        for i,x in enumerate(L):
            q=x.split(':'); g={}; an=[0]*11
            for e in q[4:]:
                if e.startswith('an='): an=[float(v) for v in e[3:].split('/')]
                elif e: g={y.split('=')[0]:int(y.split('=')[1]) for y in e.split('/')}
            d=pg.evaluate(f"(()=>{{avatar.set({{reset:1,muscle:{q[2]},fat:{q[3]},groups:{json.dumps(g,ensure_ascii=False)}}});avatar.an({json.dumps(an)});avatar.puls(.5);avatar.zeige({q[0].split('@')[0]},{q[1]},'{(q[0]+"@").split("@")[1]}');return avatar.el.toDataURL('image/png').split(',')[1]}})()"); open(f'{out}_{i}.png','wb').write(base64.b64decode(d))
        json.dump(pg.evaluate('avatar.karte()'),open('/tmp/nb_karte.json','w')); b.close()
finally: s.terminate()
