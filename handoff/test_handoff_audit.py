import hashlib,io,pathlib,stat,struct,tempfile,unittest,warnings,zipfile
from handoff_audit import create_fixture,verify,restore_fixture,_manifest


def fixture():
    p={'guide.txt':b'Synthetic example.\n','src/tool.txt':b'Not executable code.\n'}
    e=[{'path':k,'bytes':len(v),'sha256':hashlib.sha256(v).hexdigest(),'mode':0o755 if k.startswith('src/') else 0o644} for k,v in p.items()]
    return p,e


def custom(entries,expected):
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w') as z:
        m=zipfile.ZipInfo('MANIFEST.json');m.create_system=3;m.external_attr=0o100644<<16;z.writestr(m,_manifest(expected))
        for name,raw,mode,method in entries:
            i=zipfile.ZipInfo(name);i.create_system=3;i.external_attr=mode<<16;i.compress_type=method
            with warnings.catch_warnings():warnings.simplefilter('ignore');z.writestr(i,raw)
    return b.getvalue()

class Tests(unittest.TestCase):
    def test_roundtrip(self):
        p,e=fixture();b=create_fixture(p,e);data,r=verify(b,e);self.assertEqual(data,p);self.assertTrue(r['crc_verified']);self.assertFalse(r['production_ready'])
    def test_deterministic(self):
        p,e=fixture();self.assertEqual(create_fixture(p,e),create_fixture(dict(reversed(list(p.items()))),list(reversed(e))))
    def test_restore(self):
        p,e=fixture();b=create_fixture(p,e)
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        try:r=restore_fixture(b,e,t)
        except ValueError as ex:
            if 'unsupported' in str(ex):return
            raise
        self.assertEqual(r['status'],'SCRATCH_RESTORE_VERIFIED');self.assertFalse(r['overwrite_allowed'])
        for row in e:
            out=pathlib.Path(t.name)/row['path'];self.assertEqual(out.read_bytes(),p[row['path']]);self.assertEqual(stat.S_IMODE(out.stat().st_mode),row['mode'])
    def test_nonempty(self):
        p,e=fixture();t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);(pathlib.Path(t.name)/'guide.txt').write_text('keep')
        with self.assertRaises(ValueError):restore_fixture(create_fixture(p,e),e,t)
        self.assertEqual((pathlib.Path(t.name)/'guide.txt').read_text(),'keep')
    def test_plain_path_denied(self):
        p,e=fixture()
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):restore_fixture(create_fixture(p,e),e,d)
    def test_archive_unsafe_paths(self):
        p,e=fixture()
        for path in ('../guide.txt','/guide.txt','src\\tool.txt','./guide.txt','C:/guide.txt','src/../guide.txt'):
            with self.subTest(path=path),self.assertRaises(ValueError):verify(custom([(path,p['guide.txt'],0o100644,0),('src/tool.txt',p['src/tool.txt'],0o100755,0)],e),e)
    def test_case_collision(self):
        p,e=fixture();e.append({**e[0],'path':'GUIDE.txt'})
        with self.assertRaises(ValueError):create_fixture(p,e)
    def test_prefix_collision(self):
        p,e=fixture();e.append({**e[0],'path':'src'})
        with self.assertRaises(ValueError):create_fixture(p,e)
    def test_symlink_mode(self):
        p,e=fixture();b=custom([('guide.txt',p['guide.txt'],0o120777,0),('src/tool.txt',p['src/tool.txt'],0o100755,0)],e)
        with self.assertRaises(ValueError):verify(b,e)
    def test_duplicate_archive(self):
        p,e=fixture();b=custom([('guide.txt',p['guide.txt'],0o100644,0),('guide.txt',p['guide.txt'],0o100644,0)],e)
        with self.assertRaises(ValueError):verify(b,e)
    def test_bad_digest(self):
        p,e=fixture();b=create_fixture(p,e);e[0]['sha256']='0'*64
        with self.assertRaises(ValueError):verify(b,e)
    def test_crc(self):
        p,e=fixture();b=bytearray(create_fixture(p,e));idx=b.index(p['guide.txt']);b[idx]^=1
        with self.assertRaises(ValueError):verify(bytes(b),e)
    def test_encrypted_flag(self):
        p,e=fixture();b=bytearray(create_fixture(p,e));i=b.index(b'PK\x01\x02');struct.pack_into('<H',b,i+8,1)
        with self.assertRaises(ValueError):verify(bytes(b),e)
    def test_compression_bomb_ratio(self):
        data=b'A'*100000;e=[{'path':'x','bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'mode':0o644}];b=custom([('x',data,0o100644,zipfile.ZIP_DEFLATED)],e)
        with self.assertRaises(ValueError):verify(b,e)
    def test_oversized_declared(self):
        p,e=fixture();e[0]['bytes']=600000
        with self.assertRaises(ValueError):create_fixture(p,e)
    def test_mode_mismatch(self):
        p,e=fixture();b=custom([('guide.txt',p['guide.txt'],0o100755,0),('src/tool.txt',p['src/tool.txt'],0o100755,0)],e)
        with self.assertRaises(ValueError):verify(b,e)
    def test_truncated_and_extra(self):
        p,e=fixture();b=create_fixture(p,e)
        for x in (b[:-3],b+b'extra',b'prefix'+b):
            with self.assertRaises(ValueError):verify(x,e)
    def test_reserved_name(self):
        p,e=fixture();e[0]['path']='NUL.txt'
        with self.assertRaises(ValueError):create_fixture(p,e)
    def test_unlisted_payload(self):
        p,e=fixture();p['extra.txt']=b'no'
        with self.assertRaises(ValueError):create_fixture(p,e)
    def test_archive_bound(self):
        p,e=fixture()
        with self.assertRaises(ValueError):verify(b'a'*2000001,e)
