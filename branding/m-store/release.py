#!/usr/bin/env python3
"""Package the exact official Store release with its approved launcher only."""
import copy, gzip, hashlib, io, json, pathlib, re, struct, sys, tarfile
from urllib.parse import quote, urlsplit

ROOT=pathlib.Path(__file__).resolve().parents[2]
OLD='0.9.62'
NEW='0.9.64'
ID='robertn_store'
UPSTREAM='robertnisipeanu/mgu-store'
FORK='nunovelasco-creator/MGU-Manager'
OLD_SHA='ca106cfdaf5be4ab71c462ac7831832c39456ff55b1b1b9bf0995f603e5734af'
ICON_SHA='df98f7da684ac796bcbfea0f0b7f1a6767e8483d40ca73f730c3ec65c43900bd'
OLD_TREE=ID+'@'+OLD
NEW_TREE=ID+'@'+NEW
ICON_REL='rhmiData/variantGroups/Common/images/store_icon.png'
ICON=OLD_TREE+'/'+ICON_REL
BASE='https://github.com/'+UPSTREAM+'/releases/download/'
DEST='https://github.com/'+FORK+'/releases/download/'
# Exact official, immutable native tool releases reviewed on 2026-12-18.
TOOLS = {
    'mgu-updater': ('0.8.89', '6f0fbe822fa9268aa7659d5ee4d0049b3647705eb69a1c4207b0f2becf94365c', 4386224),
    'mgu-render': ('0.8.0', '6991e68ade5d35a2b42f0959f766a5d91fe8674e2c8f1ca76918d78a5f3da610', 198945),
    'mgu-uplink': ('0.7.31', '551149f74f6424534d414d5c831bfd32892616064f651b7ba28e597c0d0a8aa4', 3569660),
}
def digest(data): return hashlib.sha256(data).hexdigest()
def members(data):
    result={}
    with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as archive:
        for m in archive:
            p=pathlib.PurePosixPath(m.name)
            assert m.isfile() and not p.is_absolute() and '..' not in p.parts and m.name not in result,m.name
            result[m.name]=(copy.copy(m),archive.extractfile(m).read())
    return result
def patch_version(data,name):
    before=json.loads(data)
    obj=before['application'] if name==OLD_TREE+'/rhmiData/application.json' else before
    assert obj.get('version')==OLD and obj.get('name',obj.get('id'))==ID,name
    pattern=rb'("version"\s*:\s*")'+re.escape(OLD.encode())+rb'(")'
    after,n=re.subn(pattern,lambda m:m.group(1)+NEW.encode()+m.group(2),data,count=1)
    assert n==1,name
    obj['version']=NEW
    if name=='mgu-app.json':
        assert before['tree']==OLD_TREE
        before['tree']=NEW_TREE
        after,n=re.subn(rb'("tree"\s*:\s*")'+re.escape(OLD_TREE.encode())+rb'(")',lambda m:m.group(1)+NEW_TREE.encode()+m.group(2),after,count=1)
        assert n==1
    assert json.loads(after)==before,name
    return after
def normalize(entry):
    e=copy.deepcopy(entry)
    if e.get('icon') and not e['icon'].startswith('https://'):
        assert re.fullmatch(r'[A-Za-z0-9._-]+',e['icon'])
        e['icon']=BASE+'catalog/'+quote(e['icon'],safe='')
    if 'artifact' in e:
        u=e['artifact']['url']
        assert u.startswith(BASE),u
    return e
def main():
    upstream,oldpath,out=map(pathlib.Path,sys.argv[1:])
    out.mkdir(exist_ok=True)
    catalog=json.loads(upstream.read_text())
    assert catalog['schema'] in (1,2)
    entries=catalog['components']
    assert len({c['id'] for c in entries})==len(entries)
    official=next(c for c in entries if c['id']==ID)
    assert official['version']==OLD and official.get('highest',OLD)==OLD, 'Official version advanced; qualify a fresh fork release first.'
    assert official['artifact']['sha256']==OLD_SHA and official['build']=='unit'
    assert official['requires']=={'mgu-deploy':'0.8.38','mgu-updater':'0.8.88','mgu-render':'0.3.1'}
    # Reuse the published original tool bytes, not a local rebuild or latest alias.
    for cid,(ver,sha,size) in TOOLS.items():
        entry=next(c for c in entries if c['id']==cid)
        art=entry['artifact']
        name=cid+'@'+ver+'.tgz'
        assert (entry['version'],entry['kind'],art['name'],art['sha256'],art['size'])==(ver,'tool',name,sha,size),cid
        assert art['url'].startswith(BASE) and urlsplit(art['url']).path.replace('%40','@').endswith('/'+name),cid
        data=(oldpath.parent/name).read_bytes()
        assert len(data)==size and digest(data)==sha,cid
        with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as archive:
            spec=json.load(archive.extractfile('component.json'))
            assert (spec['id'],spec['kind'],spec['version'])==(cid,'tool',ver),cid
            # The official published catalog and the packed manifest may express
            # different minima. Preserve both unchanged and validate every minimum
            # from the exact source, archive and published catalog against the full feed.
            expected={
                'mgu-updater': {'mgu-deploy':'0.8.42','mgu-python':'1.0.2'},
                'mgu-render': {'mgu-deploy':'0.6.9'},
                'mgu-uplink': {'mgu-updater':'0.8.84'},
            }[cid]
            selected={c['id']:c['version'] for c in entries}
            for req in (expected,spec.get('requires',{}),entry.get('requires',{})):
                assert isinstance(req,dict), (cid,req)
                for dep,minimum in req.items():
                    assert dep in selected and tuple(map(int,selected[dep].split('.'))) >= tuple(map(int,minimum.split('.'))),(cid,dep,minimum,selected.get(dep))
            print('Verified exact tool and dependency minima:',cid,spec.get('requires',{}),entry.get('requires',{}))
    oldbytes=oldpath.read_bytes()
    assert len(oldbytes)==official['artifact']['size'] and digest(oldbytes)==OLD_SHA
    icon=(ROOT/'apps/robertn_store/package'/ICON_REL).read_bytes()
    assert digest(icon)==ICON_SHA and len(icon)<=128*1024
    assert icon[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',icon[16:24])==(140,140) and icon[25]==6
    before=members(oldbytes)
    # A source package may omit the lockfile; the on-unit linker generates it.
    required={'mgu-app.json',OLD_TREE+'/package.json',OLD_TREE+'/rhmiData/application.json',ICON}
    assert required<=set(before),('Required archive members missing',sorted(required-set(before)),sorted(before))
    allowed=required|({OLD_TREE+'/npm-shrinkwrap.json'} & set(before))
    print('Versioned and icon members:',sorted(allowed))
    assert not any('/node_modules/oap-sdk/' in x for x in before)
    expected=copy.deepcopy(before)
    for name in allowed:
        m,data=expected[name]
        expected[name]=(m,icon if name==ICON else patch_version(data,name))
    artifact=out/(ID+'@'+NEW+'.tgz')
    with artifact.open('wb') as f:
        with gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g:
            with tarfile.open(fileobj=g,mode='w',format=tarfile.PAX_FORMAT) as t:
                for name,(m,data) in expected.items():
                    m=copy.copy(m)
                    if name.startswith(OLD_TREE+'/'): m.name=NEW_TREE+name[len(OLD_TREE):]
                    m.size=len(data)
                    t.addfile(m,io.BytesIO(data))
    newbytes=artifact.read_bytes()
    actual=members(newbytes)
    assert not any(name.startswith(OLD_TREE+'/') for name in actual)
    after={(OLD_TREE+name[len(NEW_TREE):] if name.startswith(NEW_TREE+'/') else name): pair for name,pair in actual.items()}
    assert set(before)==set(after)
    assert {k for k in after if after[k][1]!=before[k][1]}==allowed
    for name,(m,data) in after.items():
        assert data==expected[name][1] and m.mode==before[name][0].mode
    # The original source modules, assets, permissions, UUIDs and UI are unchanged.
    stage=out/'source-check'
    for name,(_,data) in actual.items():
        p=stage/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    result=copy.deepcopy(catalog)
    result['components']=[normalize(c) for c in entries]
    if 'offers' in result: result['offers']=[normalize(c) for c in catalog['offers']]
    custom=next(c for c in result['components'] if c['id']==ID)
    custom.update(version=NEW,highest=NEW,artifact={'name':artifact.name,'size':len(newbytes),'sha256':digest(newbytes),'url':DEST+quote(ID+'@'+NEW,safe='')+'/'+quote(artifact.name,safe='')},icon=DEST+'catalog/robertn_store.png',iconSha256=ICON_SHA)
    assert [c for c in result['components'] if c['id']!=ID]==[normalize(c) for c in entries if c['id']!=ID]
    (out/'robertn_store.png').write_bytes(icon)
    (out/'catalog.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    (out/'qualification.json').write_text(json.dumps({'officialPackageSha256':OLD_SHA,'packageSha256':digest(newbytes),'iconSha256':ICON_SHA,'changedMembers':sorted(allowed),'unchangedMembers':len(before)-len(allowed),'verifiedOriginalTools':{cid:{'version':ver,'sha256':sha,'size':size} for cid,(ver,sha,size) in TOOLS.items()},'forwardedOriginalComponents':len(entries)-1,'physicalMigrationValidated':False},indent=2)+'\n')
    print('PASS: exact official release preserved except approved PNG and version metadata.')
if __name__=='__main__': main()
