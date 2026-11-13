import sys,os,tempfile,json
sys.path.insert(0,'D:/TrueNest/TrueNestAssistant'); os.chdir('D:/TrueNest/TrueNestAssistant')
import config
config.DB_PATH=os.path.join(tempfile.mkdtemp(),'t.db')
config.TRANSLATION_ENABLED=True
import translate, post_template
from db.post_lang import vietnamese_word_count, translation_succeeded, TranslationFailed
sys.stdout.reconfigure(encoding='utf-8')
S=[
 ("thường",{"property_type":"apartment","bedrooms":2,"bathrooms":2,"building_name":"Azura","street":"Đường Trần Hưng Đạo","ward":"An Hải Bắc","district":"Sơn Trà","price_vnd":15000000,"area_m2":75,"furnishing":"full","amenities":["Hồ bơi","Phòng gym","Sân thượng ngắm pháo hoa","Máy lọc nước RO"],"description":"Căn hộ view sông Hàn, ban công rộng, gần cầu Rồng và chợ Hàn. Chủ nhà dễ tính, cho nuôi thú cưng nhỏ. Điện nước giá dân."}),
 ("dài+sđt",{"property_type":"house","bedrooms":3,"bathrooms":3,"street":"Nguyễn Văn Thoại","ward":"Bắc Mỹ Phú","district":"Ngũ Hành Sơn","price_vnd":22000000,"area_m2":120,"furnishing":"basic","amenities":["Sân để xe hơi","Bếp đầy đủ"],"description":"Nhà nguyên căn 3 tầng trong hẻm ô tô, cách biển Mỹ Khê 5 phút đi bộ. Có sân để xe, bếp đầy đủ, máy giặt riêng. Hợp đồng tối thiểu 6 tháng, đặt cọc 1 tháng. Liên hệ 0905123456 để xem nhà."}),
 ("từ địa phương",{"property_type":"studio","bedrooms":0,"bathrooms":1,"building_name":"Mường Thanh","ward":"Phước Mỹ","district":"Sơn Trà","price_vnd":7000000,"area_m2":32,"furnishing":"full","amenities":["Giặt sấy chung","Bảo vệ 24/7"],"description":"Studio mới toanh, thoáng mát, sạch sẽ, giờ giấc tự do, không chung chủ, có bảo vệ, thang máy, để xe miễn phí, gần phố An Thượng nhiều quán xá."}),
]
out=[]
assert translate._anthropic('Hồ bơi','en')
for name,p in S:
  for lang in ('en','ko','zh','ru'):
    try:
      t=post_template.build_post(p,lang,translator=translate.translate)
      t=t if isinstance(t,str) else json.dumps(t,ensure_ascii=False)
      print(f"=== {name} {lang} ok viet={vietnamese_word_count(t)}\n{t}\n")
      out.append((name,lang,'ok',vietnamese_word_count(t)))
    except TranslationFailed:
      print(f"=== {name} {lang} FAILED\n"); out.append((name,lang,'FAILED',None))
for lang,txt in (('vi',"Sea-view apartment near My Khe beach, two bedrooms, fully furnished, pets welcome."),('vi',"Уютная квартира рядом с пляжем, две спальни, полностью меблирована.")):
    r=translate.translate(txt,'vi',source_lang='en' if txt[0]=='S' else 'ru'); print('=== to vi:',r,'\n')
print(out)
print('cost',getattr(translate,'_session_cost',None))
