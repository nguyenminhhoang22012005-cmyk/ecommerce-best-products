# Sản phẩm nào bán tốt nhất? Phân tích dữ liệu thương mại điện tử tháng 11 và 12

Dự án phân tích hơn 7 triệu sự kiện mua hàng để trả lời một câu hỏi kinh doanh: **nên quảng bá sản phẩm nào trong các đợt sale sau?**

Bối cảnh (công ty giả định *Online Odyssey Outlet*) lấy từ chương 4 của sách *The Well-Grounded Data Analyst* (David Asboth). Cách làm sạch, chọn ngưỡng, xếp hạng và các kết luận dưới đây là phần phân tích của riêng tôi.

## Bài toán

Ban lãnh đạo muốn chọn sản phẩm để quảng bá sau đợt sale mùa đông đầu tiên, nhưng chưa định nghĩa rõ thế nào là "bán tốt nhất". Vì vậy tôi so sánh nhiều cách đo (số lượt mua, doanh thu, tỷ lệ chuyển đổi từ giỏ hàng sang mua) và kiểm tra xem kết luận có thay đổi khi đổi cách đo hay không.

## Kết quả chính

- **Top 10 theo doanh thu** đều là sản phẩm Apple và Samsung, tạo ra khoảng 162,6 triệu doanh thu. Dẫn đầu là sản phẩm 1005115 (Apple) với 44,5 triệu và 48.708 lượt mua.
- **Top 10 theo điểm tổng** (kết hợp lượt mua, doanh thu và conversion) cho một danh sách khác: hai danh sách chỉ trùng nhau **một** sản phẩm, là 1002544 (Apple). "Tốt nhất" phụ thuộc vào cách đo.
- **Độ ổn định thấp hơn kỳ vọng**: khi đổi sang một bộ trọng số khác (0,2 / 0,6 / 0,2) thì 7 trên 10 sản phẩm của điểm tổng giữ nguyên. Nhưng khi thử bốn bộ trọng số (cân bằng, nghiêng doanh thu, nghiêng conversion, nghiêng lượt mua), chỉ **2 sản phẩm** luôn nằm trong top 10:

| Sản phẩm | Brand | Lượt mua | Doanh thu | Conversion |
|---|---|---|---|---|
| 1005177 | Samsung | 5.889 | 5.052.280 | 0,475 |
| 5100562 | Apple | 3.447 | 1.045.321 | 0,494 |

Điều này cho thấy "tốt nhất" phụ thuộc mạnh vào cách đo: phần lớn sản phẩm trong top 10 của một bộ trọng số không giữ được vị trí ở bộ trọng số khác.

![Top 10 theo điểm tổng](reports/figures/top10_score.png)

![Doanh thu và conversion](reports/figures/revenue_vs_conversion.png)

## Cách tiếp cận

1. **Nhập dữ liệu**: gộp hai file CSV bằng DuckDB và lưu thành parquet để giữ kiểu dữ liệu (7.033.125 dòng).
2. **Kiểm tra dữ liệu**: giá trị thiếu, khoảng ngày, các loại sự kiện, khoảng giá, sản phẩm có nhiều category hoặc brand.
3. **Làm sạch**: mỗi sản phẩm giữ category và brand xuất hiện nhiều nhất, có `assert` kiểm tra số dòng không đổi và không còn sản phẩm mơ hồ.
4. **Tính metric theo sản phẩm**: số lượt mua, doanh thu, số khách mua, số lượt thêm giỏ, conversion.
5. **Chọn metric**: bỏ số khách mua vì tương quan 0,99 với số lượt mua (tính cả hai sẽ cho cùng một thông tin trọng số gấp đôi).

![Tương quan giữa các metric](reports/figures/correlation.png)

6. **Lọc nhiễu**: chỉ xét sản phẩm có từ 30 lượt thêm giỏ trở lên, giữ 11.971 sản phẩm và 96,4% doanh thu. Sản phẩm ít dữ liệu có conversion dao động mạnh.
7. **Xếp hạng**: chuẩn hóa ba metric bằng percentile rank, lấy trung bình để ra điểm tổng, rồi kiểm tra độ ổn định bằng bốn bộ trọng số (cân bằng, và ba bộ nghiêng 0,6 về doanh thu, conversion hoặc lượt mua).

## Quyết định quan trọng

Toàn bộ lựa chọn và lý do nằm trong [decisions.md](decisions.md). Hai điểm đáng chú ý:

- Ngưỡng 30 lượt thêm giỏ: so với ngưỡng 10, bỏ được hơn một nửa số sản phẩm mà chỉ mất 2 điểm phần trăm doanh thu.
- Dùng brand và mã sản phẩm để gọi tên sản phẩm, không dùng category, vì nhãn category trong dữ liệu gốc không nhất quán.

## Hạn chế

- Nhãn category không đáng tin: sản phẩm 1002544 có hai nhãn khác nhau trong dữ liệu gốc (57.619 dòng `construction.tools.light` và 39.669 dòng `electronics.smartphone`).
- Percentile rank chỉ giữ thứ tự, làm mất độ chênh lệch quy mô, nên sản phẩm doanh thu cao nhất không nằm trong nhóm ổn định.
- Mới thử ba bộ trọng số thay thế (mỗi bộ nghiêng 0,6 về một metric, các giá trị này do tôi chọn) và một ngưỡng tối thiểu.
- Chỉ có hai tháng dữ liệu, trong đó có mùa sale cuối năm.
- Không có giá vốn nên chưa biết sản phẩm nào có lợi nhuận cao nhất.
- Dữ liệu chỉ có sự kiện thêm giỏ và mua (đã bỏ lượt xem), nên conversion chỉ phản ánh giai đoạn cuối của hành trình mua.

## Nguồn dữ liệu

Dữ liệu giao dịch thương mại điện tử của REES46, đã được lọc trong tài liệu của sách (bỏ sự kiện xem sản phẩm, chỉ giữ người dùng đã đăng ký). Bối cảnh công ty là tình huống giả định trong sách của David Asboth.
