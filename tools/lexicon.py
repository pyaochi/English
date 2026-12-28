"""Offline editor tool. Join CEFR sense labels to the corresponding WordNet glosses."""
import collections
import json
import re
import sys
import zipfile
from pathlib import Path

root = Path(sys.argv[1])
wn = zipfile.ZipFile(root/'wn.zip')
labels = dict(line.split('\t') for line in (root/'cefr.tsv').read_text().splitlines())
cmu = {}
for line in (root/'cmu.dict').read_text().splitlines():
    word, *sounds = line.partition('#')[0].split()
    if '(' in word:
        cmu.pop(word.split('(')[0], None)
    elif word.isalpha():
        cmu[word] = sounds
index = {}
for line in wn.read('wordnet/index.sense').decode().splitlines():
    key, offset, rank, freq = line.split()
    if key in labels:
        index.setdefault((' nvara'[int(key.split('%')[1][0])],offset), []).append(
            (key.split('%')[0],labels[key],int(rank)))
entries = {}
for part in ['noun','verb','adj','adv']:
    for line in wn.read('wordnet/data.'+part).decode().splitlines():
        if not line[0].isdigit():continue
        fields, gloss = line.split('|',1)
        offset,cat,pos,count,*tail = fields.split()
        pos = 'a' if pos=='s' else pos
        size=int(count,16)*2
        terms=[s.split('(')[0].replace('_',' ') for s in tail[:size:2]]
        ptr = tail[size+1:]
        links=[ptr[i:i+4] for i in range(0,int(tail[size])*4,4) if ptr[i] in ['!','+','@']]
        meaning=gloss.split('"')[0].strip(' ;')
        examples = re.findall('"([^"]+)"',gloss)
        entries[pos,offset] = terms,links,meaning,examples,cat
rows=[]
for marker, matches in index.items():
    if marker not in entries:continue
    terms,links,meaning,examples,cat=entries[marker]
    for word,level,rank in matches:
        if word not in cmu or word not in terms:continue
        found=[e for e in examples if re.search(rf'\b{word}\b',e)]
        if not found:continue
        related=collections.defaultdict(list)
        for rel,num,pairpos,which in links:
            pairpos='a' if pairpos=='s' else pairpos
            if (pairpos,num) not in entries:continue
            a,b=int(which[:2],16),int(which[2:],16)
            if a and terms[a-1]!=word:continue
            other=entries[pairpos,num][0]
            related[rel].append(other[max(0,b-1)])
        rows.append(dict(term=word,level=level,rank=rank,pos=marker[0],category=cat,syn=[s for s in terms if s!=word],
                         definition=meaning,examples=found,links=related,sounds=cmu[word],sense=marker[1]))
print(len(rows),len(set(row['term'] for row in rows)),collections.Counter(row['level'] for row in rows))
print('length >=5',len(set(row['term'] for row in rows if len(row['examples'][0].split())>=5)))
base = Path(__file__).resolve().parents[1]/"learning/content"
dest = root/"lexicon-drafts"
dest.mkdir(parents=True,exist_ok=True)
credits = dest/"credits"
credits.mkdir(exist_ok=True)
(credits/"wordnet.txt").write_bytes(wn.read("wordnet/LICENSE"))
(credits/"cmu.txt").write_bytes((root/"cmu.license").read_bytes())
(credits/"cefr.txt").write_bytes((root/"cefr.notice").read_bytes())
used={s.partition("|")[0].lower() for s in (base/"words_v1.txt").read_text(encoding="utf8").splitlines()}
types={"a":"adjective","v":"verb","n":"noun","r":"adverb"}
phone=dict(zip("AA AE AH AO AW AY B CH D DH EH ER EY F G HH IH IY JH K L M N NG OW OY P R S SH T TH UH UW V W Y Z ZH".split(),
               "ɑ æ ʌ ɔ aʊ aɪ b tʃ d ð ɛ ɝ eɪ f ɡ h ɪ i dʒ k l m n ŋ oʊ ɔɪ p ɹ s ʃ t θ ʊ u v w j z ʒ".split(),strict=True))
cats={line.split()[0]:line.split()[1].split('.')[1] for line in wn.read("wordnet/lexnames").decode().splitlines()}
names={"00":"Describing qualities","01":"Relational adjectives","02":"Adverbs","03":"General concepts"}
for key in cats:
    names.setdefault(key,("Nouns" if int(key)<29 else "Verbs")+" · "+cats[key])
def pronunciation(sounds):
    # Use ARPAbet as a stress guide; mark stressed nuclei explicitly.
    ipa=[]
    for token in sounds:
        v={"AH0":"ə","ER0":"ɚ"}.get(token,phone[token.rstrip("012")])
        if token[-1] in "12" and sum(s[-1].isdigit() for s in sounds)>1:
            at=len(ipa)
            if ipa and sounds[len(ipa)-1][-1].isalpha() and ipa[-1]!="ŋ":
                at-=1
                while at>0 and "".join(ipa[at-1:]) in ("st","sp","sk","bl","pl","kl","bɹ","tɹ","dɹ","kɹ","ɡɹ","fɹ","pɹ","sl","fl","sw","sm","sn","stɹ"):
                    at-=1
            if not any(s[-1].isdigit() for s in sounds[:at]):at=0
            if at==len(ipa):v=("ˈ" if token.endswith("1") else "ˌ")+v
            else:ipa[at]=("ˈ" if token.endswith("1") else "ˌ")+ipa[at]
        ipa.append(v)
    return "".join(ipa)

def join(xs):
    return ", ".join(dict.fromkeys(xs[:4]))

def score(row):
    return (len(row["examples"][0].split())>=5, bool(row["syn"]), -row["rank"],len(row["examples"]))

packs=collections.defaultdict(list)
glosses=set()
excluded=re.compile(r"\b(?:sex\w*|rap[eist]+|naked|suicid\w+|murder\w*|kill\w*|porn\w*|bitch|slave\w*|negro\w*|fuck\w*|shit\w*|jew\w*|nazi\w*|breasts?|genital\w*|piss\w*|ass|homosexual\w*|whore\w*|cocaine|heroin|prostitut\w*|drunk\w*|stupid|idiot\w*|slur|offensive|derogatory|obsolete|archaic|damn\w*|hell|bloody|bastard\w*|retarded|violent|gun\w*|bomb\w*|abuse\w*|racis\w*|thou|thy|thee)\b",re.I)
for r in sorted(rows,key=score,reverse=True):
    w=r["term"]
    if (w in used or len(w)<3 or r["definition"] in glosses or
        excluded.search(str(r)) or any(c in r["definition"] for c in '`[]') or
        len(r["definition"])>150 or not r["definition"]):continue
    examples=[e.strip() for e in r["examples"] if len(e.split())>=3 and
              not any(c in e for c in '`[]<>') and not re.search(r" - [A-Z]",e)]
    if not examples:continue
    e=max(examples,key=lambda x:min(len(x.split()),10))
    pos=r["pos"]
    links=r["links"]
    guide=" ".join(r["sounds"])
    related=join([t for t in links.get("+",[]) if t!=w])
    note=f"Sense: {types[pos]} · {names[r['category']]}. "
    if related:note+=f"Related forms: {related}. "
    if links.get("@"):note+="Broader term: "+links["@"][0]+". "
    note+="Spelling: "+str(len(w))+" letters."
    doubles=re.findall(r"([a-z])\1",w)
    if doubles:note+=" Keep the doubled "+", ".join(doubles)+"."
    elif w.endswith('ly') and pos=="a":note+=" The ending -ly does not make this an adverb."
    elif w.endswith('s') and pos=="v":note+=" This spelling is the dictionary form."
    elif w.endswith('e'):note+=" Keep the final e in the headword."
    data=dict(part_of_speech=types[pos],definition=r["definition"],ipa=pronunciation(r["sounds"]),
              pronunciation=guide,example=e,second_example=next((x for x in examples if x!=e),""),
              synonyms=join(r['syn']),antonyms=join(links.get('!',[])),usage=note)
    packs[r["level"]].append(dict(key=w,level=r["level"],category=r["category"],topic=names[r["category"]],
                                   fields=data,sense=r['sense']))
    used.add(w)
    glosses.add(r["definition"])
print('selected',sum(map(len,packs.values())))
for level,items in sorted(packs.items()):
    print(level,len(items))
    items.sort(key=lambda r:r['key'])
    for i in range(0,len(items),100):
        (dest/f"{level}-{i//100}.jsonl").write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in items[i:i+100]),encoding="utf8")
