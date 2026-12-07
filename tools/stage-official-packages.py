#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Muhammad H. Ali (mali5820k)
# SPDX-License-Identifier: MIT
"""Regenerate reviewed package repositories, hosted metadata and an offline mirror from local sources."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit


def load(path):
    return json.loads(path.read_bytes())


def put(path, obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False)+'\n')


def hashfile(path, alg='sha256'):
    digest = hashlib.sha256() if alg == 'sha256' else hashlib.blake2b(digest_size=32)
    with path.open('rb') as stream:
        while chunk := stream.read(1024*1024):
            digest.update(chunk)
    return digest.hexdigest()


def require(condition, problem):
    if not condition:
        raise ValueError(problem)


def write_sums(directory, *, recursive=False):
    files = directory.rglob('*') if recursive else directory.iterdir()
    files = sorted(p for p in files if p.is_file() and p != directory/'SHA256SUMS')
    (directory/'SHA256SUMS').write_text(''.join(hashfile(p)+'  '+p.relative_to(directory).as_posix()+'\n' for p in files))


def run(argv, work):
    env = {'HOME':str(work/'home'),'PATH':os.defpath,'LC_ALL':'C','TMPDIR':str(work)}
    return subprocess.run(argv,cwd=work,env=env,capture_output=True,text=True,check=True)


def prepare(options, work, mirror):
    registry=options.registry.resolve()
    workspace=options.workspace.resolve()
    cli=options.cli.resolve(strict=True)
    (work/'home').mkdir()
    (mirror/'locks').mkdir(parents=True)
    index = load(registry/'clyth-repo-store.json')
    settings=load(registry/'qualified-packages.json')
    previous = {row['name']+'@'+row['version']:row for row in index['packages']}
    # These per-release records retain maintainer-reviewed policy and provenance fields.
    # To register a new version, add its record before running this command.
    declared = [(p,load(p)) for p in sorted((registry/'release-metadata').glob('*/*.json'))]
    rows = []
    packs={}
    seen=set()
    for path, policy in declared:
        name,version=policy['name'],policy['version']
        key=name+'@'+version
        require(path==registry/'release-metadata'/name/(version+'.json') and key not in seen,'invalid registration '+key)
        seen.add(key)
        repository=workspace/policy['repositoryName']
        require(repository.resolve().parent==workspace and repository.name==policy['repositoryName'],'invalid checkout name')
        tag='v'+version
        location=repository/'artifacts'/tag
        manifest=load(repository/'package.json')
        if manifest['name']==name and manifest['version']==version:
            # Build in an isolated catalog and reproduce it in an independent second catalog.
            generated=work/'build'/key
            repeated=work/'repeat'/key
            for dest in (generated,repeated):
                run([sys.executable,'-B',repository/'build-release.py','--cli',cli,'--out',dest],work)
            for original in generated.iterdir():
                require(original.read_bytes()==(repeated/original.name).read_bytes(),'rebuild differed: '+key+'/'+original.name)
            authored=load(generated/'release.json')
            location.mkdir(exist_ok=True,parents=True)
            for artifact in generated.iterdir():
                if artifact.name=='SHA256SUMS':
                    continue
                existing=location/artifact.name
                if existing.exists() and existing.read_bytes()!=artifact.read_bytes() and not options.initial_publication:
                    raise ValueError('sealed release differs: '+key+'/'+artifact.name+'; create a new version')
                shutil.copyfile(artifact, existing)
            packs[key]=repository
        else:
            # Sealed older versions get their own release assets. clythp's catalog below is
            # reconstructed from those assets as well as from newly built local packages.
            authored=load(location/'release.json')
        require(authored['name']==name and authored['version']==version,'release identity differs: '+key)
        row=dict(policy)
        row.update(authored)
        require(row['repository']=='https://github.com/'+index['githubOwner']+'/'+row['repositoryName'],
                'unexpected repository URL: '+key)
        for field in ('source','notices'):
            filename=urlsplit(row[field]).path.rsplit('/',1)[-1]
            asset=location/filename
            require(hashfile(asset)==row[field+'Sha256'] and hashfile(asset,'blake2b')==row[field+'Blake2b256'],'incorrect release digest: '+key)
            target=mirror/'releases'/name/version/filename
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(asset,target)
            objects=mirror/'objects'
            objects.mkdir(exist_ok=True)
            shutil.copyfile(asset,objects/row[field+'Blake2b256'])
        rows.append(row)
        write_sums(location)
    require(set(previous)<=seen,'omitted an existing registered package')
    rows.sort(key=lambda r:(r['name'],tuple(map(int,r['version'].split('.')))))
    ranges=any('@^' in dep or '@~' in dep for row in rows for dep in row['dependencies'])
    releases='clythp-index-v2\n' if ranges else 'clythp-index-v1\n'
    for row in rows:
        key=row['name']+'@'+row['version']
        releases+='\t'.join([key,row['sourceBlake2b256'],row['noticesBlake2b256'],','.join(row['dependencies']) or '-'])+'\n'
    (mirror/'index').write_text(releases)
    for row in rows:
        key=row['name']+'@'+row['version']
        row['portableLock']='locks/'+key+'.lock'
        lock=mirror/row['portableLock']
        run([cli,'--registry',mirror,'lock',key,'-o',lock],work)
        lock.chmod(0o644)
        row['lockSha256']=hashfile(lock)
        (registry/'locks').mkdir(exist_ok=True)
        shutil.copyfile(lock,registry/row['portableLock'])
        if key in packs: shutil.copyfile(lock,packs[key]/'release.lock')
        put(registry/'release-metadata'/row['name']/(row['version']+'.json'),row)
    index['packages']=rows
    hosted=[];local=[]
    for item in index['supplementalArtifacts']:
        row=dict(item)
        name=urlsplit(row['archive']).path.rsplit('/',1)[-1]
        release=workspace/row['repositoryName']/'artifacts'/('v'+row['version'])
        src=release/name
        # Supplemental native binaries have an independent qualification boundary.
        # New bytes require a reviewed hash from their maintainer.
        require(hashfile(src)==row['sha256'],'supplement differs from its qualified SHA-256: '+name)
        row['blake2b256']=hashfile(src,'blake2b')
        hosted.append(row)
        relative='supplements/'+name
        (mirror/'supplements').mkdir(exist_ok=True)
        shutil.copyfile(src,mirror/relative)
        local.append(dict(row,archive=relative))
        write_sums(release)
    index['supplementalArtifacts']=hosted
    put(registry/'clyth-repo-store.json',index)
    settings.update(packages=rows,supplementalArtifacts=hosted)
    put(registry/'qualified-packages.json',settings)
    pending=registry/'pending-packages.json'
    if pending.is_file():
        put(pending,[r for r in load(pending) if r['name']+'@'+r['version'] not in seen])
    offline=[]
    for row in rows:
        loc=dict(row)
        for field in ('source','notices'):
            loc[field]='releases/'+row['name']+'/'+row['version']+'/'+row[field].rsplit('/',1)[-1]
        offline.append(loc)
        put(mirror/'releases'/row['name']/row['version']/'release.json',loc)
    put(mirror/'clyth-repo-store.json',dict(index,packages=offline,supplementalArtifacts=local))
    put(mirror/'qualified-packages.json',dict(settings,packages=offline,supplementalArtifacts=local))
    shutil.copyfile(registry/'LICENSE',mirror/'LICENSE')
    if (registry/'OFFLINE.md').exists(): shutil.copyfile(registry/'OFFLINE.md',mirror/'README.md')
    write_sums(mirror,recursive=True)
    run([sys.executable,'-B',registry/'tools/verify-registry.py','--workspace',workspace],work)
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--initial-publication',action='store_true',help='replace local draft bytes at an initial unpublished tag; never use on published releases')
    parser.add_argument('--registry',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--workspace',type=Path,required=True,help='sibling package repositories including artifacts/vVERSION')
    parser.add_argument('--cli',type=Path,required=True,help='installed production clythp')
    parser.add_argument('--mirror',type=Path,required=True,help='new directory for the standalone offline mirror')
    a=parser.parse_args()
    mirror=a.mirror.resolve()
    if mirror.exists():parser.error('choose a new destination for --mirror')
    mirror.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=mirror.parent) as td:
        work=Path(td)
        try:
            staging=work/'mirror'
            rows=prepare(a,work,staging)
            staging.rename(mirror)
        except subprocess.CalledProcessError as error:
            print(error.stderr,file=sys.stderr)
            raise
    print('Reproduced and verified',len(rows),'source releases. Offline store:',mirror)


if __name__=='__main__':
    main()
