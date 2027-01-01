"""Verify exact inert upstream bytes against independent SHA-256 and Git blob IDs."""
import hashlib,json,pathlib,sys
BASE=pathlib.Path(__file__).resolve().parent
ALLOWED={'MIT','Apache-2.0'}
def verify(root,groups,folder,tool_name_key,entry_key,path_key):
    errors=[];seen=set();total=0
    for tool in groups:
        name=tool[tool_name_key];base=root/folder/name
        if tool['license'] not in ALLOWED:errors.append(f'unsupported license: {name}')
        for row in tool[entry_key]:
            rel=pathlib.PurePosixPath(row[path_key])
            if rel.is_absolute() or '..' in rel.parts or not rel.parts:
                errors.append(f'unsafe path: {name}');continue
            key=(name,str(rel))
            if key in seen:errors.append(f'duplicate: {name}/{rel}');continue
            seen.add(key);p=base/pathlib.Path(*rel.parts)
            if not p.is_file() or p.is_symlink() or any(x.is_symlink() for x in [base,*p.parents] if x==base or base in x.parents):
                errors.append(f'missing or symlink: {name}/{rel}');continue
            b=p.read_bytes();total+=len(b);blob=hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
            if len(b)!=row['bytes'] or hashlib.sha256(b).hexdigest()!=row['sha256'] or blob!=row['git_blob']:
                errors.append(f'byte mismatch: {name}/{rel}')
        declared=set(str(pathlib.PurePosixPath(x[path_key])) for x in tool[entry_key])
        actual={p.relative_to(base).as_posix() for p in base.rglob('*') if p.is_file() or p.is_symlink()}
        if actual!=declared:errors.append(f'extra/missing tree entry: {name}')
    return {'pass':not errors,'declared_files':len(seen),'bytes':total,'errors':errors}
def run(root=BASE):
    r=json.loads((root/'MANIFEST.json').read_text());c=json.loads((root/'code/CODE-MANIFEST.json').read_text())
    refs=verify(root,r['repos'],'references','tool','references','file')
    code=verify(root,c['tools'],'code','name','files','path')
    return {'pass':refs['pass'] and code['pass'],'references':refs,'source_code':code,'scope':'byte integrity only. No execution, installation, compatibility, quality or performance approval.'}
if __name__=='__main__':
    result=run();print(json.dumps(result,indent=2));sys.exit(0 if result['pass'] else 1)
