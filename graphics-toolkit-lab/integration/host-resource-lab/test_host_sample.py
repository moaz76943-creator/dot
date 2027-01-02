import unittest
from host_sample import parse_cpu_max,parse_cpuset,cap_cpu,cap_memory,cgroup_chain,MIB

def cpu(q,c):return {"quota":q,"cpuset":c}
def mem(max_,high,current):return {"max":max_,"high":high,"current":current}

class HostTests(unittest.TestCase):
    def test_cpu_quota_floor(self):
        self.assertEqual(parse_cpu_max("250000 100000"),2)
        self.assertEqual(parse_cpu_max("50000 100000"),0)
        self.assertIsNone(parse_cpu_max("max 100000"))
    def test_nested_cpu_and_affinity(self):
        q=cap_cpu([cpu("300000 100000","0-5"),cpu("150000 100000","2-7")],{1,2,3,8})
        self.assertEqual(q["slots"],1);self.assertEqual(q["effective_intersection"],2)
    def test_disjoint_affinity_zero(self):
        self.assertEqual(cap_cpu([cpu("max 100000","5-7")],{1,2})["slots"],0)
    def test_nested_memory(self):
        r=cap_memory([mem(str(2**30),str(512*MIB),str(256*MIB)),mem("max","max",str(128*MIB))],str(2048*MIB))
        self.assertEqual(r["available_mib"],256)
    def test_inconsistent_memory_zero(self):
        self.assertEqual(cap_memory([mem("100","100","200")],"400")["available_mib"],0)
    def test_missing_ancestors(self):
        with self.assertRaises(ValueError):cap_cpu([],{1})
        with self.assertRaises(ValueError):cap_memory([],"400")
        with self.assertRaises(ValueError):cap_cpu([{"quota":"100 100"}],{1})
        with self.assertRaises(ValueError):cap_memory([{"max":"200","current":"100"}],"400")
    def test_huge_and_malformed(self):
        for x in ("0-999999999999999999999999","0-1,1-2","2-1","-1","1,,2"):
            with self.assertRaises(ValueError):parse_cpuset(x)
        for x in ("100 0","max x","1e9 10","9"*32+" 100"):
            with self.assertRaises(ValueError):parse_cpu_max(x)
        with self.assertRaises(ValueError):cap_memory([mem(str(2**64),"max","100")],"400")
    def test_mount_nested_and_inconsistent(self):
        root="20 10 0:20 / /sys/fs/cgroup rw - cgroup2 cgroup rw"
        nested=cgroup_chain("0::/a/b",root)
        self.assertEqual([p.name for p in nested],["b","a","cgroup"])
        with self.assertRaises(ValueError):cgroup_chain("0::/a/b","20 10 0:20 /a /sys/fs/cgroup rw - cgroup2 cgroup rw")
        with self.assertRaises(ValueError):cgroup_chain("0::/a/b","no mount")
        with self.assertRaises(ValueError):cgroup_chain("0::/../bad",root)
    def test_empty_cpuset_zero(self):
        self.assertEqual(cap_cpu([cpu("max 100000","")],{1})["slots"],0)

if __name__=="__main__":unittest.main()
