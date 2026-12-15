"""TrueNest copy audit pipeline (công cụ kiểm câu chữ). Chỉ đọc mã nguồn; không bao giờ ghi vào mã sản phẩm.

Phiên bản extractor ghi vào mọi snapshot; đổi logic trích xuất thì tăng số này để diff biết hai snapshot khác cách quét.
"""
EXTRACTOR_VERSION = "1.0.0"
SCHEMA_VERSION = "1"
