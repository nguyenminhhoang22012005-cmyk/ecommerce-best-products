# Nhật ký quyết định

## 1. Dữ liệu và công cụ
- **Dữ liệu**: hai file november.csv.gz và december.csv.gz (REES46), gộp thành 7.033.125 dòng.
- **Công cụ**: DuckDB thay vì pandas thuần vì dữ liệu lớn, lưu trung gian bằng parquet để giữ kiểu dữ liệu.

## 2. Sản phẩm có nhiều category hoặc brand
- **Quy mô**: 12.884 trên 83.838 sản phẩm có nhiều hơn một category (4.899.980 dòng), và 148 sản phẩm có nhiều hơn một brand (23.938 dòng).
- **Lựa chọn**: (A) lấy giá trị xuất hiện nhiều nhất (hàm mode); (B) loại các sản phẩm này.
- **Chọn**: A, để giữ nguyên số dòng event (đã kiểm tra bằng assert: số dòng trước và sau bằng nhau).
- **Hạn chế**: nhãn phổ biến nhất chưa chắc đúng. Ví dụ sản phẩm 1002544 có 57.619 dòng nhãn construction.tools.light và 39.669 dòng nhãn electronics.smartphone. Vì vậy báo cáo gọi sản phẩm bằng brand và product_id, không dùng category để kết luận.

## 3. Bỏ metric unique_customer
- **Lý do**: tương quan Spearman với purchases là 0,99, nên tính cả hai sẽ cho "quy mô bán" trọng số gấp đôi.
- **Giữ lại**: purchases, revenues, conversion. Revenues và conversion gần như độc lập (-0,02 trên toàn bộ dữ liệu), nên bổ sung thông tin cho nhau.

## 4. Ngưỡng tối thiểu
- **Chọn**: cart >= 30.
- **Số liệu**: giữ 11.971 sản phẩm, 96,4% doanh thu. Ngưỡng 10 giữ 26.031 sản phẩm (98,4%), ngưỡng 50 giữ 7.987 (94,9%), ngưỡng 100 giữ 4.461 (92,5%).
- **Lý do**: từ 10 lên 30 bỏ được hơn một nửa số sản phẩm mà chỉ mất 2 điểm phần trăm doanh thu, và khoảng tin cậy của conversion hẹp dần khi cart tăng.
- **Cái giá**: mất 3,6% doanh thu.
- **Chưa kiểm tra**: top 10 có đổi khi dùng ngưỡng 10 hoặc 100 không.

## 5. Cách xếp hạng
- **Chuẩn hóa**: percentile rank cho purchases, revenues, conversion.
- **Điểm tổng**: trung bình ba cột với trọng số bằng nhau.
- **Hạn chế**: percentile rank chỉ giữ thứ tự, mất độ chênh lệch quy mô. Vì vậy sản phẩm 1005115 (doanh thu 44,5 triệu, cao nhất) không nằm trong 7 sản phẩm ổn định.

## 6. Kiểm tra độ ổn định
- **Cách làm**: thử bốn bộ trọng số (purchases / revenues / conversion): cân bằng (1/3 mỗi cột), nghiêng doanh thu (0,2 / 0,6 / 0,2), nghiêng conversion (0,2 / 0,2 / 0,6), nghiêng lượt mua (0,6 / 0,2 / 0,2). Các bộ này do tôi tự chọn, không rút ra từ dữ liệu.
- **Kết quả với bộ nghiêng doanh thu**: 7 trên 10 sản phẩm của điểm tổng giữ nguyên. Ba sản phẩm bị thay đều là hàng bán ít (249 đến 425 lượt mua).
- **Kết quả với cả bốn bộ**: chỉ 2 trên 10 sản phẩm luôn ở top 10, là 1005177 (Samsung) và 5100562 (Apple). Kết luận về "tốt nhất" nhạy với cách cân trọng số.
- **So với xếp hạng theo doanh thu thuần**: hai danh sách chỉ trùng một sản phẩm (1002544).

## 7. Lựa chọn khi trình bày kết luận
- **Chọn**: trình bày cả hai danh sách (top 10 theo doanh thu và top 10 theo điểm tổng), nhưng dùng danh sách doanh thu làm căn cứ chính để đề xuất quảng bá.
- **Lý do**: mục tiêu của ban lãnh đạo là chọn sản phẩm quảng bá cho các đợt sale sau, nên quy mô doanh thu quan trọng nhất. Điểm tổng bổ sung góc nhìn về hiệu quả (conversion) và cho biết nhóm 7 sản phẩm ổn định khi đổi trọng số.
- **Điểm giao**: hai danh sách chỉ trùng một sản phẩm là 1002544 (Apple). Nếu xét độ ổn định qua bốn bộ trọng số thì chỉ 1005177 (Samsung) và 5100562 (Apple) luôn ở top 10, nên 1002544 không phải lựa chọn an toàn trong mọi cách cân.
- **Hạn chế**: đây là phán đoán của người phân tích dựa trên mục tiêu giả định. Nếu mục tiêu kinh doanh là tối ưu tỷ lệ chuyển đổi thay vì doanh thu thì nên ưu tiên danh sách điểm tổng.
