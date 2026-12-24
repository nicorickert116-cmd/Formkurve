import subprocess,time,json; from playwright.sync_api import sync_playwright
s=subprocess.Popen(['python3','-m','http.server','8804','--bind','127.0.0.1'],cwd='/home/claude/m3d/seite6',stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(.7)
try:
    with sync_playwright() as p:
        b=p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']); f=[]
        for (W,H,S,touch) in ((390,763,1,True),(1000,700,1,False)):
            c=b.new_context(viewport={'width':W,'height':H},device_scale_factor=S,has_touch=touch,is_mobile=touch); pg=c.new_page(); pg.on('console',lambda m:f.append(m.text[:300]) if m.type in('error','warning') and 'GPU stall' not in m.text else None); pg.on('pageerror',lambda e:f.append(str(e))); pg.goto('http://127.0.0.1:8804/'); pg.wait_for_selector('body[data-stufen]',timeout=120000,state='attached'); time.sleep(1.5); n='h' if touch else 'd'
            pg.screenshot(path=f'/tmp/u{n}0.png'); print(n,'Breite',pg.evaluate('[document.documentElement.scrollWidth,innerWidth]'),'Karte',pg.evaluate('avatar.karte()'))
            if touch: pg.click('#grip'); time.sleep(1.2)
            pg.screenshot(path=f'/tmp/u{n}1.png')
            pg.evaluate("(()=>{const e=document.getElementById('sMuscle'); e.value=100; e.dispatchEvent(new Event('input'));})()"); time.sleep(1.5); pg.screenshot(path=f'/tmp/u{n}2.png'); print('  Muskel',pg.inner_text('#vMuscle'))
            if touch: pg.click('#grip'); time.sleep(1.2)
            m=pg.evaluate('avatar.karte()'); X=lambda u,v:((u-m['cx'])*m['s']+m['ax'],(v-m['cy'])*m['s']+m['ay'])
            for nm,u,v in(('Brust',200,185),('Bauch',222,250),('Schulter',150,165),('Bizeps',142,215),('Bein',190,450),('Bein unter Hose',190,390),('Knie',190,500),('Kopf',222,60),('Unterarm',118,275),('Hintergrund',60,100)): x,y=X(u,v); print('   ',nm,'->',pg.evaluate(f'avatar.groupAt({x},{y})'))
            x,y=X(200,185); (pg.touchscreen.tap if touch else pg.mouse.click)(x,y); time.sleep(2); pg.screenshot(path=f'/tmp/u{n}3.png'); print('  Tipp:',pg.inner_text('#tip').replace('\n',' '))
            pg.click('[data-view=back]'); time.sleep(3); print('  Winkel',round(pg.evaluate('avatar.winkel'),1),[e.inner_text() for e in pg.query_selector_all('[data-view].on')]); pg.screenshot(path=f'/tmp/u{n}4.png')
            pg.mouse.move(*X(222,300)); pg.mouse.down(); [pg.mouse.move(X(222,300)[0]+i*6,X(222,300)[1]) for i in range(12)]; pg.mouse.up(); time.sleep(3); print('  nach Ziehen',round(pg.evaluate('avatar.winkel'),1)); pg.click('[data-ex=pullup]'); time.sleep(2); pg.screenshot(path=f'/tmp/u{n}5.png')
            print('  zeigt',pg.evaluate('avatar.zeig'),'Winkel',round(pg.evaluate('avatar.winkel'),1)); pg.click('[data-ex=bench]'); time.sleep(2.5); print('  zeigt',pg.evaluate('avatar.zeig')); pg.screenshot(path=f'/tmp/u{n}6.png'); pg.click('[data-ex=squat]'); time.sleep(2); print('  zeigt',repr(pg.evaluate('avatar.zeig')),pg.evaluate('avatar.zeit()')); pg.click('[data-ex=bench]'); pg.click('[data-ex=\"\"]'); time.sleep(1.5); print('  nach schnellem Wechsel',repr(pg.evaluate('avatar.zeig')),pg.evaluate('getComputedStyle(avatar.el).opacity'),round(pg.evaluate('avatar.winkel'),1))
            if touch: pg.click('#grip'); time.sleep(1); pg.evaluate("document.getElementById('groups').scrollIntoView()"); time.sleep(.5); pg.screenshot(path=f'/tmp/u{n}7.png')
            pg.click('#reset'); time.sleep(1.5); print('  Reset',pg.inner_text('#vMuscle'),pg.evaluate('avatar.state.ex'),pg.is_hidden('#tip')); c.close()
        print('Meldungen',f); b.close()
finally: s.terminate()

