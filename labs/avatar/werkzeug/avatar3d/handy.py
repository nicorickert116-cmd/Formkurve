"""Seite so erleben wie auf dem Handy: DPR 3, langsames Netz, sofort auf Kniebeugen tippen, laufende Wiedergabe abfotografieren"""
import subprocess,time,base64,sys,cv2,numpy as np; from playwright.sync_api import sync_playwright
D=sys.argv[1]; mbit=float(sys.argv[2]); s=subprocess.Popen(['python3','-m','http.server','8861','--bind','127.0.0.1'],cwd=D,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(.6)
try:
    with sync_playwright() as p:
        b=p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']); c=b.new_context(viewport={'width':390,'height':700},device_scale_factor=1,is_mobile=True,has_touch=True); pg=c.new_page(); cd=c.new_cdp_session(pg); cd.send('Network.enable'); cd.send('Network.emulateNetworkConditions',dict(offline=False,latency=60,downloadThroughput=mbit*125000,uploadThroughput=5e5))
        pg.on('pageerror',lambda e:print('E',e)); t0=time.time(); an=[]; pg.on('requestfinished',lambda r:an.append((r.url.split('/')[-1],round(time.time()-t0,1)))); pg.goto('http://127.0.0.1:8861/',wait_until='commit'); time.sleep(1); 
        for _ in range(100):
            if pg.evaluate("!!document.querySelector('[data-ex=squat]')&&typeof avatar!=='undefined'"): break
            time.sleep(.5)
        print('bedienbar nach',round(time.time()-t0,1)); pg.click('[data-ex=squat]'); o=[]
        for i in range(8): time.sleep(1.3); im=cv2.imdecode(np.frombuffer(pg.screenshot(type='jpeg'),np.uint8),1); o.append(im[60:560])
        cv2.imwrite('/tmp/a.png',np.vstack([np.hstack(o[:4]),np.hstack(o[4:])])); print(an); print(pg.evaluate("[document.body.dataset.stufen]")); b.close()
finally: s.terminate()
