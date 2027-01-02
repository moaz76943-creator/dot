import hashlib
import json
import unittest
from evidence_packet import canonical,pack,unpack,MAX_BYTES

class PacketTests(unittest.TestCase):
    def test_nested_types_order_mixed_groups(self):
        rows=[{"status":"FAIL","reason":["bad"],"x":True,"nested":{"a":1}},
              {"status":"HOLD","reason":None,"x":1,"nested":{"a":1.0}},
              {"status":"PASS","extra":"نص عربي"},
              {"status":"FAIL","reason":["bad"],"x":False,"nested":{"a":-0.0}}]
        src=canonical(rows)
        self.assertEqual(unpack(pack(src),hashlib.sha256(src).hexdigest()),src)
        self.assertEqual(pack(src),pack(src))
    def test_semantic_canonical_not_raw_spacing(self):
        self.assertEqual(unpack(pack(b'[ { "b":1, "a":2 } ]')),b'[{"a":2,"b":1}]')
    def test_null_missing_distinct(self):
        src=canonical([{"x":None},{"y":1},{"x":None,"y":1}])
        self.assertEqual(unpack(pack(src)),src)
    def test_dictionary_repeated_hash_fail_reasons(self):
        src=canonical([{"id":i,"status":"HOLD","reason":{"code":"BLOCKED","evidence":"a"*64}} for i in range(100)])
        compressed=pack(src);self.assertLess(len(compressed),len(src))
        self.assertEqual(unpack(compressed),src)
    def test_bad_sources(self):
        for blob in [b'[]',b'{}',b'[{}]',b'[1]',b'[{"x":NaN}]',b'[{"x":1e999}]',
                     b'[{"x":1,"x":2}]',b'[{"x":{"a":1,"a":2}}]',b'[{"x":1.0e999}]',b'[{"x":"\\ud800"}]',
                     b'[{"x":9007199254740992}]',b'\xff',b'[{"x":1}] trailing']:
            with self.subTest(blob=blob),self.assertRaises(ValueError):pack(blob)
    def test_numeric_precision_collapse_rejected(self):
        for blob in [b'[{"x":1e-999}]',b'[{"x":0.10000000000000001}]',b'[{"x":1.234567890123456789}]']:
            with self.assertRaisesRegex(ValueError,"ambiguous numeric precision"):pack(blob)
        src=b'[{"x":-0.0,"y":0.1}]'
        self.assertEqual(unpack(pack(src)),src)
    def test_depth_bound(self):
        with self.assertRaises(ValueError):pack(b'[{"x":'+b'['*100+b'0'+b']'*100+b'}]')
    def test_input_type_and_size(self):
        for x in ['[{"x":0}]',bytearray(b'[{"x":0}]'),b'x'*(MAX_BYTES+1)]:
            with self.assertRaises(ValueError):pack(x)
    def packet(self):
        return json.loads(pack(canonical([{"x":"a"*40,"status":"HOLD"},{"x":"a"*40,"status":"HOLD"},{"z":1}])))
    def test_corrupted_digest(self):
        p=self.packet();p["source_sha256"]="f"*64
        with self.assertRaises(ValueError):unpack(canonical(p))
    def test_external_digest_mismatch(self):
        with self.assertRaises(ValueError):unpack(canonical(self.packet()),"a"*64)
    def test_duplicate_key_packet(self):
        with self.assertRaises(ValueError):unpack(b'{"count":1,"count":2}')
    def test_wrong_order_and_boolean_ids(self):
        for order in [[0,1,1],[False,0,1],[9,0,1]]:
            p=self.packet();p["order"]=order
            with self.assertRaises(ValueError):unpack(canonical(p))
    def test_wrong_count(self):
        p=self.packet();p["count"]=99
        with self.assertRaises(ValueError):unpack(canonical(p))
    def test_unknown_column_schema_and_forged_reason(self):
        p=self.packet();p["groups"][0]["columns"][0]={"values":["PASS","PASS"]}
        with self.assertRaises(ValueError):unpack(canonical(p))
        p=self.packet();p["groups"][0]["columns"][0]["extra"]=1
        with self.assertRaises(ValueError):unpack(canonical(p))
    def test_duplicate_dict_entries_and_unused(self):
        for dictionary,ids in [(["a","a"],[0,1]),(["a","b"],[0,0]),(["a"],[True,0])]:
            p=self.packet();p["groups"][0]["columns"][0]={"dictionary":dictionary,"ids":ids}
            with self.assertRaises(ValueError):unpack(canonical(p))
    def test_noncanonical_packet_whitespace(self):
        with self.assertRaises(ValueError):unpack(json.dumps(self.packet()).encode())
    def test_expansion_bomb(self):
        # Small compressed packet claims 10k repeated long values. Reject before materializing.
        p={"schema":"dot-evidence-packet-v1","count":10_000,"source_sha256":"a"*64,
           "groups":[{"keys":["x"],"count":10_000,"columns":[{"dictionary":["a"*1000],"ids":[0]*10_000}]}],"order":[0]*10_000}
        with self.assertRaisesRegex(ValueError,"reconstructed bytes"):unpack(canonical(p))
    def test_forged_status_preserving_old_digest(self):
        p=self.packet()
        p["groups"][0]["columns"][0]={"values":["PASS","PASS"]}
        with self.assertRaises(ValueError):unpack(canonical(p))
if __name__=="__main__":unittest.main()
