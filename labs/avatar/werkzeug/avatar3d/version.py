"""Fassung eintragen: Dateigrößen, Ordner, Titelzeile. Aufruf: version.py v13 [seite6]"""
import re,json,os,sys
V=sys.argv[1]; S=sys.argv[2] if len(sys.argv)>2 else 'seite6'; s=open(S+'/main.js').read()
G={n:os.path.getsize(f'{S}/{V}/{n}') for n in ('koerper.json','uebung.json','studio.jpg','muskel.webp','haut2.webp','licht2.webp','haut1.webp','licht1.webp','haut0.webp','licht0.webp','haut4.webp','licht4.webp')}
s=re.sub(r"'v\d+/', GROESSE = \{[^}]*\}",f"'{V}/', GROESSE = "+json.dumps(G),s,count=1); open(S+'/main.js','w').write(s)
h=open(S+'/index.html').read(); h=re.sub(r'Version \d+','Version '+V[1:],h); h=re.sub(r'(style\.css|main\.js)\?v\d+',r'\1?'+V,h); open(S+'/index.html','w').write(h)
