from __future__ import annotations
import json,subprocess,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from text_encoding_inspector import inspect
class EncodingTests(unittest.TestCase):
 def setUp(self): self.tmp=tempfile.TemporaryDirectory(prefix="encoding inspect "); self.path=Path(self.tmp.name)/"sample.txt"
 def tearDown(self): self.tmp.cleanup()
 def put(self,data): self.path.write_bytes(data)
 def test_utf8_no_bom(self):
  self.put("hello\n世界".encode()); r=inspect(self.path); self.assertEqual(r["encoding"],"utf-8"); self.assertEqual(r["characters"],8); self.assertEqual(r["lines"],2)
 def test_utf8_bom(self): self.put(b"\xef\xbb\xbfhello\r\n"); r=inspect(self.path); self.assertEqual(r["encoding"],"utf-8-sig"); self.assertEqual(r["newline"]["crlf"],1)
 def test_utf16_bom(self):
  for codec,bom in (("utf-16-le",b"\xff\xfe"),("utf-16-be",b"\xfe\xff")):
   with self.subTest(codec=codec): self.put(bom+"a\nb".encode(codec)); self.assertEqual(inspect(self.path)["encoding"],"utf-16")
 def test_utf32_bom_precedes_utf16(self): self.put("x\n".encode("utf-32")); r=inspect(self.path); self.assertEqual(r["encoding"],"utf-32"); self.assertEqual(r["lines"],1)
 def test_crlf_lf_cr_and_mixed(self):
  for payload,kind,counts in ((b"a\r\nb\r\n","CRLF",(2,0,0)),(b"a\nb\n","LF",(0,2,0)),(b"a\rb\r","CR",(0,0,2)),(b"a\r\nb\nc\r","mixed",(1,1,1))):
   with self.subTest(kind=kind): self.put(payload); r=inspect(self.path); self.assertEqual(r["newline"]["kind"],kind); self.assertEqual((r["newline"]["crlf"],r["newline"]["lf"],r["newline"]["cr"]),counts)
 def test_crlf_split_across_read_chunks(self):
  self.put(b"a"*65535+b"\r\nb"); r=inspect(self.path); self.assertEqual(r["newline"]["crlf"],1); self.assertEqual(r["newline"]["kind"],"CRLF"); self.assertEqual(r["lines"],2)
 def test_invalid_utf8_is_reported_without_content(self):
  self.put(b"safe\n\xffprivate"); r=inspect(self.path); self.assertFalse(r["complete"]); self.assertNotIn("private",json.dumps(r))
 def test_explicit_cp1252(self): self.put(b"caf\xe9"); r=inspect(self.path,"cp1252"); self.assertTrue(r["decode_ok"]); self.assertEqual(r["characters"],4)
 def test_control_characters_and_nul(self): self.put(b"a\x00b\x01\n"); r=inspect(self.path); self.assertTrue(r["suspected_binary"]); self.assertEqual(r["nul_characters"],1); self.assertEqual(r["control_characters"],2)
 def test_empty_file(self): self.put(b""); r=inspect(self.path); self.assertEqual(r["lines"],0); self.assertEqual(r["newline"]["kind"],"none")
 def test_read_only(self):
  self.put(b"unchanged\n"); before=self.path.read_bytes(); inspect(self.path); self.assertEqual(self.path.read_bytes(),before)
 def test_cli_json_no_content(self):
  self.put(b"secret value\n"); script=str(Path(__file__).resolve().parents[1]/"text_encoding_inspector.py")
  p=subprocess.run([sys.executable,script,str(self.path),"--format","json"],capture_output=True,text=True,encoding="utf-8")
  self.assertEqual(p.returncode,0,p.stderr); self.assertNotIn("secret",p.stdout); self.assertEqual(json.loads(p.stdout)["lines"],1)
 def test_missing_file_exit_two(self):
  script=str(Path(__file__).resolve().parents[1]/"text_encoding_inspector.py"); p=subprocess.run([sys.executable,script,str(self.path)],capture_output=True,text=True,encoding="utf-8",errors="replace"); self.assertEqual(p.returncode,2)
