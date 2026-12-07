#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Muhammad H. Ali (mali5820k)
# SPDX-License-Identifier: MIT
"""Verify the checked-in index, release objects, originals of notices and complete dependency locks."""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener
import zipfile


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


class SecureRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        require(urlsplit(newurl).scheme == 'https', 'insecure release redirect')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def read_json(path):
    return json.loads(path.read_bytes())


def digests(data):
    return hashlib.sha256(data).hexdigest(), hashlib.blake2b(data, digest_size=32).hexdigest()


def release_asset(row, key, args, limit):
    url = row[key]
    repository = 'https://github.com/' + args.owner + '/' + row['repositoryName']
    require(row['repository'] == repository, 'repository URL differs from registry owner')
    prefix = repository + '/releases/download/v' + row['version'] + '/'
    filename = url.rsplit('/', 1)[-1]
    require(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]+', filename) and url == prefix + filename,
            'invalid release asset URL: ' + url)
    if args.remote:
        with build_opener(SecureRedirect()).open(url, timeout=45) as stream:
            require(urlsplit(stream.geturl()).scheme == 'https', 'insecure release redirect')
            data = stream.read(limit + 1)
    else:
        directory = (args.workspace / row['repositoryName'] / 'artifacts' if args.workspace else
                     args.assets / row['repositoryName'])
        asset = directory / ('v' + row['version']) / filename
        require(asset.stat().st_size <= limit, 'oversized asset: '+filename)
        data = asset.read_bytes()
    require(len(data) <= limit, 'oversized release asset: '+filename)
    return data


def matches(version, requirement):
    op = requirement[0]
    if op not in ('^','~'):
        return version == requirement
    lower = tuple(map(int,requirement[1:].split('.')))
    value = tuple(map(int,version.split('.')))
    if value == lower:
        return True
    if value < lower or value[0] != lower[0]:
        return False
    if op == '^' and lower[0] > 0:
        return True
    return value[1] == lower[1] and (op == '~' or lower[1] > 0)


def verify_sums(directory):
    lines=(directory/'SHA256SUMS').read_text().splitlines()
    expected={p.name for p in directory.iterdir() if p.is_file() and p.name!='SHA256SUMS'}
    seen=set()
    for line in lines:
        checksum,name=line.split('  ',1)
        require(name in expected and name not in seen,'incorrect release inventory: '+str(directory))
        with (directory/name).open('rb') as stream:
            require(hashlib.file_digest(stream,'sha256').hexdigest()==checksum,'incorrect release checksum: '+name)
        seen.add(name)
    require(seen==expected,'incomplete per-tag inventory: '+str(directory))


def verify(args):
    root = args.registry
    index = read_json(root / 'clyth-repo-store.json')
    matrix = read_json(root / 'qualified-packages.json')
    require(index['schemaVersion'] == 1 and matrix['schemaVersion'] == 1, 'unsupported metadata schema')
    args.owner = index['githubOwner']
    require(re.fullmatch(r'[A-Za-z0-9-]+', args.owner), 'invalid GitHub owner')
    rows = {}
    for row in index['packages']:
        key = row['name'] + '@' + row['version']
        require(re.fullmatch(r'[a-z][a-z0-9_]*@[0-9]+\.[0-9]+\.[0-9]+', key), 'invalid identity: '+key)
        require(re.fullmatch(r'[a-zA-Z0-9_-][A-Za-z0-9._-]*', row['repositoryName']), 'invalid repository name')
        require(key not in rows, 'duplicate release: '+key)
        rows[key] = row
    require(matrix['packages'] == index['packages'] and matrix['supplementalArtifacts'] == index['supplementalArtifacts'],
            'qualification manifest differs from index')
    expected_files = set()
    notices_by_key = {}
    lock_members = {}
    sums = set()
    notice_rows=[]
    for key, row in rows.items():
        relative = Path('release-metadata') / row['name'] / (row['version']+'.json')
        expected_files.add(root/relative)
        require(read_json(root/relative) == row, 'release metadata differs: '+key)
        require(row['portableLock'] == 'locks/'+key+'.lock', 'lock location differs: '+key)
        lock = (root / row['portableLock']).read_bytes()
        require(digests(lock)[0] == row['lockSha256'], 'lock digest differs: '+key)
        lines = lock.decode().splitlines()
        require(lines and lines[0] in ('clythp-index-v1','clythp-index-v2') and len(lines)>1, 'invalid portable lock: '+key)
        installed = {}
        versions = {}
        for line in lines[1:]:
            identity, source, notices, deps = line.split('\t')
            require(identity in rows and identity not in installed, 'unknown or repeated lock member: '+identity)
            child = rows[identity]
            require((source,notices) == (child['sourceBlake2b256'],child['noticesBlake2b256']), 'stale lock member: '+identity)
            requested = [] if deps == '-' else deps.split(',')
            require(requested == child['dependencies'], 'lock has different requirements: '+identity)
            resolved = set()
            for spec in requested:
                name, requirement = spec.split('@')
                require(name in versions and matches(versions[name],requirement),'missing or incompatible locked dependency: '+spec)
                resolved.add(name+'@'+versions[name])
            name,version=identity.split('@')
            require(name not in versions,'multiple locked versions of '+name)
            versions[name]=version
            installed[identity] = resolved
        require(lines[-1].split('\t')[0] == key, 'unexpected lock root: '+key)
        reachable = {key}
        for identity, deps in reversed(installed.items()):
            if identity in reachable:
                reachable.update(deps)
        require(reachable == set(installed), 'extraneous lock member: '+key)
        lock_members[key]=installed
        payload = {}
        for field in ('source','notices'):
            data = release_asset(row,field,args,32*1024*1024)
            require(digests(data) == (row[field+'Sha256'],row[field+'Blake2b256']), 'wrong '+field+' bytes: '+key)
            payload[field] = data
        with zipfile.ZipFile(io.BytesIO(payload['source'])) as z:
            entries = z.infolist()
            require(len(entries) == len(set(z.namelist())), 'duplicate ZIP entry: '+key)
            for member in entries:
                p = PurePosixPath(member.filename)
                require(member.compress_type == zipfile.ZIP_STORED and not member.is_dir() and
                        not p.is_absolute() and '..' not in p.parts, 'invalid source member: '+member.filename)
            require(z.testzip() is None, 'bad ZIP CRC: '+key)
            meta = json.loads(z.read('package.json'))
            require(all(row[k] == meta[k] for k in ('name','version','dependencies','compiler','license','repository')),
                    'package declaration differs: '+key)
            members = {'package.json','sources.txt','LICENSE',*z.read('sources.txt').decode().splitlines(),*meta.get('resources',[])}
            require(members == set(z.namelist()), 'source and resource manifest differs: '+key)
            registry_components = json.loads(z.read('ExternalLicenses.json'))['components']
            if args.workspace:
                checkout = args.workspace / row['repositoryName']
                directory=checkout/'artifacts'/('v'+row['version'])
                sums.add(directory)
                authored=read_json(directory/'release.json')
                require(all(row[k]==v for k,v in authored.items()),'local release declaration differs: '+key)
                if read_json(checkout/'package.json')['version'] == row['version']:
                    for name in members:
                        original = z.read(name)
                        current = (checkout/name).read_bytes()
                        require(current == original or (Path(name).name.lower()=='readme.md' and current == original + b'\n\n### Upstream Acknowledgment & Maintenance Responsibility\n\nClyth gratefully acknowledges the original developers, maintainers, and contributors whose open-source implementations have contributed to the development of its compiler, standard library, and package ecosystem.\n\nWhere an upstream implementation has been ported, translated, or adapted into Clyth, the resulting implementation is independently developed and maintained by the Clyth project. These adaptations are not official upstream releases and do not imply endorsement, affiliation, or maintenance responsibility on the part of the original developers.\n\nBug reports, feature requests, performance concerns, and support requests specific to Clyth implementations should be directed to the respective Clyth repository rather than to the original upstream maintainers.\n\nAll applicable upstream copyrights, licensing terms, and implementation provenance are preserved and acknowledged.\n'), 'source checkout differs: '+key+'/'+name)
        components = json.loads(payload['notices'])['components']
        require([{'id':c['id'],'spdx':c['spdx']} for c in components] == row['noticeComponents'],
                'license summary differs: '+key)
        require(len({c['id'] for c in components}) == len(components), 'duplicate license ID: '+key)
        by_id = {c['id']:c for c in components}
        notices_by_key[key]=by_id
        require(key in by_id,'missing package authorship: '+key)
        for component in registry_components:
            require(by_id.get(component['id'])==component,'external license entry changed: '+key+'/'+component['id'])
        notice_rows.append({'package':key,'externalComponentIds':[c['id'] for c in registry_components],
                            'companionComponentIds':sorted(by_id)})
        for c in components:
            for original in c['licenseFiles']:
                require(digests(original['text'].encode())[0] == original['sha256'], 'wrong notice text: '+c['id'])
        print('OK', key)
    for key,deps in lock_members.items():
        combined=notices_by_key[key]
        for dep in deps:
            for identifier,record in notices_by_key[dep].items():
                require(combined.get(identifier)==record, 'missing or conflicting transitive notice: '+key+'/'+identifier)
    require(set((root/'release-metadata').rglob('*.json')) == expected_files, 'orphaned release metadata')
    require(set(p.name for p in (root/'locks').glob('*.lock')) == {key+'.lock' for key in rows},'orphaned lock')
    for row in index['supplementalArtifacts']:
        data = release_asset(row,'archive',args,256*1024*1024)
        require(digests(data) == (row['sha256'],row['blake2b256']), 'wrong supplement: '+row['archive'])
        print('OK',row['id']+'@'+row['version'])
        if args.workspace: sums.add(args.workspace/row['repositoryName']/'artifacts'/('v'+row['version']))
    pending = read_json(root/'pending-packages.json')
    require(not any(p['name']+'@'+p['version'] in rows for p in pending), 'completed package left in pending list')
    for directory in sorted(sums):
        verify_sums(directory)
    if args.receipt:
        args.receipt.write_text(json.dumps({'schemaVersion':1,'sourcePackages':len(rows),
            'supplements':len(index['supplementalArtifacts']),'completeTagInventories':len(sums),
            'distinctComponentIds':len({c for records in notices_by_key.values() for c in records}),
            'allTransitiveRowsMatchedFullRecords':True,'records':notice_rows},sort_keys=True,indent=2)+'\n')
    print('Verified', len(rows), 'source releases and',len(index['supplementalArtifacts']), 'supplemental assets')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--registry',type=Path,default=Path(__file__).resolve().parents[1])
    p.add_argument('--receipt',type=Path,help='write optional verification evidence')
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument('--remote',action='store_true',help='check published GitHub assets over authenticated HTTPS')
    group.add_argument('--workspace',type=Path,help='independent package source checkout directories, each with artifacts/vVERSION/')
    group.add_argument('--assets',type=Path,help='asset directory in the layout REPOSITORY/vVERSION/FILE')
    verify(p.parse_args())
