"""Session-only integration around the approved pipeline."""
import base64, copy, json, re, secrets, threading, time
from urllib import request
from collections import OrderedDict

class Session:
    def __init__(self):
        self.lock=threading.Lock()
        self.touched=time.monotonic()
        self.stage='idle'
        self.plan=None
        self.translation=OrderedDict()

class Service:
    def __init__(self, engine):
        self.e=engine
        self.sessions={}
        self.lock=threading.Lock()
        self.model_lock=threading.Lock()
    def prune(self):
        with self.lock:
            now=time.monotonic()
            for token,s in list(self.sessions.items()):
                if now-s.touched>1800 and not s.lock.locked(): del self.sessions[token]
    def create(self):
        self.prune()
        with self.lock:
            if len(self.sessions)>=50: raise ValueError('工作階段已滿，請稍後再試')
            token=secrets.token_urlsafe(32)
            self.sessions[token]=Session()
            return token
    def get(self,token):
        with self.lock:
            s=self.sessions.get(token)
            if s is None or (time.monotonic()-s.touched>1800 and not s.lock.locked()):
                self.sessions.pop(token,None)
                raise KeyError('工作階段已失效')
            s.touched=time.monotonic()
            return s
    def reset(self,token):
        with self.lock:
            self.sessions.pop(token,None)
    def status(self,s):
        return dict(stage=s.stage)
    def execute(self,s,fn):
        if not s.lock.acquire(blocking=False): raise ValueError('分析正在進行')
        try:
            with self.model_lock:
                return fn()
        except Exception:
            s.stage='error'
            raise
        finally:
            s.lock.release()
    def public(self,s,response):
        if 'question' in response:
            s.stage='question'
            return dict(question=response['question'],count=len(s.plan['asked']),max_questions=5)
        result=copy.deepcopy(response)
        result['missing']={p:f for p,f in s.plan['obs'].get('features',{}).items() if p not in s.plan['obs']['valid']}
        result['detect_count']=s.plan['obs']['count']
        result['question_count']=len(s.plan['asked'])
        s.stage='done'
        return dict(result=result)
    def start(self,s,raw,context):
        def work():
            if s.plan is not None: raise ValueError('請先開啟新照片')
            s.stage='vision'
            obs=self.e.observe7(raw)
            s.stage='rag' if obs['action']!='reupload' else 'planning'
            s.plan=self.e.start6(obs,context)
            s.stage='planning'
            return self.public(s,self.e.step6(s.plan))
        return self.execute(s,work)
    def reply(self,s,answer):
        def work():
            if not s.plan or not s.plan['pending']: raise ValueError('目前沒有待回答的問題')
            s.stage='rag' if answer not in ('不知道','直接分析',"I don't know",'Analyze now','') else 'planning'
            return self.public(s,self.e.reply6(s.plan,answer))
        return self.execute(s,work)
    def followup(self,s,q):
        def work():
            if not s.plan or not s.plan['result'] or s.plan['obs']['action']=='reupload': raise ValueError('請先完成單貓分析')
            s.stage='rag'
            # Question is a search query only, never a factual addition to the photo or planning state.
            obs=s.plan['obs']
            plans=self.e.route5(obs)
            hits={}
            if not self.e.ban5.search(q):
                texts=[t+'。問題：'+q for t,_ in plans]
                for (_,routes),txt,vec in zip(plans,texts,self.e.encode5(texts) if texts else []):
                    for route,allowed in routes.items():
                        for h in self.e.rank5(txt,allowed,route,vec,self.e.cut5):
                            cid=h['chunk_id']
                            if cid not in hits or hits[cid]['rrf']<h['rrf']: hits[cid]=h
            ranked=sorted(hits.values(),key=lambda h:-h['rrf'])[:8]
            s.stage='planning'
            selected=[]
            if ranked:
                # LLM may select only retrieved cards; Python renders their exact summaries.
                cards=[dict(id=h['chunk_id'],summary=self.e.db5[h['chunk_id']]['summary_zh'],limit=self.e.db5[h['chunk_id']]['limitations']) for h in ranked]
                payload=dict(question=q,photo_observation=obs,confirmed_context=self.e.context6(s.plan),cards=cards)
                try:
                    obj=self.json_model('選出可直接回答問題的文獻卡 ID（最多三張），不將問題中的情境當作已知事實。沒有直接相關或要求診斷、機率、尾巴、推測新情緒則回空陣列。只輸出 JSON 物件 {"ids":[]}',payload)
                    ids=obj['ids']
                    if isinstance(ids,list) and len(ids)<=3 and all(isinstance(c,str) and c in hits for c in ids):
                        selected=[hits[c] for c in dict.fromkeys(ids)]
                except Exception: pass
            refs,_=self.e.cite5(selected)
            s.stage='done'
            return dict(question=q,answer='以下是與問題相關的文獻解釋，並非新的照片判定。' if refs else '目前可見特徵和知識庫不足以回答這個問題。',references=refs)
        return self.execute(s,work)
    def json_model(self,instruction,data):
        e=self.e
        body={'contents':[{'parts':[{'text':instruction+'\n'+json.dumps(data,ensure_ascii=False)}]}],
              'generationConfig':{'responseMimeType':'application/json','temperature':0,'maxOutputTokens':8192}}
        req=request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{e.model}:generateContent',
            data=json.dumps(body).encode(),headers={'Content-Type':'application/json','x-goog-api-key':e.api_key})
        with request.urlopen(req,timeout=90) as response: msg=json.load(response)
        return json.loads(''.join(p.get('text','') for p in msg['candidates'][0]['content']['parts'] if not p.get('thought')))
    def translate(self,s,strings):
        missing=list(dict.fromkeys(x for x in strings if x not in s.translation))
        if missing:
            with self.model_lock:
                result=self.json_model('Translate each array element into natural English for a cat behaviour interface. Preserve uncertainty, citations and numbers. Do not add facts. Return only {"translations":[...]} in the same order.',missing)
            translated=result['translations']
            if not isinstance(translated,list) or len(translated)!=len(missing) or not all(isinstance(x,str) and x.strip() for x in translated): raise ValueError('翻譯格式錯誤')
            for k,v in zip(missing,translated): s.translation[k]=v
        result=[s.translation[x] for x in strings]
        while len(s.translation)>500: s.translation.popitem(last=False)
        return result
