"""Pure synthetic tests: never retrieve assets, import external loaders, or render."""
import json,struct,unittest,zlib
from inspect_data import parse,png,metadata
from inspect_tevy_metadata import check_meta

def fixture(d,raw=b"\0"*4):
    s=json.dumps(d,separators=(",",":")).encode();s+=b" "*((-len(s))%4)
    return struct.pack("<4sII",b"glTF",2,28+len(s)+len(raw))+struct.pack("<I4s",len(s),b"JSON")+s+struct.pack("<I4s",len(raw),b"BIN\0")+raw

class DataGate(unittest.TestCase):
    def test_good_header(self):
        d,r=parse(fixture({"asset":{"version":"2.0"},"buffers":[{"byteLength":4}]}))
        self.assertEqual(bytes(r),b"\0"*4)
    def test_bad_magic_or_length(self):
        b=fixture({"asset":{"version":"2.0"},"buffers":[{"byteLength":4}]})
        for bad in (b"BAD!"+b[4:],b[:-1],b+b"\0"):
            with self.assertRaises(ValueError):parse(bad)
    def test_uri_rejected(self):
        for fn in (metadata,check_meta):
            for key in ("uri","URI","url"):
                with self.assertRaises(ValueError):fn({"nested":[{key:"file:///secret"}]})
    def test_compressed_extension_not_old_parser(self):
        with self.assertRaises(ValueError):parse(fixture({"asset":{"version":"2.0"},"buffers":[{"byteLength":4}],"extensionsRequired":["EXT_meshopt_compression"]}))
        with self.assertRaises(ValueError):check_meta({"extensions":{"unknown_plugin":{}}})
    def test_bad_png_crc(self):
        def chunk(k,p):return struct.pack(">I",len(p))+k+p+struct.pack(">I",zlib.crc32(k+p)&0xffffffff)
        b=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">2I5B",1,1,8,2,0,0,0))+chunk(b"IEND",b"")
        self.assertEqual(png(b),[1,1])
        with self.assertRaises(ValueError):png(b[:-1]+bytes([b[-1]^1]))
if __name__=="__main__":unittest.main()
