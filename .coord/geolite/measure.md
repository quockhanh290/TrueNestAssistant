# GEOLITE - phep do 9.960 bai (G4), chay khi may ranh (KHONG chay trong luot code)

Cung bo va cung cach do nhu C:\tmp\geo\audit\ cua GEOSEG: moi bai Nha Tot co nhan quan that (district_norm), bo doc
luat (parser.parse_listing) tra quan truoc (ca ca main ca4141a) va sau (geolite); dem dung / sai / trong.
Cau lenh (cwd bat ky; can hai cay: D:\TrueNest\TrueNestGEOLITE_main = main ca4141a, D:\TrueNest\TrueNestGEOLITE):

    mkdir C:\tmp\geolite\audit
    cd C:\tmp\geolite\audit
    python D:\TrueNest\TrueNestGEOLITE\.coord\geolite\measure\extract.py          # -> posts.json (cung bo cho hai ben)
    python D:\TrueNest\TrueNestGEOLITE\.coord\geolite\measure\worker.py D:\TrueNest\TrueNestGEOLITE_main before.json
    python D:\TrueNest\TrueNestGEOLITE\.coord\geolite\measure\worker.py D:\TrueNest\TrueNestGEOLITE after.json
    python D:\TrueNest\TrueNestGEOLITE\.coord\geolite\measure\analyze.py          # dung/sai/trong truoc-sau + ca doi theo nhom

Luu y: extract.py dung khoa duong cua script build moi (dung dau d) cho cot `street` cua tung bai; before/after khong
phu thuoc cot do. worker.py doi cwd theo cay duoc truyen nen moi ben doc dung data/*.json cua minh.
Do them quan ma bot hoi lai: dem so bai co quan trong sau (se hien nut quan, muc 2).
Bo golden: .coord/geolite/golden_dump.py + golden_diff.py (da chay, ket qua .coord/geolite/golden-diff.md).
