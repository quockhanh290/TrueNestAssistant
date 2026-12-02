"""Bai dang da ngon ngu THAT cho man dung tay 'post': goi db.post_build.build_post_for_listing (cung ham mini app dung)
tren can mau Coral Bay Suites, use_translation=False (phan khung dich san theo mau, khong goi AI). Ghi src/post_real.json."""
import sys, os, tempfile, json, pathlib
R = pathlib.Path(__file__).resolve().parents[3]
sys.path[:0] = [str(R), str(R / 'webapp'), str(R / 'tests')]
import _layout  # noqa
from core import config
config.DB_PATH = os.path.join(tempfile.mkdtemp(), 'p.db')
import db
db.init_db()
from db.post_build import build_post_for_listing
P = dict(price_vnd=12_500_000, bedrooms=2, bathrooms=2, area_m2=68, floor=12, district='Sơn Trà', street='Võ Nguyên Giáp',
         building_name='Coral Bay Suites', property_type='apartment', deposit_months=1, furnished='full', pets_allowed=True,
         amenities=['pool', 'gym', 'elevator', 'balcony', 'washing_machine'], electricity_price=3500, water_price=100000)
out = {lg: build_post_for_listing(dict(id=None, broker_id=None, parsed=P), lg, None, use_translation=False) for lg in ('vi', 'en', 'zh', 'ko', 'ru')}
(pathlib.Path(__file__).resolve().parent / 'src/post_real.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
print('\n=====\n'.join(out[k] for k in ('vi', 'en', 'zh')))
