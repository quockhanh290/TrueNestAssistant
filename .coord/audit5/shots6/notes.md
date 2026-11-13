# SHOTS6 (10/11, main ca4141a, 390px, sáng+tối)
Tệp: welcome-loading, profile-notifications, deal-detail, listing-price-edit-keyboard (+ listing-price-edit-nokbd làm đối chứng), mỗi cái -light/-dark.
Lệch / lưu ý:
- /v2/deals/<id> là màn "Sửa hoa hồng" (không có màn xem riêng): ô hoa hồng hiện số trần "2000000", không dấu phân tách nghìn, khó đọc.
- Màn Chào mừng (tải): chỉ 1 thẻ xương 3 dòng, nửa dưới màn trống; thanh đầu hiện "Chào mừng" + dòng "Trang trước" tự vẽ (là hành vi trình duyệt ngoài Telegram, không phải lệch).
- Bàn phím mở (viewport 480): tấm Giá thuê ghim đáy, ô giá và nút Lưu đều trong khung nhìn, không bị che. Nút đáy của trang (.actionbar) vẫn display:flex ở top 410 nhưng nằm dưới lớp phủ của tấm nên không thấy; không có thanh đáy thứ hai chồng lên.
- Màu chỉ thuộc palette (xanh nút, đỏ destructive, tím avatar); không thấy màu lạ.
