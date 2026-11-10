"""Match each 'lost' (not on card) feature of the holdout-7 grade to the raw model features of the diag runs."""
import json, re, sys, collections, unicodedata
D = 'D:/TrueNest/TrueNestDESCFIX4/.coord/descfix4/diag/'
H = 'D:/TrueNest/TrueNestAssistant/.coord/rawdesc/holdout-7/'
def fold(t):
    t = unicodedata.normalize('NFD', t or '').replace('đ', 'd').replace('Đ', 'd')
    t = ''.join(c for c in t if unicodedata.category(c) != 'Mn').casefold()
    return ' ' + re.sub(r'[\W_]+', ' ', t).strip() + ' '
M = {  # (blind item, grader label) -> folded regex on model "vi"
 ('01','không gian rộng rãi'):r' rong ', ('03','yên tĩnh'):r'yen tinh|yen binh|tinh lang',
 ('07','TV'):r' tv | tivi ', ('07','căn mới'):r'(can|nha|can ho) moi| moi 100| moi hoan toan| moi xay',
 ('07','dọn vệ sinh/thay ga hằng tuần'):r've sinh|don dep|thay ga|ga giuong',
 ('10','căn mới'):r'(can|nha|can ho) moi| moi 100| moi hoan toan| moi xay', ('11','hiện đại'):r'hien dai',
 ('13','thoải mái'):r'thoai mai', ('14','tiện ích quanh'):r'tien ich', ('15','yên bình'):r' yen ',
 ('19','chỉ nhận khách Việt'):r' viet ', ('19','phòng ngủ khép kín'):r'khep kin',
 ('20','gần sông Hàn'):r'song han', ('20','không thang máy'):r'thang may', ('20','phù hợp 2 người'):r' 2 nguoi|hai nguoi|cap doi',
 ('20','đồ nấu ăn'):r'nau an|dung cu bep|do bep|dung cu nau', ('24','an ninh'):r'an ninh|an toan', ('24','yên tĩnh'):r' yen ',
 ('25','khách quốc tế'):r'quoc te|nuoc ngoai', ('25','riêng tư/tinh tế'):r'rieng tu|tinh te',
 ('26','hiện đại'):r'hien dai', ('26','nội thất chất lượng cao'):r'chat luong|cao cap', ('26','rộng rãi'):r' rong ',
 ('27','hiện đại'):r'hien dai', ('28','chuyên gia'):r'chuyen gia', ('28','người nước ngoài'):r'nuoc ngoai',
 ('28','riêng tư thư giãn'):r'rieng tu|thu gian', ('28','tiện ích quanh'):r'tien ich', ('28','vị trí thuận tiện'):r'thuan tien|thuan loi',
 ('30','sofa'):r'sofa', ('30','tầm nhìn thoáng'):r'tam nhin|view', ('30','ánh sáng tự nhiên'):r'anh sang',
 ('33','vị trí thuận tiện'):r'thuan tien|thuan loi', ('35','wifi'):r'wifi|internet', ('36','gần biển Mỹ Khê'):r' bien|my khe',
 ('40','cả tầng riêng'):r'tang rieng|ca tang|nguyen tang|toan bo tang', ('40','luxury'):r'sang trong|cao cap|luxury',
 ('41','đẳng cấp'):r'dang cap|sang trong|cao cap', ('42','an toàn'):r'an toan|an ninh', ('42','cao cấp'):r'cao cap|sang trong',
 ('42','căn mới'):r'(can|nha|can ho) moi| moi 100| moi hoan toan| moi xay', ('42','hiện đại'):r'hien dai', ('42','sauna'):r'xong hoi|sauna',
 ('42','yên tĩnh'):r' yen ', ('43','sẵn sàng dọn vào'):r'don vao', ('47','ban công'):r'ban cong', ('47','gần biển'):r' bien ',
 ('48','khách Trung Quốc'):r'trung quoc', ('48','khách nước ngoài'):r'nuoc ngoai', ('48','sẵn sàng dọn vào'):r'don vao',
 ('49','đẹp'):r' dep ', ('52','chuyên gia'):r'chuyen gia', ('52','dân làm việc từ xa'):r'tu xa|lam viec',
 ('52','người nước ngoài'):r'nuoc ngoai', ('52','sang trọng'):r'sang trong|cao cap', ('54','phù hợp quán cà phê'):r'ca phe|kinh doanh',
 ('55','luxury'):r'sang trong|cao cap|luxury', ('57','cao cấp'):r'cao cap|sang trong', ('57','view thoáng'):r'view|tam nhin',
 ('58','bãi đỗ xe'):r'do xe|dau xe|bai xe|de xe', ('58','khu vui chơi'):r'vui choi', ('58','sân vườn'):r'vuon',
 ('58','villa 2 tầng có sẵn'):r'2 tang|hai tang|co san', ('59','phong cách'):r'phong cach', ('59','sẵn sàng dọn vào'):r'don vao',
 ('59','vị trí chiến lược'):r'chien luoc',
}
CAT = {}
key = json.load(open(H + 'key.json', encoding='utf8'))
id2n = {v['id']: n for n, v in key.items()}
for l in open(H + 'grade/features_lost.jsonl', encoding='utf8'):
    x = json.loads(l)
    if not x['on_card']: CAT[(x['item'], x['feature'])] = x['cat']
assert set(CAT) <= set(M), set(CAT) - set(M)
mode = sys.argv[1]
res = collections.Counter(); bycat = collections.defaultdict(collections.Counter); detail = []
for run in (1, 2, 3):
    rows = {id2n[r['id']]: r for r in map(json.loads, open(D + f'{mode}_run{run}.jsonl', encoding='utf8'))}
    for (n, lab), cat in sorted(CAT.items()):
        rx = re.compile(M[(n, lab)])
        hits = [f for f in rows[n]['feats'] if f['vi'] and rx.search(fold(f['vi']))]
        if any(f['verdict'] == 'kept' for f in hits): v = 'kept'
        elif hits: v = 'drop:' + hits[0]['verdict']
        else: v = 'absent'
        res[v] += 1; bycat[cat][v.split(':')[0] if v != 'absent' else v] += 1
        if v.startswith('drop'):
            detail.append((n, lab, run, v, hits[0]['vi'], hits[0]['quote']))
print(mode, 'observations', sum(res.values()), dict(res.most_common()))
for c, cc in bycat.items(): print('  ', c, dict(cc))
for d in detail: print('   ', d)
