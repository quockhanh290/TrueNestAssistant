import sqlite3,json,sys,re,unicodedata
sys.stdout.reconfigure(encoding='utf-8')
def un(s):
    s=unicodedata.normalize('NFD',s.lower().replace('đ','d'))
    return ''.join(ch for ch in s if unicodedata.category(ch)!='Mn')
EMO=re.compile(r'^[^\w\(\[\"“#@+₫$]+',re.U)
PHONE=re.compile(r'(\+?\d[\d\s.\-()]{7,}\d)')
CONTACT=re.compile(r'zalo|whats\s?app|telegram|viber|wechat|kakao|\bline id|e-?mail|hotline|\bcontact|liên hệ|lien he|inbox|\bcall\b|gọi|join (my|our)|https?:|www\.|t\.me|\.com\b|\.vn\b|\.homes|@\w|facebook|fanpage|follow|\bdm\b|nhắn tin|\btel\b|\bsdt\b|\bphone\b|\bmobile\b|booking via|book now|đặt phòng|view(ing)? (by )?appointment|schedule (a )?(viewing|visit)|hẹn xem',re.I)
MONEY=re.compile(r'(\d[\d.,]*\s*(vnd|vnđ|đ\b|₫|usd|\$|tr\b|triệu|million|m\b|k\b|nghìn)|₫|\bprice\b|\brent(al)?\b(?!.*\b(for|in)\b)|\bgiá\b|/\s*(month|tháng|mo|night|đêm)|per month|deposit|cọc|đặt cọc|\bfee\b|phí)',re.I)
TITLE=re.compile(r'for rent|cho thuê|cho thue|for lease|📢|available for rent',re.I)
SPEC=re.compile(r'\b\d+\s*[-–]?\s*(bed|br\b|bedroom|bath|wc|toilet|phòng|pn\b|ensuite|en-suite|story|storey|floor|tầng)|\b(studio|[0-9]+pn)\b|\d+\s*(m2|m²|sqm|m\b)|land area|diện tích|frontage|bedrooms?|bathrooms?|phòng ngủ|phòng tắm',re.I)
LOC=re.compile(r'^(location|address|địa chỉ|vị trí|khu vực|area)\s*[:：]',re.I)
AVAIL=re.compile(r'available|vào ở|ở ngay|move-?in date|trống|ready from|from (early|mid|end)|nhận phòng|dọn vào',re.I)
LABEL=re.compile(r'[:：]\s*$')
MINL=re.compile(r'lease|hợp đồng|contract|minimum|tối thiểu|short-term|long-term|term\b|tháng trở lên|months?\b',re.I)
PET=re.compile(r'\bpets?\b|thú cưng|chó|mèo|\bdog|\bcat\b',re.I)
FOR=re.compile(r'foreign|chinese|korean|tenants? (are )?welcome|người nước ngoài|visa|passport|legal documents',re.I)
COST=re.compile(r'electric|điện|water|nước|management|quản lý|internet|wifi|parking|gửi xe|xe máy|motorbike|utilities? (not )?included|service charge|cleaning|dọn',re.I)
FURN=re.compile(r'furnish|nội thất|noi that|move-?in ready|bring (your )?suitcase|xách vali',re.I)
FLOOR=re.compile(r'\b(\d+(st|nd|rd|th)?|ground|top)\s*floor|tầng\s*\d|floor\s*\d|lầu',re.I)
BOILER=re.compile(r'^\d+ phòng ngủ \d+ phòng tắm|^property id|^unit\s*:',re.I)
HDR=re.compile(r'^(house |apartment |property |key )?(features?|highlights?|details?|why you|terms|policy|information|suitable for|status|layout|setup|rental details|amenities|specifications?)',re.I)
MOVEIN=re.compile(r'move[- ]?in|ready to (use|live)|vacant|immediate',re.I)
def words(s): return set(re.findall(r'[a-z0-9]{3,}',un(s)))
def parsed_terms(p):
    t=[]
    for k in('street','district','ward','building_name'):
        v=p.get(k)
        if v:
            v=re.sub(r'^(đường|duong|phường|quận)\s+','',str(v),flags=re.I)
            t.append(un(v))
    return [x for x in t if len(x)>3]
def clean(s):
    s=unicodedata.normalize('NFKC',s)
    s=s.replace('**','').replace('__','').replace('`','')
    s=re.sub(r'^\s*(?:[-•*·▪●]+|\d+[.)])\s*','',s)
    s=EMO.sub('',s.strip()); s=re.sub(r'[\u200d\ufe0f]','',s)
    return s.strip(' -–—|')
EMOSPLIT=re.compile('(?=[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50\u2705\u274C\u20AB])')
def segs(raw):
    out=[]
    for ln in raw.split('\n'):
        for part in EMOSPLIT.split(ln):
            if len(part)>110: out.extend(re.split(r'\s+[-\u2013]\s+|\s{2,}|(?<=[.!?])\s+(?=[A-Z])',part))
            else: out.append(part)
    return out
def filt(raw,p):
    keep=[];seen=set()
    terms=parsed_terms(p)
    hl=[words(str(x)) for x in (p.get('highlights') or [])]
    am=[words(str(x)) for x in (p.get('amenities') or [])]
    for ln in segs(raw):
        l=clean(ln)
        if len(re.sub(r'\W','',l))<4: continue
        n=un(l)
        if CONTACT.search(l) or PHONE.search(l) or re.search(r'(^|\s)@\w',l): continue
        if l.startswith('#') or re.search(r'#\w+\s+#\w+',l): continue
        if LABEL.search(l) and len(l.split())<=5: continue
        if len(re.sub(r'[\W\d_]','',l))<3: continue
        if TITLE.search(l): continue
        if BOILER.search(l): continue
        if HDR.search(l) and len(l.split())<=5: continue
        L=[ch for ch in l if ch.isalpha()]
        if len(L)>=10 and sum(ch.isupper() for ch in L)/len(L)>=.7: continue
        if MOVEIN.search(l) and len(l.split())<=8: continue
        if LOC.search(l): continue
        if MONEY.search(l): continue
        if SPEC.search(l) and len(l.split())<=9: continue
        if p.get('available_from') or p.get('availability_note'):
            if AVAIL.search(l) and len(l.split())<=8: continue
        if (p.get('deposit_months') or p.get('min_lease_months') or p.get('lease_type')) and MINL.search(l) and len(l.split())<=8: continue
        if (p.get('pet_policy') or p.get('pet_friendly') is not None) and PET.search(l) and len(l.split())<=8: continue
        if p.get('foreigner_ok') is not None and FOR.search(l) and len(l.split())<=10: continue
        if any(p.get(k) for k in('electricity_price','electricity_unit','water_price','water_unit','management_fee')) and COST.search(l) and re.search(r'\d',l): continue
        if p.get('furnishing') and FURN.search(l) and len(l.split())<=6: continue
        if p.get('floor_number') is not None and FLOOR.search(l) and len(l.split())<=6: continue
        if any(t in n for t in terms) and len(l.split())<=10: continue
        w=words(l)
        if w and any(len(w&h)/len(w)>=.6 for h in hl+am if h): continue
        if n in seen: continue
        seen.add(n); keep.append(l)
    return '\n'.join(keep)
def summ(p):
    keys=['price_vnd','property_type','bedrooms','bathrooms','area_m2','street','district','ward','building_name','furnishing','available_from','deposit_months','min_lease_months','pet_policy','foreigner_ok','highlights','amenities']
    return '; '.join(f'{k}={p[k]}' for k in keys if p.get(k) not in(None,'',[]))
def phoneleak(t):
    return bool(re.search(r'\d[\d\s.\-]{7,}\d',t) or re.search(r'@\w|https?:|www\.|t\.me|zalo|whats\s?app|telegram',t,re.I))
if __name__=='__main__':
    c=sqlite3.connect('file:C:/tmp/rid_testdb/rid_test.db?mode=ro',uri=True)
    rows=c.execute('select id,raw_text,parsed from tg_listings where length(raw_text)>200 order by id').fetchall()
    n=len(rows);pick=[rows[int(i*n/50)] for i in range(50)]
    out=[];en=0
    VI=re.compile(r'[ăâêôơưđàáảãạèéẻẽẹìíỉĩịòóỏõọùúủũụỳýỷỹỵ]|\b(cho thuê|phòng|căn hộ|nội thất|liên hệ)\b',re.I)
    for i,(id_,raw,ps) in enumerate(pick,1):
        p=json.loads(ps);f=filt(raw,p)
        vi=len(VI.findall(raw))>=8
        en+= (not vi)
        out.append(f'## {i}. {id_}  [{"VI" if vi else "EN"}]  LEAK={phoneleak(f)}\n### TIN GỐC\n```\n{raw}\n```\n### PHẦN CÒN LẠI\n```\n{f}\n```\n### PARSED\n{summ(p)}\n')
    open(sys.argv[1],'w',encoding='utf-8').write('\n'.join(out))
    print('EN',en,'VI',50-en,'leaks',sum('LEAK=True' in o for o in out))
