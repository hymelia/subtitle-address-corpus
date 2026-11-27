"""Study a bounded, aligned prefix of the official OPUS Moses archive."""
import argparse
import collections
import csv
import hashlib
import json
import random
import re
import struct
import unicodedata
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
URL = "https://object.pouta.csc.fi/OPUS-OpenSubtitles/v2024/moses/en-zh_CN.txt.zip"
ETAG = "daa79d4f20c95f4acaeeb2d40900023b"
FRAME = 200_000
TERMS = r"sir|ma['’]am|madam|honey|darling|sweetheart|buddy|dude|pal|mate"
TITLE = r"(?:Mr|Mrs|Ms|Miss|Dr)\.?\s+[A-Z][a-zA-Z'’-]+"
EDGE = re.compile(rf"^(?P<head>{TERMS}|{TITLE})\s*,\s*(?P<body>[^,].+)$|^(?P<tailbody>.+?),\s*(?P<tail>{TERMS}|{TITLE})[.!?…]+$", re.I)
HAN = re.compile(r"[\u3400-\u9fff]")
LEXICON = {
    "sir":r"先生|長官|长官|閣下|阁下|爵士|老爺|老爷",
    "ma'am":r"女士|夫人|太太|小姐|長官|长官",
    "madam":r"女士|夫人|太太|小姐",
    "honey":r"親愛的|亲爱的|寶貝|宝贝|甜心|心肝",
    "darling":r"親愛的|亲爱的|寶貝|宝贝|甜心|心肝",
    "sweetheart":r"親愛的|亲爱的|寶貝|宝贝|甜心|心肝",
    "buddy":r"伙計|伙计|夥計|兄弟|哥們|哥们|老兄|哥兒們|老弟|老哥",
    "dude":r"伙計|伙计|夥計|兄弟|哥們|哥们|老兄|哥兒們|老弟|老哥",
    "pal":r"伙計|伙计|夥計|哥們|哥们|兄弟|老兄|老弟",
    "mate":r"伙計|伙计|夥計|哥們|哥们|兄弟|老兄|老弟",
    "title":r"先生|女士|太太|夫人|小姐|醫生|医生|博士|大夫",
}
GENERAL = r"朋友|小朋友|這位|这位|這位朋友|这位朋友|客人"
SUB = r"大人|同志|老闆|老板|師傅|师傅|大哥|小子|孩子|混蛋|笨蛋|傻瓜|哥哥|姐姐|弟弟|妹妹|媽媽|妈妈|爸爸|老婆|老公|孩子們|孩子们|少爺|少爷|隊長|队长|警官|教練|教练|陛下"
REFORM = r"您|各位|你們|你们|你|妳"
PUBLIC_FORMS = set(re.findall(r"[\u3400-\u9fff]+", "|".join(LEXICON.values())+"|"+GENERAL+"|"+SUB+"|"+REFORM))


def prefix(path, expected, size=FRAME):
    blob = path.read_bytes()
    header = struct.unpack_from("<4s5H3I2H", blob)
    assert header[0] == b"PK\x03\x04" and header[3] == 8
    assert blob[30:30+header[-2]].decode() == expected
    stream = zlib.decompressobj(-15).decompress(blob[30+header[-2]+header[-1]:])
    lines = stream.split(b"\n", size)
    if len(lines) <= size:
        raise ValueError(f"{expected}: only {len(lines)-1} complete lines")
    return [line.rstrip(b"\r").decode("utf-8") for line in lines[:size]]


def candidate(en):
    x = EDGE.fullmatch(en.strip())
    if not x:
        return None
    term = x["head"] or x["tail"]
    body = x["body"] or x["tailbody"]
    normalized = term.lower().replace("’","'")
    key = normalized if normalized in LEXICON else "title"
    if key == "title" and not re.fullmatch(TITLE,term):
        return None
    group = "title" if key == "title" else "formal" if key in {"sir","ma'am","madam"} else "affection" if key in {"honey","darling","sweetheart"} else "familiar"
    return key, term, body, group


def classify(zh, key, revision=True):
    s = re.sub(r"\s+", "", unicodedata.normalize("NFKC", zh)).strip("。.!?！？，,")
    patterns = [("direct", LEXICON[key]), ("general",GENERAL), ("substitute",SUB)]
    for label,pat in patterns:
        if key=="title" and label=="direct":
            match=re.search(r"(?:^|[,。!?])(?:[\u3400-\u9fff·]{1,8})?("+pat+r")(?=$|[,。!?])",s)
        else:
            match = re.search(pat,s) if not revision else re.search(r"(?:^|[,。!?])("+pat+r")(?=$|[,。!?])",s)
        if match:
            return label, match.group(1) if match.lastindex else match.group(0)
    if revision:
        honorific = re.search(r"(?<!令)您",s)
        if honorific:
            return "reformulate", "您"
        if any(re.search(pat,s) for _,pat in patterns):
            return "uncertain",""
    return "omit",""


# Independent dialogue anchors test the clause outside the vocative.
ALIGN = [
    (r"\bthank(?:s| you)\b",r"謝|谢"), (r"\bsorry\b",r"抱歉|對不起|对不起|不好意思"),
    (r"\bgood morning\b",r"早安|早上好|早晨好|早啊"), (r"\bgood night\b",r"晚安"),
    (r"\bgood evening\b",r"晚上好|晚安"), (r"\b(?:bye|goodbye|so long)\b",r"再見|再见|回見|回见|告辭|告辞"),
    (r"\b(?:sit down|have a seat)\b",r"坐"), (r"\bcome in\b",r"進|进"),
    (r"\bcome here\b",r"過來|过来"), (r"\bwait\b",r"等|慢著|慢着"),
    (r"\b(?:hello|hi)\b",r"你好|您好|哈囉|哈啰|哈罗|喂|嗨"),
    (r"\bi love you\b",r"愛你|爱你"), (r"\b(?:no|not)\b",r"不|沒|没|無|无|別|别"),
    (r"\bwhat\b",r"什[麼么]|啥"), (r"\bwhy\b",r"為什[麼么]|为什么|何故|幹嘛|干嘛"),
    (r"\bwhere\b",r"哪[裡里兒儿]?|何處|何处"), (r"\bhow (?:much|many|long)\b",r"多少|多久|多長|多长|幾|几"),
    (r"\bhow\b",r"怎[麼么]|如何"), (r"\b(?:sleep|bed)\b",r"睡|床"), (r"\b(?:call|phone)\b",r"電話|电话|來電|来电"),
    (r"\b(?:speak|say|said|tell|told|talk)\b",r"說|说|告訴|告诉|講|讲|談|谈"),
    (r"\b(?:drink|tea|coffee)\b",r"喝|茶|咖啡|酒"), (r"\b(?:look|see|saw|seen)\b",r"看|見|见"),
    (r"\b(?:money|dollars)\b",r"錢|钱|美元|美金|塊|块"), (r"\b(?:father|dad)\b",r"父|爸|爹"),
    (r"\b(?:mother|mom)\b",r"母|媽|妈|娘"), (r"\b(?:car|taxi)\b",r"車|车"),
    (r"\b(?:boy|child|children|kid|son|daughter)\b",r"孩子|兒|儿|女"), (r"\b(?:war|battle)\b",r"戰|战"),
    (r"\b(?:book|read)\b",r"書|书|讀|读"), (r"\b(?:house|room|home)\b",r"家|屋|房|室"),
    (r"\b(?:door|gate)\b",r"門|门"), (r"\b(?:time|hours?|minutes?)\b",r"時|时|分|鐘|钟"),
    (r"\b(?:help)\b",r"幫|帮|助"), (r"\b(?:stop)\b",r"停|住手|別|别"),
    (r"\b(?:please)\b",r"請|请|拜托"), (r"\b(?:listen|hear)\b",r"聽|听|聞|闻"),
    (r"\b(?:letter|note)\b",r"信|便條|便条"), (r"\b(?:understand|know|knew)\b",r"懂|知道|曉|晓|明白"),
    (r"\b(?:congratulations|congratulate)\b",r"恭喜|祝賀|祝贺"),
    (r"\b(?:glad|pleased|happy)\b",r"高興|高兴|開心|开心"),
    (r"\b(?:right|correct)\b",r"對|对|正是|沒錯|没错"),
    (r"\b(?:true|really|truth)\b",r"真|確實|确实"),
    (r"\b(?:good day|good afternoon)\b",r"日安|再見|再见|午安|下午好"),
    (r"\b(?:go away|get out|leave me)\b",r"走開|走开|出去|滾|滚"),
    (r"\b(?:dead|die|died)\b",r"死|去世"),(r"\b(?:marry|wedding)\b",r"結婚|结婚|婚禮|婚礼"),
    (r"\b(?:doctor|hospital)\b",r"醫生|医生|醫院|医院"),
]
COMPILED = [(re.compile(en,re.I),re.compile(zh)) for en,zh in ALIGN]
PILOT_SELECTION = {
    "direct": [3,13,14,15,16,18,19,21,24,26,27,30,33,34,35,38,41,42,43,45,49,50,51,54,57,58,61,62,67,69,70,72,78,79,80,82,88,89,90,91,93,95,96,97,99],
    "omit": [4,5,68,83,85],
    "substitute":[47],
    "alignment": [7,10,20,28,53,59,74,76,77,84,94],
    "contamination": [9,32,40,48,71,75,92,98],
}
EXCLUSIONS = {
    2637:"Target joins two speakers and adds a different address.",
    3393:"Target includes a separate proposition about searching for hours.",
    156711:"Target lacks the requested action and changes the proposition.",
    18970:"Target adds a separate proposition about bossing other people.",
    65856:"Target contains a damaged or unrelated continuation.",
    195067:"Question proposition changes from rationale to action.",
    80641:"Target changes the directional instruction to opening a door.",
    43159:"Target turns an affirmative discourse marker into a question and adds unrelated material.",
    180249:"The source is a question about drink; the target asserts drunkenness.",
    138419:"Ending within five minutes becomes a delivery promise.",
    28349:"The Chinese row combines a reading question and unrelated dialogue; the vocative boundary is unresolved.",
    181938:"The Chinese row includes two greetings to two different addressees.",
    114886:"The Chinese row includes an additional apology.",
    62174:"President is an office title here, not a personal name after Mr.",
    155158:"Philanthropist denotes an occupation or ironic description here, not a surname.",
    111770:"Handcuff and watch denote different objects.",
    97446:"The Chinese row adds a separate proposition before the matched utterance.",
    97216:"The Chinese row includes a separate command and another address.",
    72204:"Mayor is an office title rather than a personal name.",
    95954:"Chinese row duplicates the address and includes English dialogue.",
    57941:"Opening evening greeting is replaced by a good-night leave-taking; context is unavailable.",
}
ADJUDICATIONS = {
    141276: ("substitute",""), # The bare surname replaces the title-plus-name frame.
    73324: ("substitute","船长"), # A specific occupation replaces a standalone honorific.
}
PUBLIC_FORMS.add("船长")
FINAL_AUDIT_EXCLUSIONS = {
    143196:"The target adds an independent question to the aligned assertion.",
    67370:"The target drops the named group central to the instruction.",
    122821:"The doctor's disbelief becomes a comment about immaturity.",
    142054:"The target phrasing can be read as a different question.",
    87522:"An unexplained numeric prefix contaminates the target.",
    82787:"The target introduces an unrelated instruction before the matched clause.",
}


def refined(row):
    raw = row["target_text"]
    en = row["source_text"]
    key = row["english_key"]
    if row["line"] in EXCLUSIONS:
        return "inspection_exclusion",""
    if row["line"] in ADJUDICATIONS:
        return ADJUDICATIONS[row["line"]]
    if re.search(r"[A-Za-z]{2,}\s+[A-Za-z]{2,}\s+[A-Za-z]{2,}",raw):
        return "bilingual_or_contaminated_target",""
    clean_en = re.sub(r"[\W_]+"," ",en.lower()).strip()
    clean_zh = re.sub(r"[\W_]+"," ",raw.lower()).strip()
    if len(clean_en.split())>=3 and clean_en in clean_zh:
        return "bilingual_or_contaminated_target",""
    if re.search(r"(?:^|\s)[-–—].{3,}[-–—]",en) or re.search(r"[!?…]\s*[-–—]",en) or re.search(r"[。！？.!?]\s*[-–—]",raw):
        return "multiple_turns",""
    pick = candidate(en)
    body = pick[2]
    if key == "title" and re.search(r"(?:meet|refer to .* as|name is|called|this is|known as|call (?:him|her))\s*$",body,re.I):
        return "referential_title",""
    if re.search(r"[,，]\s*(?:"+TERMS+r"|"+TITLE+r")\b",body,re.I) or re.search(r"[.!?]\s+(?:[A-Z]|-)",re.sub(r"\b(?:Mr|Mrs|Ms|Dr|St)\.","",body)):
        return "multiple_or_unstable_clauses",""
    anchors = sum(bool(a.search(body) and b.search(raw)) for a,b in COMPILED)
    # Generic negation alone is too weak to corroborate an alignment.
    if anchors and (re.search(r"\b(?:no|not)\b",body,re.I) and re.search(r"不|沒|没|無|无|別|别",raw)):
        anchors-=1
    edges = re.sub(r"^[\s\-–—]+|[\s。.!?！？，,]+$","",raw)
    en_title = re.match(r"(?i)^(mrs|mr|ms|miss|dr)\b\.?",row["term"])
    direct = LEXICON[key]
    if key=="title":
        direct={"mr":"先生","mrs":"夫人|太太","ms":"女士|小姐","miss":"小姐","dr":"醫生|医生|博士|大夫"}[en_title[1].lower()]
    # Subtitle spaces can delimit an address where no comma is transcribed.
    sep = r"[\s,，。.!?！？:：]+"
    if key=="title" and anchors:
        standalone=re.search(rf"(?:^|{sep})({direct})(?=$|{sep})",edges)
        # A Latin name separated by whitespace can still be part of the title.
        if standalone and not re.search(r"[A-Za-z]\s*$",edges[:standalone.start()]):
            return "general",standalone.group(1)
    for code,pat in [("direct",direct),("general",GENERAL),("substitute",SUB+("|"+LEXICON["title"] if key=="title" else ""))]:
        if key=="title" and code in {"direct","substitute"}:
            hit=re.search(rf"(?:^|{sep})(?:[\u3400-\u9fffA-Za-z·]{{1,10}}?)?({pat})(?=$|{sep})",edges)
            if not hit and code=="direct" and anchors:
                hit=re.search(rf"^([\u3400-\u9fffA-Za-z·]{{1,5}}?)({pat})|({pat})$",edges)
                if hit:
                    return "direct",hit.group(2) or hit.group(3)
        else:
            hit=re.search(rf"(?:^|{sep})({pat})(?=$|{sep})",edges)
        if hit and anchors:
            return code,hit.group(1)
    if not anchors:
        return "no_independent_dialogue_anchor",""
    union = "|".join(dict.fromkeys([*LEXICON.values(),GENERAL,SUB]))
    if re.search(union,edges) or re.search(r"[,，\s](?:嘿|喂|嗨|哎|欸)$",edges):
        return "unresolved_address_or_boundary",""
    if "您" in edges and key in {"sir","ma'am","madam","title"} and not re.search(r"\b(?:you|your|yours|yourself)\b",body,re.I):
        return "substitute","您"
    if "您" in edges and key in {"sir","ma'am","madam","title"}:
        return "ambiguous_pronominal_correspondence",""
    return "omit",""


def analyze(folder):
    a=prefix(folder/"en.bin","OpenSubtitles.en-zh_CN.en")
    b=prefix(folder/"zh.bin","OpenSubtitles.en-zh_CN.zh_CN")
    rows, counts, rejected = [],collections.Counter(),[]
    seen=set()
    for i,(en,zh) in enumerate(zip(a,b,strict=True),1):
        pick=candidate(en)
        if not pick:
            continue
        counts["edge_candidates"]+=1
        key,term,body,group=pick
        normalized=tuple(re.sub(r"[^\w]","",unicodedata.normalize("NFKC",x)).casefold() for x in (en,zh))
        han_count=len(HAN.findall(zh))
        category,anchor=classify(zh,key)
        reason=""
        if candidate(body) or re.search(r"\b(?:dear|hello)\s+"+TERMS+r"\b",body,re.I):
            reason="multiple_or_nested_addresses"
        elif not 2<=len(body.split())<=20 or not 3<=han_count<=48 or len(zh)>100 or re.search(r"<|>|https?://|\b\S+@\S+|\d[\d -]{7,}\d|♪",en+zh):
            reason="length_language_or_markup"
        elif re.search(r"\b(?:fuck\w*|shit\w*|bitch\w*|rape|suicide|asshole\w*)\b",en,re.I):
            reason="excluded_sensitive_term"
        elif normalized in seen:
            reason="duplicate_pair"
        if reason:
            counts[reason]+=1; rejected.append((i,reason)); continue
        seen.add(normalized)
        rows.append(dict(id=f"os24-{i}",line=i,source_text=en,target_text=zh,term=term,english_key=key,
                         source_structure=group,category=category,anchor=anchor,human_checked="no",
                         source_url=URL,target_url=URL,license="OPUS archive notice; text withheld from public package"))
    return rows,counts,rejected


def sample(rows,n,seed):
    return random.Random(seed).sample(sorted(rows,key=lambda r:r["line"]),min(n,len(rows)))


def write(path,payload):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8",newline="\n")


def main():
    p=argparse.ArgumentParser()
    p.add_argument("inputs",type=Path)
    p.add_argument("--pilot",action="store_true")
    args=p.parse_args()
    rows,counts,rejected=analyze(args.inputs)
    print(dict(counts),len(rows),collections.Counter(r["source_structure"] for r in rows),collections.Counter(r["category"] for r in rows))
    if args.pilot:
        pilot=sample(rows,100,20261119)
        write(args.inputs/"pilot-private.json",pilot)
        for i,r in enumerate(pilot,1):
            print(i,r["line"],r["source_text"],"｜",r["target_text"],"｜",r["category"])
        print("Revised pool",collections.Counter(refined(r)[0] for r in rows))
        return
    pilot=sample(rows,100,20261119)
    audit={i:code for code,indexes in PILOT_SELECTION.items() for i in indexes}
    eligible=[]
    for row in rows:
        if row["line"] in {p["line"] for p in pilot}:
            reason="held_out_pilot"
        else:
            code,anchor=refined(row)
            if code in {"direct","omit","general","substitute"}:
                eligible.append({**row,"category":code,"anchor":anchor})
                continue
            reason=code
        counts[reason]+=1
        rejected.append((row["line"],reason))
    baseline=sample(eligible,550,2026)
    baseline_lines={r["line"] for r in baseline}
    reserve=sample([r for r in eligible if r["line"] not in baseline_lines],len(eligible),202603)
    initial_review=sample(baseline,50,2027)
    initial_ids={r["id"] for r in initial_review}
    for row in eligible:
        if row["line"] in FINAL_AUDIT_EXCLUSIONS:
            rejected.append((row["line"],"final_audit_exclusion"))
            counts["final_audit_exclusion"]+=1
    eligible=[r for r in eligible if r["line"] not in FINAL_AUDIT_EXCLUSIONS]
    selected=[r for r in baseline+reserve if r["line"] not in FINAL_AUDIT_EXCLUSIONS][:550]
    selected_ids={r["id"] for r in selected}
    review=[r for r in initial_review if r["id"] in selected_ids]
    review+=sample([r for r in selected if r["id"] not in initial_ids],50-len(review),202704)
    pilot25=sample(pilot,25,2028)
    if len(selected)<500:
        raise ValueError("Fewer than 500 eligible rows")
    pilot_labels = {r["line"]:audit.get(i,"unclear") for i,r in enumerate(pilot,1)}
    m=dict(release="OpenSubtitles v2024 Moses en–zh_CN", acquisition_date="2026-11-19",
           source=URL,etag=ETAG, archive_bytes=594348923,
           ranges={"en.bin":[0,3999999],"zh.bin":[282152733,286652732]},
           range_sha256={name:hashlib.sha256((args.inputs/name).read_bytes()).hexdigest()
                         for name in ("en.bin","zh.bin")},
           frame_rows=FRAME, unique_candidates=len(rows), counts=dict(counts), eligible=len(eligible),
           selected=len(selected), unselected_eligible=len(eligible)-len(selected), review=len(review),
           seeds={"pilot":20261119,"codebook_pilot":2028,"sample":2026,"review":2027,"reserve":202603,"review_reserve":202704},
           review_ids=[r["id"] for r in review],
           pilot_screen=dict(collections.Counter(pilot_labels.values())),
           category=dict(collections.Counter(r["category"] for r in selected)),
           address_type=dict(collections.Counter(r["source_structure"] for r in selected)),
           audited_exclusions={**EXCLUSIONS,**FINAL_AUDIT_EXCLUSIONS}, audited_reclassifications=ADJUDICATIONS)
    print(json.dumps(m,ensure_ascii=False,indent=2))
    def public(r):
        anchor=r["anchor"] if r["anchor"] in PUBLIC_FORMS else ""
        return {**{k:r[k] for k in ("id","line","source_structure","category","human_checked","source_url")},
                "term":r["english_key"] if r["english_key"]!="title" else re.match(r"(?i)^(mrs|mr|ms|miss|dr)\b",r["term"])[1].lower(),
                "anchor":anchor, "direction":"unknown",
                "pair_sha256":hashlib.sha256((r["source_text"]+"\0"+r["target_text"]).encode()).hexdigest()}
    pub=list(map(public,selected))
    data=ROOT/"data"
    write(data/"manifest.json",m)
    write(data/"corpus.json",pub)
    (data/"corpus.js").write_text("window.DATASET = "+json.dumps({"rows":pub,"manifest":m},ensure_ascii=False)+";\n",encoding="utf-8")
    def sheet(path, header, body):
        with path.open("w",encoding="utf-8-sig",newline="") as file:
            writer=csv.writer(file)
            writer.writerow(header)
            writer.writerows(body)
    sheet(ROOT/"research/rejected.csv",["line","reason"],sorted(rejected))
    sheet(ROOT/"research/pilot100.csv",["line","type","baseline","ai_inspection","rule_after_revision"],
          [(r["line"],r["source_structure"],r["category"],pilot_labels[r["line"]],refined(r)[0]) for r in pilot])
    sheet(ROOT/"research/codebook-pilot25.csv",["line","type","baseline","ai_inspection","revised"],
          [(r["line"],r["source_structure"],r["category"],pilot_labels[r["line"]],refined(r)[0]) for r in pilot25])
    columns=["id","line","term","source_structure","category","anchor","human_checked","source_url"]
    sheet(ROOT/"research/human_review_sample.csv",columns+["source_text","target_text","verdict","corrected_category","notes"],
          [[*(public(r)[k] for k in columns),"","","","",""] for r in review])
    write(args.inputs/"private-subtitle-pairs.json",{
        "format":"opus-address-local-v1","manifest":m,
        "pairs":[{k:r[k] for k in ("id","source_text","target_text")} for r in selected]})
    sheet(args.inputs/"private-human-review.csv",columns+["source_text","target_text","verdict","corrected_category","notes"],
          [[*(public(r)[k] for k in columns),r["source_text"],r["target_text"],"","",""] for r in review])


if __name__=="__main__":
    main()
