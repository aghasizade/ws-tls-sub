import urllib.request, urllib.parse, base64
url='https://raw.githubusercontent.com/CAA-Family/CAA_V2ray/main/splitted/iran-verified.txt'
lines=urllib.request.urlopen(url,timeout=60).read().decode().splitlines()
out=[]
for l in lines:
 u=urllib.parse.urlparse(l); q=urllib.parse.parse_qs(u.query)
 if u.scheme=='vless' and q.get('type',[''])[0]=='ws' and q.get('security',[''])[0]=='tls' and u.port==443:
  out.append(l)
open('sub.txt','w').write(base64.b64encode(('\n'.join(out)).encode()).decode())
print(len(out))
