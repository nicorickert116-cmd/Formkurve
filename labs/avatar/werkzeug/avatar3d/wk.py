"""Seite in der Safari-Technik (WebKit) öffnen und fotografieren"""
import subprocess,time,json,urllib.request,base64,os,sys
D=sys.argv[1]; js=sys.argv[2:] 
def rq(m,p,d=None):
    r=urllib.request.Request('http://127.0.0.1:4455'+p,method=m,data=None if d is None else json.dumps(d).encode(),headers={'Content-Type':'application/json'}); return json.loads(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r,timeout=240).read())['value']
env=dict(os.environ,DISPLAY=':77',LIBGL_ALWAYS_SOFTWARE='1',WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS='1',WEBKIT_FORCE_SANDBOX='0',NO_PROXY='127.0.0.1,localhost',no_proxy='127.0.0.1,localhost'); [env.pop(k,None) for k in('HTTP_PROXY','HTTPS_PROXY','http_proxy','https_proxy','ALL_PROXY','all_proxy')]
P=[subprocess.Popen(['Xvfb',':77','-screen','0','1200x1000x24'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)]; time.sleep(1); P.append(subprocess.Popen(['python3','-m','http.server','8871','--bind','127.0.0.1'],cwd=D,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)); P.append(subprocess.Popen(['WebKitWebDriver','--port=4455'],env=env,stdout=subprocess.DEVNULL,stderr=open('/tmp/wk.err','w'))); time.sleep(1.5)
try:
    s=rq('POST','/session',{'capabilities':{'alwaysMatch':{'webkitgtk:browserOptions':{'binary':'/usr/lib/x86_64-linux-gnu/webkit2gtk-4.1/MiniBrowser','args':['--automation']}}}}); S='/session/'+s['sessionId']; print(s['capabilities'].get('browserVersion')); rq('POST',S+'/timeouts',{'script':200000,'pageLoad':200000}); rq('POST',S+'/window/rect',{'width':430,'height':860}); rq('POST',S+'/url',{'url':'http://127.0.0.1:8871/'})
    ex=lambda j:rq('POST',S+'/execute/sync',{'script':j,'args':[]})
    for _ in range(90):
        if ex("return document.body.dataset.stufen||''"): break
        time.sleep(1)
    print(ex("const g=document.createElement('canvas').getContext('webgl2'); return [g?g.getParameter(g.VERSION):'kein WebGL2', g?g.getParameter(g.MAX_VERTEX_ATTRIBS):0, document.body.dataset.stufen, navigator.userAgent, innerWidth, innerHeight]"))
    for i,j in enumerate(js):
        r=ex(j); print('->',str(r)[:200]) if r is not None and not str(r).startswith('data:') else None
        if str(r).startswith('data:'): open(f'/tmp/wk_{i}.png','wb').write(base64.b64decode(r.split(',')[1]))
        else: open(f'/tmp/wk_{i}.png','wb').write(base64.b64decode(rq('GET',S+'/screenshot')))
    rq('DELETE',S)
finally: [p.terminate() for p in P[::-1]]
