import urllib.request,urllib.parse,base64,json,subprocess,time,concurrent.futures,os,zipfile,stat,re,html
if not os.path.exists('./xray'):
 urllib.request.urlretrieve('https://github.com/XTLS/Xray-core/releases/download/v24.12.18/Xray-linux-64.zip','xray.zip')
 zipfile.ZipFile('xray.zip').extract('xray')
 os.chmod('xray',0o755)
urls=['https://raw.githubusercontent.com/CAA-Family/CAA_V2ray/main/All-Configs','https://raw.githubusercontent.com/CAA-Family/CAA_V2ray/main/splitted/by-country/US.txt','https://raw.githubusercontent.com/chaishpish/free_server_v2ray/main/@TFMTProto','https://raw.githubusercontent.com/patterniha/Free-Configs/main/configs.txt']
lines=[]
for url in urls:
 try: lines+=urllib.request.urlopen(url,timeout=60).read().decode().splitlines()
 except Exception: pass
# Telegram channels: latest posts from public preview pages
for channel,pages in [('configraygan',5),('ConfigX2ray',3),('meliproxyy',3),('oneclickvpnkeys',3),('SOSkeyNET',3),('patt_channel_x',3)]:
 try:
  url=f'https://t.me/s/{channel}'
  for _ in range(pages):
   req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
   page=urllib.request.urlopen(req,timeout=60).read().decode('utf-8','ignore')
   lines+=re.findall(r'vless://[^\s<"\']+',html.unescape(page))
   ids=[int(x) for x in re.findall(rf'data-post="{channel}/(\d+)"',page,re.I)]
   if not ids: break
   url=f'https://t.me/s/{channel}?before={min(ids)}'
 except Exception:
  pass
lines=list(dict.fromkeys(lines))
cfgs=[]
for l in lines:
 u=urllib.parse.urlparse(l); q={k:v[0] for k,v in urllib.parse.parse_qs(u.query).items()}
 if u.scheme=='vless' and q.get('type')=='ws' and q.get('security')=='tls' and u.port==443:
  cfgs.append((l,u,q))
def test(item):
 i,(l,u,q)=item; port=20000+i
 cfg={"log":{"loglevel":"none"},"inbounds":[{"port":port,"protocol":"socks","settings":{"udp":False}}],"outbounds":[{"protocol":"vless","settings":{"vnext":[{"address":u.hostname,"port":u.port,"users":[{"id":u.username,"encryption":"none"}]}]},"streamSettings":{"network":"ws","security":"tls","tlsSettings":{"serverName":q.get('sni') or q.get('host') or u.hostname},"wsSettings":{"path":q.get('path','/'),"headers":{"Host":q.get('host') or u.hostname}}}}]}
 open(f'/tmp/c{i}.json','w').write(json.dumps(cfg))
 p=subprocess.Popen(['./xray','run','-c',f'/tmp/c{i}.json'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 try:
  time.sleep(0.8)
  r=subprocess.run(['curl','-s','--noproxy','*','--max-time','10','--socks5-hostname',f'127.0.0.1:{port}','http://ip-api.com/json/'],capture_output=True,text=True)
  if r.returncode or not r.stdout: return None
  d=json.loads(r.stdout)
  if d.get('countryCode')!='US': return None
  g=subprocess.run(['curl','-s','--noproxy','*','--max-time','10','-o','/dev/null','-w','%{http_code}','--socks5-hostname',f'127.0.0.1:{port}','https://gemini.google.com/'],capture_output=True,text=True)
  if g.stdout.strip() in ('000',''): return None
  m=subprocess.run(['curl','-s','--noproxy','*','--max-time','10','-o','/dev/null','-w','%{http_code}','--socks5-hostname',f'127.0.0.1:{port}','https://muse.ai/'],capture_output=True,text=True)
  if m.stdout.strip() in ('000','403','451'): return None
  s=subprocess.run(['curl','-s','--noproxy','*','--max-time','15','-o','/dev/null','-w','%{speed_download}','--socks5-hostname',f'127.0.0.1:{port}','https://speed.cloudflare.com/__down?bytes=2000000'],capture_output=True,text=True)
  speed=float(s.stdout or 0)
  return (speed,l)
 except Exception:
  return None
 finally:
  p.kill()
with concurrent.futures.ThreadPoolExecutor(8) as ex:
 res=[r for r in ex.map(test,enumerate(cfgs)) if r]
res.sort(reverse=True)
out=[]
for i,(speed,l) in enumerate(res[:20]):
 name=urllib.parse.unquote(l.split('#',1)[1]) if '#' in l else ''
 m=re.match(r'([\U0001F1E6-\U0001F1FF]{2})',name)
 code=''.join(chr(ord(c)-0x1F1E6+65) for c in m.group(1)) if m else 'XX'
 out.append(l.split('#')[0]+'#'+urllib.parse.quote(f'TamamKarbordi-{code}-{i+1:02d} @tamamkarbordi'))
print('US working',len(res),'kept',len(out))
if out:
 open('sub.txt','w').write(base64.b64encode(('\n'.join(out)).encode()).decode())
else:
 print('none verified, keeping previous sub.txt')
