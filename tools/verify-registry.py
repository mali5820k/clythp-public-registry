#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
import argparse, hashlib, json, pathlib, urllib.request, zipfile, io
p=argparse.ArgumentParser(); g=p.add_mutually_exclusive_group(required=True); g.add_argument('--assets',type=pathlib.Path);g.add_argument('--remote',action='store_true');a=p.parse_args()
root=pathlib.Path(__file__).resolve().parents[1]; rows=json.loads((root/'clyth-repo-store.json').read_bytes())['packages']; keys={r['name']+'@'+r['version'] for r in rows};assert len(keys)==len(rows)
for r in rows:
    key=r['name']+'@'+r['version']; assert set(r['dependencies'])<=keys, key
    data={}
    for field in ('source','notices'):
        url=r[field]; assert url.startswith(r['repository']+'/releases/download/v'+r['version']+'/')
        if a.remote:
            with urllib.request.urlopen(url,timeout=30) as f: b=f.read(33554433)
        else: b=(a.assets/r['repositoryName']/('v'+r['version'])/url.rsplit('/',1)[1]).read_bytes()
        assert len(b)<=33554432 and hashlib.sha256(b).hexdigest()==r[field+'Sha256'] and hashlib.blake2b(b,digest_size=32).hexdigest()==r[field+'Blake2b256'], (key,field)
        data[field]=b
    with zipfile.ZipFile(io.BytesIO(data['source'])) as z:
        assert z.testzip() is None; m=json.loads(z.read('package.json'));assert m['name']==r['name'] and m['version']==r['version'] and m.get('dependencies',[])==r['dependencies']
    c=json.loads(data['notices'])['components']; assert [{'id':x['id'],'spdx':x['spdx']} for x in c]==r['noticeComponents']
    for x in c:
        for l in x['licenseFiles']: assert hashlib.sha256(l['text'].encode()).hexdigest()==l['sha256']
    print('OK',key)
print('Verified',len(rows),'releases')
