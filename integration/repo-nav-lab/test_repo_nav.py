import unittest
import tempfile,subprocess,os
from unittest.mock import patch
from pathlib import Path
from repo_nav import *

class TestMap(unittest.TestCase):
 def test_python_signatures(self):
  b={"core/example.py":b"class Camera:\n def frame(self,t, secret='not-output'):\n  return t\n\nasync def load_frame(path):\n pass\n"}
  m=build_map(b)
  self.assertEqual([r.name for r in m],["Camera","Camera.frame","load_frame"])
  self.assertEqual(search(m,"Camera.frame")[0][1],"core/example.py:2 fn Camera.frame(self,t,secret)")
  self.assertNotIn("not-output",compact_map(m))
 def test_js(self):
  b={"core/example.mjs":b"// export function ignored(x) {}\n/*\nfunction alsoIgnored(){}\n*/\nexport function planCamera(origin, end){}\nexport class Track{}\nconst clamp = (x, min, max) => x;\n"}
  m=build_map(b)
  self.assertEqual([r.name for r in m],["planCamera","Track","clamp"])
  self.assertEqual(search(m,"plan camera")[0][1],"core/example.mjs:5 fn planCamera(origin,end)")
  self.assertNotIn("ignored",compact_map(m).lower())
 def test_no_body_or_defaults(self):
  m=build_map({"core/test.mjs":b"export function useApi(x='private-literal') { return 'private-body'; }"})
  self.assertNotIn("private",compact_map(m))
 def test_complex_js_signature_unknown(self):
  m=build_map({"core/x.mjs":b"export function configure({x,y}){}"})
  self.assertIn("configure(...?)",compact_map(m))
 def test_path_denial(self):
  for p in ("CHECKPOINT.json","../core/x.py","core/vendor/x.py","core/private/x.py","core/model.bin","integration/agent-guide/x.py","core/auth.py","core/x.test.mjs"):
   with self.assertRaises(ValueError):valid_path(p)
 def test_bounds(self):
  with self.assertRaises(ValueError):build_map({"core/x.py":b"x"*(MAX_FILE_BYTES+1)})
  with self.assertRaises(ValueError):build_map({"core/x.py":b"x\x00"})
  m=build_map({"core/x.py":b"def sample(x):\n return x"})
  self.assertEqual(compact_map(m,1),"")
  with self.assertRaises(ValueError):search(m," "*121)
 def test_determinism(self):
  b={"core/b.py":b"def get():pass","core/a.py":b"def get():pass"}
  self.assertEqual(build_map(b),build_map(dict(reversed(list(b.items())))))
 def test_malformed(self):
  with self.assertRaises(SyntaxError):build_map({"core/b.py":b"def broken("})
 def test_exact_git_blob_not_worktree(self):
  with tempfile.TemporaryDirectory() as d:
   def g(*args):
    return subprocess.check_output(["git","-C",d,*args],stderr=subprocess.DEVNULL)
   g("init","-q");g("config","user.name","Synthetic Test");g("config","user.email","synthetic@localhost")
   p=Path(d)/"core";p.mkdir();x=p/"x.py";x.write_text("def original(): pass\n")
   os.symlink("x.py",p/"link.py")
   g("add","core");g("commit","-qm","fixture")
   commit=g("rev-parse","HEAD").decode().strip()
   x.write_text("def altered(): pass\n")
   with patch.dict(os.environ,{"GIT_DIR":"/nonexistent-hostile-git-fixture","GIT_WORK_TREE":"/nonexistent-hostile-tree","GIT_CONFIG_COUNT":"1","GIT_CONFIG_KEY_0":"core.bare","GIT_CONFIG_VALUE_0":"true"}):
    got=load_blobs(d,commit,["core/x.py"])
   self.assertEqual(got["core/x.py"],b"def original(): pass\n")
   with self.assertRaises(ValueError):load_blobs(d,commit,["core/link.py"])
   with self.assertRaises(ValueError):load_blobs(d,commit,["core/missing.py"])
 def test_query_relevance(self):
  m=build_map({"core/camera.py":b"def view(x): pass\ndef plan_camera(x): pass","core/clock.py":b"def plan_clock(): pass"})
  self.assertIn("plan_camera",search(m,"plan_camera")[0][1])
if __name__=="__main__": unittest.main()
