# Review cây C:\tmp\mbtree-c100 (12/11/2026) - chỉ đọc

Kết luận: BỎ ĐƯỢC cả cây. Cả 7 tệp là bản làm dở của CONCUR2 (07/11) và AIEARLY (07/11); main đã có đủ (ĐÃ XÁC MINH bằng grep).

- bot.py (+4): bật pool kết nối + parse cache. Main bot.py:2044-2046 (bản mới hơn: enable_connection_pool(wal=True)). Lượt 2a410296 CONCUR2. TƯƠNG ĐƯƠNG/MỚI HƠN.
- concurrency.py (+9): ThreadPoolExecutor IO_THREADS=64 làm executor mặc định. Main concurrency.py:21,44-45 y hệt. ĐÃ CÓ.
- db/core.py (+100): pool kết nối _POOL/_Lease/_release/enable_connection_pool. Main db/core.py:456-608, đã mở rộng (tham số wal, _POOL_SYNC_NORMAL). ĐÃ CÓ, main hơn.
- parser.py (+37): enable_parse_cache, TTL 120 s, deepcopy. Main parser.py:1896-1922. ĐÃ CÓ.
- locations.py (+12): lru_cache cho _whole_phrase_re. Main locations.py:360-369. ĐÃ CÓ.
- listing_ai.py (+71): _INFLIGHT, _model_answer, prefetch, giá Haiku 0.10/0.50. Main listing_ai.py:42-47,122,675-703. ĐÃ CÓ. Lượt 6389b327 AIEARLY.
- feat_intake.py (+35): _maybe_prefetch_ai, bước ngủ 1 s, wake +0.05. Main feat_intake.py:1589-1628. ĐÃ CÓ.

Commit nguồn trên main: 2a410296 (CONCUR2), 6389b327 (AIEARLY), bcbd1947 (CONC100 đo).
Chưa so từng dòng chữ-cho-chữ (THIẾU BẰNG CHỨNG ở mức nhận dạng chính xác từng dòng); so ở mức hàm/hằng/dòng gọi, đủ để kết luận không có tính năng nào chỉ nằm trong cây.
