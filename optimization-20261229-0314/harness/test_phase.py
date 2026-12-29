import os, tempfile, threading, unittest
from pathlib import Path
from unittest.mock import patch
import budget, agent
from journal import Journal,relay

class Test(unittest.TestCase):
    def test_window(self):
        for n in (4096,8192,16384,32768,65536):
            w=budget.capacity(dict(default_generation_settings=dict(n_ctx=n)))
            self.assertEqual(w,min(n,16384))
            def fit(room):
                return budget.fit(dict(messages=[], max_tokens=1536),lambda:None,lambda b:w-128-room,window=w)
            self.assertEqual(fit(364)["output"],364)
            self.assertRaises(ValueError,fit,255)
        for n in (None,"8192",True,0):
            self.assertRaises(ValueError,budget.capacity,dict(default_generation_settings=dict(n_ctx=n)))

    def test_session(self):
        with tempfile.TemporaryDirectory() as tmp:
            wd=Path(tmp)/"src"
            wd.mkdir()
            sid="session-"+"a"*36
            j=Journal(wd,sid,True)
            j.commit(dict(tasks=["keep API"]))
            for bad in (None,"",{}, " "):
                self.assertRaises(ValueError,j.compact,sid,bad)
            self.assertRaises(ValueError,j.compact,"bad","ok")
            for i in range(3):
                j.compact(sid,"ok")
            with patch("os.replace",side_effect=MemoryError):
                self.assertRaises(MemoryError,j.compact,sid,"bad")
            j=Journal(wd,sid)
            self.assertEqual((j.state["tasks"],j.state["epoch"]),(["keep API"],3))
            op=dict(name="edit",arguments=dict(file_path="f",old_string="old",new_string="new"))
            (wd/"f").write_text("old")
            pid=os.fork()
            if not pid:
                j.begin("k",op)
                (wd/"f").write_text("new")
                os.kill(os.getpid(),9)
            self.assertEqual(os.waitpid(pid,0)[1],9)
            j=Journal(wd,sid)
            j.reconcile([])
            for key in ("k","k2"):
                self.assertRaises(ValueError,j.begin,key,op)
            event=threading.Event()
            line=b'data: {"choices":[{"delta":{"tool_calls":[]}}]}\n'
            self.assertRaises(ValueError,relay,[line],print,j,True,False,event)
            event.set()
            relay([line],self.fail,j,True,False,event)
            j.begin("ambiguous",dict(name="external",arguments={}))
            self.assertRaises(ValueError,j.reconcile,[])

if __name__=="__main__":
    unittest.main()
