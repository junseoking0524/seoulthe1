# -*- coding: utf-8 -*-
"""sitemap.xml의 모든 주소를 IndexNow(Bing·네이버 등)로 색인 요청합니다.

  python3 tools/indexnow.py

키 파일: 저장소 루트의 <키>.txt (내용 = 키). 배포된 뒤에 실행하세요.
"""
import glob, json, os, re, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
key_files = [f for f in glob.glob(os.path.join(ROOT, '*.txt')) if re.fullmatch(r'[0-9a-f]{32}\.txt', os.path.basename(f))]
KEY = os.path.basename(key_files[0])[:-4]
HOST = 'www.seoulthe1.com'
urls = re.findall(r'<loc>([^<]+)</loc>', open(os.path.join(ROOT, 'sitemap.xml'), encoding='utf-8').read())
body = json.dumps({'host': HOST, 'key': KEY, 'keyLocation': f'https://{HOST}/{KEY}.txt', 'urlList': urls}).encode()
for ep in ['https://api.indexnow.org/indexnow', 'https://searchadvisor.naver.com/indexnow']:
    req = urllib.request.Request(ep, data=body, headers={'Content-Type': 'application/json; charset=utf-8'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(ep, r.status, len(urls), 'urls')
    except urllib.error.HTTPError as e:
        print(ep, e.code, e.read()[:300])
