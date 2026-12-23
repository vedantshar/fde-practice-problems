import json, os, sys
sys.path.insert(0, os.path.dirname(__file__)); from agent import answer; from questions import QUESTIONS; from grade import truth, grade
T=truth(); out=[]
for qid,q in QUESTIONS:
    r=answer(q); ok=grade(qid,r['answer'],T)
    out.append({"qid":qid,"question":q,"call":r.get('call'),"answer":r['answer'],"ok":ok,"truth":T.get(qid)})
    print(f"{qid} {'OK ' if ok else 'BAD'} | truth={T.get(qid)} | {r['answer'].splitlines()[0][:100]}", flush=True)
name=sys.argv[1] if len(sys.argv)>1 else 'mine'
json.dump(out,open(os.path.join(os.path.dirname(__file__),'..','logs',f'{name}_run.json'),'w'),indent=1)
print(name,"score:",sum(o['ok'] for o in out),"/",len(out))
