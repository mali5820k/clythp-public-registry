# SPDX-FileCopyrightText: 2026 Muhammad H. Ali (mali5820k)
# SPDX-License-Identifier: MIT
"""Exercise package admission errors and recovery using the installed native client."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
from urllib.parse import urlsplit


def exercise(cli, env, work, origin, metadata, resources, rows, locks, mirror):
    evidence = {}
    def run(*args):
        return subprocess.run([cli,*args],cwd=work,env=env,capture_output=True,text=True,timeout=60)

    def ok(*args):
        call=run(*args)
        if call.returncode: raise ValueError(call.stderr)
        return call.stdout

    def reject(label,expected,*args):
        call=run(*args)
        if call.returncode==0 or expected not in call.stderr:
            raise ValueError((label,'wanted '+expected,call.returncode,call.stderr))
        evidence[label]={'exit':call.returncode,'message':call.stderr.strip()}

    for label,key in [('missing package','absentpackage@1.0.0'),('missing version','digest@9.9.9')]:
        lock=work/(label+'.lock')
        reject(label,'unknown package','lock',key,'-o',lock)
        if lock.exists(): raise ValueError('failed resolution wrote a lock')
    catalog=work/'conflicting-catalog'
    for name,version,deps in [('leaf','1.0.0',[]),('leaf','2.0.0',[]),('left','1.0.0',['leaf@1.0.0']),
                              ('right','1.0.0',['leaf@2.0.0']),('root','1.0.0',['left@1.0.0','right@1.0.0'])]:
        package=work/('fixture-'+name+version)
        package.mkdir()
        (package/'package.json').write_text(json.dumps({'name':name,'version':version,'compiler':'1.0.0','license':'MIT',
                                                       'credits':['Clyth test fixture'],'dependencies':deps}))
        (package/'sources.txt').write_text('fixture.clyth\n')
        (package/'fixture.clyth').write_text('int32 fixture() { return 1; }\n')
        (package/'LICENSE').write_bytes((mirror/'LICENSE').read_bytes())
        ok('--registry',catalog,'publish',package)
    ok('--registry',catalog,'export','.')
    metadata['/unsatisfiable.json']=(catalog/'clyth-repo-store.json').read_bytes()
    conflict=work/'conflict.lock'
    reject('contradictory dependencies','conflicting versions','--registry',origin+'/unsatisfiable.json','lock','root@1.0.0','-o',conflict)
    if conflict.exists(): raise ValueError('conflicting resolution wrote a lock')
    dest=work/'transaction-check'
    prior=locks/'digest@0.1.0.lock'
    ok('sync',prior,'--dest',dest)
    selected=os.readlink(dest/'current')
    prior_objects=sorted(p.name for p in (dest/'releases').iterdir())

    def intact(label):
        ok('verify',prior,'--dest',dest)
        if os.readlink(dest/'current')!=selected or sorted(p.name for p in (dest/'releases').iterdir())!=prior_objects or list(dest.glob('.stage-*')):
            raise ValueError('failed admission changed the visible installation')
        evidence[label]['priorInstallationReverified']=True

    web=rows['web@0.1.0']
    web_lock=locks/'web@0.1.0.lock'
    def key(field):
        return '/objects/'+web[field+'Blake2b256']+'?local-test=temporary'
    notice_path=key('notices')
    original=resources[notice_path]
    resources[notice_path]=original+b'\n'
    try:
        reject('license companion digest mismatch','integrity verification','sync',web_lock,'--dest',dest)
        intact('license companion digest mismatch')
    finally:
        resources[notice_path]=original
    archive_path=key('source')
    original=resources[archive_path]
    # A truncated ordinary ZIP with an honest digest distinguishes archive admission
    # from transport-integrity errors. The earlier dependency may already be staged.
    truncated=original[:-1]
    resources[archive_path]=truncated
    bad=work/'incomplete-archive.lock'
    lines=web_lock.read_text().splitlines()
    fields=lines[-1].split('\t')
    fields[1]=hashlib.blake2b(truncated,digest_size=32).hexdigest()
    lines[-1]='\t'.join(fields)
    bad.write_text('\n'.join(lines)+'\n')
    try:
        reject('truncated source ZIP with matching digest','invalid package directory','sync',bad,'--dest',dest)
        intact('truncated source ZIP with matching digest')
    finally:
        resources[archive_path]=original
    # Verify the publisher deduplicates equivalent records, and rejects distinct
    # third-party records that accidentally use the same component ID.
    direct=work/'fixture-leaf1.0.0'
    pkg_notice=json.loads((mirror/'releases/digest/0.1.0/digest-0.1.0.licenses.json').read_bytes())
    upstream=next(r for r in pkg_notice['components'] if r['id']=='monocypher-blake2b')
    sidecar=direct/'fixture.clyth.licenses.json'
    sidecar.write_text(json.dumps({'schemaVersion':1,'components':[upstream,upstream]}))
    dupe=work/'duplicates'
    ok('--registry',dupe,'publish',direct)
    ok('--registry',dupe,'export','.')
    released=json.loads((dupe/'clyth-repo-store.json').read_bytes())['packages'][0]
    identifiers=[r['id'] for r in json.loads((dupe/released['notices']).read_bytes())['components']]
    if identifiers.count(upstream['id'])!=1:
        raise ValueError('equivalent duplicate notices retained twice')
    origin_index=(dupe/'index').read_bytes()
    different=dict(upstream,credits=['Distinct fixture attribution'])
    sidecar.write_text(json.dumps({'schemaVersion':1,'components':[upstream,different]}))
    reject('nonidentical component records','inconsistent license records','--registry',dupe,'publish',direct)
    if (dupe/'index').read_bytes()!=origin_index:raise ValueError('failed notice publication changed existing registry')
    evidence['identical component records']={'instancesInNotice':1,'component':upstream['id']}
    return evidence
