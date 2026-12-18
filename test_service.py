"""Offline tests exercise website session contract with mocked engine, not Gemini/FAISS."""
import unittest
from types import SimpleNamespace
from copy import deepcopy
from service import Service

class Tests(unittest.TestCase):
    def setUp(self):
        e=SimpleNamespace()
        e.observe7=lambda b:dict(action='rag' if b==b'one' else 'reupload',count=4 if b==b'one' else 0,valid=['ears'],features={'ears':{'status':'可辨識'},'eyes':{'status':'不可辨識'}})
        e.start6=lambda o,c:dict(obs=o,initial_context=c,asked=[],pending=None,result=None)
        def step(s):
            if s['obs']['action']=='reupload':
                s['result']=dict(action='reupload',primary='證據不足')
                return s['result']
            s['asked'].append('情境？');s['pending']='情境？'
            return dict(question=s['pending'])
        def reply(s,a):
            s['pending']=None;s['result']=dict(action='rag',primary='證據不足')
            return s['result']
        e.step6=step;e.reply6=reply
        e.route5=lambda o:[];e.ban5=__import__('re').compile('尾|tail')
        e.cite5=lambda x:([],{})
        self.service=Service(e)
        self.token=self.service.create();self.s=self.service.get(self.token)
    def test_start_reply(self):
        r=self.service.start(self.s,b'one','context')
        self.assertEqual((r['count'],self.s.stage),(1,'question'))
        out=self.service.reply(self.s,'直接分析')
        self.assertEqual(out['result']['detect_count'],4)
        self.assertIn('eyes',out['result']['missing'])
        self.assertEqual(self.s.stage,'done')
    def test_reupload(self):
        self.assertEqual(self.service.start(self.s,b'many','')['result']['action'],'reupload')
        with self.assertRaises(ValueError): self.service.followup(self.s,'question')
    def test_isolation_reset(self):
        other=self.service.get(self.service.create())
        self.service.start(self.s,b'one','private')
        self.assertIsNone(other.plan)
        self.service.reset(self.token)
        with self.assertRaises(KeyError):self.service.get(self.token)
        self.assertIsNotNone(other)
    def test_followup_does_not_mutate(self):
        self.service.start(self.s,b'one','context');self.service.reply(self.s,'直接分析')
        before=deepcopy(self.s.plan)
        result=self.service.followup(self.s,'牠正在睡嗎？')
        self.assertEqual(result['references'],[])
        self.assertEqual(before,self.s.plan)
    def test_busy(self):
        self.s.lock.acquire()
        try:
            with self.assertRaises(ValueError):self.service.start(self.s,b'one','')
        finally:self.s.lock.release()
    def test_expiry(self):
        self.s.touched-=1801
        with self.assertRaises(KeyError):self.service.get(self.token)
    def test_translate_cache(self):
        calls=[]
        self.service.json_model=lambda a,b:(calls.append(b) or {'translations':['English']*len(b)})
        self.assertEqual(self.service.translate(self.s,['中文','中文']),['English','English'])
        self.service.translate(self.s,['中文'])
        self.assertEqual(len(calls),1)
if __name__=='__main__':unittest.main(verbosity=2)
