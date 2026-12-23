import sys,subprocess,time,base64; from playwright.sync_api import sync_playwright
import cv2,numpy as np
# zwei.py seite "js" "js" …  : js liefert nichts, danach wird das Bild genommen
SE=sys.argv[1]; W,H,S=[int(x) for x in sys.argv[2].split(',')]; s=subprocess.Popen(['python3','-m','http.server','8805','--bind','127.0.0.1'],cwd=SE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(.6)
try:
    with sync_playwright() as p:
        b=p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']); pg=b.new_context(viewport={'width':W,'height':H},device_scale_factor=S).new_page(); pg.on('pageerror',lambda e:print('E',str(e)[:900])); pg.goto('http://127.0.0.1:8805/'); pg.wait_for_function("document.body.dataset.stufen",timeout=90000); pg.add_style_tag(content='.panel,.top{visibility:hidden}')
        for i,x in enumerate(sys.argv[3:]):
            d=pg.evaluate("(()=>{"+x+";return avatar.el.toDataURL('image/png').split(',')[1]})()"); open(f'/tmp/zw_{i}.png','wb').write(base64.b64decode(d))
        b.close()
finally: s.terminate()
