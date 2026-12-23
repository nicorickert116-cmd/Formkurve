"""Die Seite wirklich laufen lassen, Bild für Bild mit eigener Uhr: film.py seite ziel.mp4 "ab_sek:js" … -- dauer fps W,H,S"""
import sys,subprocess,time,base64,cv2,numpy as np,json; from playwright.sync_api import sync_playwright
SE,ZI=sys.argv[1:3]; k=sys.argv.index('--'); AK=sorted([(float(x.split(':',1)[0]),x.split(':',1)[1]) for x in sys.argv[3:k]]); DAU,FPS=float(sys.argv[k+1]),int(sys.argv[k+2]); W,H,S=[int(x) for x in sys.argv[k+3].split(',')]
s=subprocess.Popen(['python3','-m','http.server','8806','--bind','127.0.0.1'],cwd=SE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(.6)
try:
    with sync_playwright() as p:
        b=p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']); c=b.new_context(viewport={'width':W,'height':H},device_scale_factor=S); c.add_init_script("window.__q=[];window.__t=0;window.requestAnimationFrame=f=>{window.__q.push(f);return window.__q.length};window.__schritt=dt=>{window.__t+=dt;const q=window.__q;window.__q=[];q.forEach(f=>f(window.__t))};"); pg=c.new_page(); pg.on('pageerror',lambda e:print('E',str(e)[:900])); pg.goto('http://127.0.0.1:8806/'); pg.wait_for_function("document.body.dataset.fertig",timeout=90000,polling=300); pg.add_style_tag(content='.panel,.top{visibility:hidden}')
        ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','image2pipe','-c:v','mjpeg','-r',str(FPS),'-i','-','-pix_fmt','yuv420p','-crf','20','-vf','scale=trunc(iw/2)*2:trunc(ih/2)*2',ZI],stdin=subprocess.PIPE); t=0.; pg.evaluate("__schritt(100)"); letzt=None
        while t<DAU:
            while AK and AK[0][0]<=t: pg.evaluate("(()=>{"+AK.pop(0)[1]+"})()")
            d=pg.evaluate(f"(()=>{{__schritt({1000/FPS});return avatar.el.toDataURL('image/jpeg',.92).split(',')[1]}})()"); j=base64.b64decode(d)
            if len(j)<9000 and letzt: j=letzt                               # nichts neu gezeichnet: Bild bleibt stehen
            letzt=j; ff.stdin.write(j); t+=1/FPS
        ff.stdin.close(); ff.wait(); b.close()
finally: s.terminate()
