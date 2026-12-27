import base64
import concurrent.futures
import json
import os
import socket
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request

SOURCE_URL = 'https://raw.githubusercontent.com/CAA-Family/CAA_V2ray/main/splitted/iran-verified.txt'


def candidates():
    lines = urllib.request.urlopen(SOURCE_URL, timeout=60).read().decode(errors='ignore').splitlines()
    out = []
    seen = set()
    for line in lines:
        line = line.strip()
        if not line or line in seen:
            continue
        seen.add(line)
        try:
            u = urllib.parse.urlparse(line)
            q = urllib.parse.parse_qs(u.query)
            if (u.scheme == 'vless' and q.get('type', [''])[0] == 'ws'
                    and q.get('security', [''])[0] == 'tls' and u.port == 443
                    and u.hostname and u.username):
                out.append(line)
        except Exception:
            continue
    return out


def xray_config(line, port):
    u = urllib.parse.urlparse(line)
    q = urllib.parse.parse_qs(u.query)
    host = q.get('host', [''])[0] or u.hostname
    sni = q.get('sni', [''])[0] or host
    path = urllib.parse.unquote(q.get('path', ['/'])[0] or '/')
    user = {'id': urllib.parse.unquote(u.username), 'encryption': q.get('encryption', ['none'])[0] or 'none'}
    if q.get('flow', [''])[0]:
        user['flow'] = q['flow'][0]
    tls = {'serverName': sni, 'allowInsecure': False}
    if q.get('fp', [''])[0]:
        tls['fingerprint'] = q['fp'][0]
    if q.get('alpn', [''])[0]:
        tls['alpn'] = [x for x in q['alpn'][0].split(',') if x]
    return {
        'log': {'loglevel': 'none'},
        'inbounds': [{'listen': '127.0.0.1', 'port': port, 'protocol': 'socks',
                      'settings': {'udp': False}}],
        'outbounds': [{
            'protocol': 'vless',
            'settings': {'vnext': [{'address': u.hostname, 'port': u.port, 'users': [user]}]},
            'streamSettings': {
                'network': 'ws',
                'security': 'tls',
                'tlsSettings': tls,
                'wsSettings': {'path': path, 'headers': {'Host': host}},
            },
        }],
    }


def curl(port, url, timeout, write_out=None):
    cmd = ['curl', '-sS', '--max-time', str(timeout), '-x', f'socks5h://127.0.0.1:{port}']
    if write_out:
        cmd += ['-o', os.devnull, '-w', write_out]
    cmd.append(url)
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 10)
    return result.stdout.strip()


def test(item):
    index, line = item
    port = 20000 + index
    config_path = None
    proc = None
    try:
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as f:
            json.dump(xray_config(line, port), f)
            config_path = f.name
        proc = subprocess.Popen(['./xray', 'run', '-config', config_path],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        deadline = time.time() + 10
        while time.time() < deadline:
            if proc.poll() is not None:
                return None
            try:
                with socket.create_connection(('127.0.0.1', port), timeout=1):
                    break
            except OSError:
                time.sleep(0.2)
        else:
            return None
        country = curl(port, 'https://ipapi.co/country_code/', 15)
        if country.strip().upper() != 'US':
            return None
        speed_text = curl(port, 'https://speed.cloudflare.com/__down?bytes=2000000', 30,
                          write_out='%{speed_download}')
        speed = float(speed_text or 0)
        if speed <= 0:
            return None
        print(f'US ok {speed:.0f} B/s {line[:60]}', flush=True)
        return speed, line
    except Exception as e:
        print(f'test failed on port {port}: {e}', flush=True)
        return None
    finally:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
        if config_path:
            try:
                os.unlink(config_path)
            except OSError:
                pass


def main():
    lines = candidates()
    print(f'Candidates: {len(lines)}', flush=True)
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as pool:
        for result in pool.map(test, enumerate(lines)):
            if result:
                results.append(result)
    results.sort(key=lambda x: x[0], reverse=True)
    print(f'US working: {len(results)}', flush=True)
    if not results:
        print('No US working configs; keeping previous sub.txt', flush=True)
        return
    top = [line for _, line in results[:20]]
    with open('sub.txt', 'w') as f:
        f.write(base64.b64encode('\n'.join(top).encode()).decode())
    print(f'Wrote {len(top)} configs to sub.txt', flush=True)


if __name__ == '__main__':
    main()
