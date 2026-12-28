"""Offline extraction of historical nonfiction for evidence practice.

Input: SQuAD 1.1 train and development JSON from Rajpurkar et al. (CC BY-SA 4.0).
Only local files are read. Selection is deterministic; keep source IDs for review.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, quote

root = Path(sys.argv[1])
dictionary = {line.split(" ",1)[0] for line in (root/"cmu.dict").read_text().splitlines()}
dictionary.update("colour theatre centre recognised metres organisation travelled travelling honours programme programmes neighbourhood favour favourite kilometre kilometres harbour centres colours organised defence largest smallest located buildings photographs centuries cities stadiums highest".split())
topics = {
    "Cities and landscapes": """Warsaw Southern_California Victoria_(Australia) Fresno,_California Newcastle_upon_Tyne Jacksonville,_Florida Kenya Rhine Montana New_York_City Portugal Southern_Europe Plymouth Oklahoma_City Boston Nanjing Bern Southampton Alps New_Delhi Houston Hanover Great_Plains Antarctica Melbourne Valencia Seattle Montevideo Greece Southeast_Asia Mexico_City New_Haven,_Connecticut Florida London Somerset Ann_Arbor,_Michigan Samoa Switzerland Raleigh,_North_Carolina Bermuda Utrecht Glacier Alsace North_Carolina Miami Cork_(city) Detroit Sahara Strasbourg Oklahoma Estonia Alaska Paris Palermo Appalachian_Mountains Philadelphia Tennessee Cyprus Charleston,_South_Carolina Geography_of_the_United_States Hyderabad Santa_Monica,_California Tucson,_Arizona Richmond,_Virginia San_Diego British_Isles Tuvalu Namibia Egypt The_Bronx Kathmandu""",
    "Arts and language": """Victoria_and_Albert_Museum Frédéric_Chopin Architecture Comics Catalan_language Estonian_language Dialect Classical_music Virgil Phonology House_music Letter_case Pitch_(music) Communication Old_English Sanskrit Dutch_language Buckingham_Palace Clothing Film_speed Carnival Gothic_architecture Cubism Literature Chinese_characters Czech_language Gramophone_record A_cappella Culture Mandolin Neoclassical_architecture Post-punk Red Spanish_language_in_the_United_States Georgian_architecture Translation Russian_language Mosaic""",
    "Education and history": """Teacher Construction Private_school Harvard_University University_of_Chicago University_of_Notre_Dame Anthropology Comprehensive_school Institute_of_technology Dutch_Republic Space_Race Alexander_Graham_Bell Westminster_Abbey University_of_Kansas Middle_Ages Imperial_College_London Gregorian_calendar Age_of_Enlightenment Northwestern_University Department_store Yale_University Late_Middle_Ages History_of_science Eton_College History_of_India Neolithic Education Modern_history Sumer University""",
    "Nature and energy": """Oxygen Amazon_rainforest Geology Solar_energy Dog Lighting Hydrogen Paper Matter Wood Bird_migration Copper Grape Animal Mesozoic Infrared Biodiversity Circadian_rhythm Memory Asphalt Poultry Mammal Botany Cotton Alloy Nutrition Green Time Insect Glass Renewable_energy_commercialization Zinc Energy Neptune Vacuum Flowering_plant Bird Geological_history_of_Earth""",
    "Design and technology": """Nikola_Tesla Steam_engine Apollo_program Wayback_Machine IPod Web_browser Daylight_saving_time Computer High-definition_television MP3 Videoconferencing Macintosh Incandescent_light_bulb Electric_motor Capacitor USB Unicode LaserDisc IBM Elevator Railway_electrification_system Compact_disc Transistor Antenna_(radio) Database Printed_circuit_board Airport Light-emitting_diode""",
    "Media and sport": """Super_Bowl_50 American_Broadcasting_Company Beyoncé American_Idol BBC_Television Universal_Studios Adult_contemporary_music The_Times England_national_football_team Gymnastics FC_Barcelona Everton_F.C. Hard_rock Queen_(band) Chicago_Cubs FA_Cup Turner_Classic_Movies CBC_Television Canadian_football Steven_Spielberg Premier_League Association_football""",
}
subjects = {s:k for k,v in topics.items() for s in v.split()}
avoid = re.compile(r"""[\[\]{}<>\\|~^=*]|https?:|\.{2,}|\b(?:rape\w*|nazi\w*|victim\w*|attack\w*|murder\w*|prison\w*|suicide\w*|torture\w*|wound\w*|dead|death\w*|genocid\w*|slavery|slave\w*|killed|kill\w*|blood\w*|racis\w*|racial\w*|ethnic\w*|violent\w*|weapon\w*|bomb\w*|terror\w*|sex\w*|drug\w*|virus\w*|bacteri\w*|disease\w*|infect\w*|war|wars|military|army|nuclear|troops|prostitut\w*|flooded|currently|nowadays|today|recently|above|aforementioned|below|see also|citation needed|update|disputed|clarification|ibid|as noted|this article|this section)\b""", re.I)
badstart = re.compile(r"^(?:This|These|Those|It|Its|He|His|She|Her|They|Their|There|However|Other|Such|After this|Another|Although he|Although she|As a result|Additionally|In addition|By then|In contrast|More recently|But|And|Also|The latter|That|By this time|During this|For example|For instance|Similarly|At that|In his|In her|In the same|Following this|Despite this|Meanwhile|Instead|In this|On the other hand|Further|Subsequently|Thus|Consequently|Therefore|First|Second|Finally|While it|While he|When he|When she|As such|The following)\b",re.I)
badq = re.compile(r"[\[\]{}<>|~*;]|\b(?:this|here|these|they|him|he|she|her|it|his|their|them|passage|article|you|text|above|your|paragraph|following|aforementioned|that was|example of|name one|give one|one of|can you|doesn.t|isn.t|wasn.t|not|another|either|other|Which of|mentioned|below|etc|what what|what is the name of the name|current|now|recently)\b",re.I)
token = re.compile(r"[a-zA-Z]+(?:['’-][a-zA-Z]+)*|\d+(?:[,.]\d+)*")
stop = set("a an the at by be was been of for is as in and it are into during on from were or to its which there their this that has how many who when what where why did do does had have can may would could than since with over between first after before much most more name type called about such according given years year known often".split())


def words(text):
    return set(token.findall(text.lower())) - stop


def sentences(text):
    chunks = re.split(r'(?<=[.!?]) +(?=[A-Z])',text)
    result = []
    for chunk in chunks:
        if result and re.search(r"(?:\b[A-Z]|Dr|Mr|Prof|St|Jr|Inc|Ms|Mrs|Co|Mt|vs|No|ca|Rev)\.$",result[-1]):
            result[-1] += " "+chunk
        else:
            result.append(chunk)
    return result


def candidates(text, qas):
    sents = sentences(text)
    if len(sents)<3 or min(len(s.split()) for s in sents)<5:
        return []
    pairs = []
    for qa in qas:
        q = qa["question"].strip()
        if not re.match(r"^(What|Who|Where|When|Which|How|In what|In which|At what|On what|During what)\b",q):
            continue
        if (not q.endswith("?") or not 5<=len(q.split())<=15 or badq.search(q) or avoid.search(q)
                or q.count("?")!=1 or "  " in q or re.search(r'[\(\)"%]| \?|\b(?:is|was|are|were|be|a|an|the|and|or|to|by|as|for|in|of|from|on|at|has|about|with|that|which|have|did|does|do)\?$',q,re.I)):
            continue
        if any(w not in dictionary and w not in text.lower() for w in re.findall(r"\b[a-z]{3,}\b",q.lower())):
            continue
        ans = Counter(a["text"].strip(" .") for a in qa["answers"])
        a,n = ans.most_common(1)[0]
        if len(qa["answers"])>1 and n<2:
            continue
        if not 2<=len(a)<=42 or not 1<=len(a.split())<=5 or a.lower() in q.lower():
            continue
        if not a or a not in text or avoid.search(a) or re.search(r"[:;?!()\[\]\"]",a):
            continue
        if re.match(r"^(?:the|of|it|a|an|they|its|he|she|their|his|her|there|this|these|those|such|and|or|to|by|in|for|as|at|with|from|on|during|when|which|that|than|is|was|were|are)$",a,re.I):
            continue
        locations = [i for i,s in enumerate(sents) if a in s]
        if len(locations)!=1:
            continue
        i = locations[0]
        e = sents[i]
        common = words(q)&words(e)
        if len(common)<2 or not any(len(w)>3 for w in common) or len(common)/len(words(q))<.55:
            continue
        if not re.search(r"(?<!\w)"+re.escape(a)+r"(?!\w)",e) or len(e.split())>42:
            continue
        if re.search(r"\b(?:the|of|and|or|in|to|at|from|a|an|with|by|is|was|are|were|on|its|their|one of|the same)$",a,re.I):
            continue
        if re.search(r"\b(?:formally|latter|following|effect|actually|instead|approximately how|how many more|how many times more|some of|examples|considered to|same|according|things|etc|whereabouts|respective|what two|which two|who are|and what|and who|and when|and where|and how|how is|how was|why|roughly|this|in regards|of what|first name|last name|also|another|above|besides|any|which one|what year was the first|whom)\b",q,re.I):
            continue
        if re.match("^(Who|Where)",q) and not re.match(r"(?:the )?[A-Z]",a):
            continue
        if len(a.split())==1 and a.islower() and len(a)<=3:
            continue
        if q.lower().startswith("how many") and not re.search(r"\d|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|twelve|hundred|thousand)\b",a,re.I):
            continue
        if re.match(r"^(?:When|In (?:what|which) year)",q) and not re.search(r"\d",a):
            continue
        pairs.append((len(common)/max(1,len(words(q)))+min(n,3)/10, i,q,a,e,qa["id"]))
    selected = []
    for row in sorted(pairs,reverse=True):
        if any(row[1]==x[1] or row[3].lower() in x[3].lower() or x[3].lower() in row[3].lower() for x in selected):
            continue
        selected.append(row)
    return sorted(selected,key=lambda x:x[1])


def extract():
    for name in ("dev-squad.json","squad.json"):
        for article in json.loads((root/name).read_bytes())["data"]:
            subject = unquote(article["title"])
            if subject not in subjects:
                continue
            for raw in article["paragraphs"]:
                text = raw["context"].strip()
                if not 52<=len(text.split())<=195 or avoid.search(text) or badstart.match(text):
                    continue
                if not text[0].isupper() or not text.endswith(".") or '"' in text or text.count("(")>2:
                    continue
                rows = candidates(text,raw["qas"])
                if len(rows)>=2:
                    yield dict(title=subject,text=text,items=rows,source=name)


if __name__=="__main__":
    rows = list(extract())
    print(len(rows),Counter(r["source"] for r in rows),len(set(r["title"] for r in rows)))
    print(Counter(subjects[r["title"]] for r in rows))
    (root/"evidence-candidates.json").write_text(json.dumps(rows),encoding="utf8")
