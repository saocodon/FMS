# Đối chiếu nguồn và ca mẫu

Ngày kiểm tra: 2026-11-10. Đây là kỳ vọng kiểm thử, chưa phải kết quả chạy app.

## Nguồn

| File | Vị trí dùng |
| --- | --- |
| docs/28771047.pdf | FANUC B-62574EN/02, chương 15, trang in 196–213 / trang PDF 212–229; G31 mục 4.5 |
| docs/f14f5fbbdd54c89b520ee61fc971365938ad3cd5121b07b3391557511de53743.pdf | FANUC B-61392E/03, mục 17.1, trang in 1-95–1-96 |
| [FANUC Series 0i-D/0i Mate-D Operator's Manual, B-64304EN/02](https://www.drivesul.com.br/template/imagens/manuais/manuais-fanuc/fanuc-series-0i-model-d/B-64304EN02%20-%20Series%200i%20-MODEL%20D%20-%20Operator%C2%B4s%20Manual.pdf) | Chương 18 Pattern Data Input, trang in 288–296 (đặc biệt 290–295) |
| All program may mai FS- OA.NC | Input nguyên bản ở root, 31 chương trình |

Đã trích xuất cả hai PDF và xem ảnh bảng 15.2.3 tại trang PDF 225 / trang in 209 để kiểm tra ký hiệu toán học hỏng khi trích xuất. H85 là >=, H86 là <=; H26 là nhân rồi chia. Số nguyên/đơn vị/gián tiếp theo mục 15.2.1–15.2.4.

## Kiểm kê NC

- 31 chương trình: 0001–0015, 9001, 9002, 9003, 9011, 9101, 9102, 9103, 9500–9506, 0100, 0055.
- Đích M98 đều hiện diện: 9001, 9002, 9003, 9011, 9101, 9102, 9103.
- G-code: G00, G01/G1, G04, G31, G65, G90, G91.
- H-code: H01–H05, H12, H22–H24, H80–H86, H90–H93.
- Biến hệ thống/mở rộng được dùng: #1004–#1015, #1032, #1101, #1132, #5041, #5043, #5061, #5900.
- Có tiền tố truyền tệp, %, :nnnn, word viết liền, lệnh kế thừa mode và G04 thiếu P.

## Giới hạn bằng chứng

1. B-64304EN/02 xác nhận H90–H93 thuộc Pattern Data Input: H90 tiêu đề menu; H91 tên mẫu/chỉ số 1–10; H92 tiêu đề màn hình macro; H93 tên biến/địa chỉ. Đây là lệnh khai báo nhãn giao diện, không phải phép toán biến hay lệnh chuyển động.
2. Cùng chương xác nhận #5900 là số Pattern No. do người dùng chọn và được giữ sau khi tắt nguồn trên CNC thật. Bản mô phỏng nhận giá trị qua giao diện set/watch; reset app dùng baseline riêng và không tuyên bố mô phỏng lưu trữ sau mất nguồn.
3. Chương 18 mô tả O9500 cho menu và O9501–O9510 cho dữ liệu từng pattern. File mẫu có O9500–O9506; các khai báo trong các chương trình này có thể được giữ làm metadata mà không thêm tính năng Pattern Data Input vào giao diện app.
4. Không giả lập CNC screen, input của macro variables hay tín hiệu external program search; chỉ cung cấp giá trị #5900 để chạy nhánh trong NC. B-64304EN/02 là Series 0i-D, nên chi tiết Pattern Data Input xác nhận cấu trúc chương trình tương đồng, nhưng không chứng minh cấu hình/options chính xác của máy tạo file.
5. Chưa có ánh xạ máy/PLC cho M10–M19 và input I/O: có thể mô phỏng hình học với M-code là sự kiện phụ trợ, không tự tạo input phản hồi.
6. B-62574EN/02 mục 5.5: G04 không P/X là exact stop; G04P có đơn vị 0.001 s trên IS-B. Exact stop không thêm thời gian chờ hoặc đoạn dao trong mô phỏng.
7. B-62574EN/02 mục 8.3: tham số 051#7 chọn calculator-type hoặc standard decimal point. Chọn standard cho file mẫu: X10000 = 10 mm, X10000. = 10000 mm, X#v dùng giá trị v theo bước nhập nhỏ nhất. Cấu hình máy thật chưa có nên đây là giả định minh bạch.

## Các ca phải chạy sau triển khai

Baseline metric, XYZ=0, offset=0, G90/G00, common/I/O=0; clear trước mỗi ca. Đây là dữ liệu giả lập, không phải thiết lập máy thực.

| Ca | Chương trình/input | Kỳ vọng độc lập | Kết thúc |
| --- | --- | --- | --- |
| A | :0003, #29=10000 | Z=10 mm; #5043=10000 | M30 |
| B | :0010, #32=20000 | X=20 mm; #5041=20000 | M30 |
| C | :0100 | X=-100 mm, chạy nhanh, literal -100. | M30 |
| D | :0004, #1=1000, #2=0, #508=100, #509=10, #510=100, #511=1; #28=#30=0 | Gọi :9001, tiếp cận X=26 mm, các lượt X tương đối/Z; cuối X=0, Z=0.110 mm; #15=0, #29=110, #27=-110, #26=-110, #505=0 | M99 về :0004 rồi M30 |
| E | :0001, X ban đầu=12 mm cho cả hai lượt; lượt 1 #5900=0, lượt 2 #5900=7 | Lượt 1 #32/#10=12000; lượt 2 #11=12000 | M30 |
| F | Set #1032=240; ca đối chiếu nhỏ ghi #1132=4 | Input bit 4–7=1; output #1102=1, bit còn lại=0 | Packed/bit nhất quán |
| G | :9500 | Nhận diện H90 tiêu đề menu và H91 nhãn các mẫu, không tạo chuyển động; các khai báo có thể hiển thị cạnh chương trình | M99; kết thúc lượt gọi trực tiếp |
| H | :0009, #5900=1,2,3,4,5,6 trong các lượt riêng | M98 gọi nhánh :9101/:9103/:9102 theo điều kiện; các pattern 3–6 tái sử dụng :9102 | M30; dừng nếu các lời gọi phát sinh lệnh chưa hỗ trợ |

Ca D tính từ mã :9001: #102=11000, X tiếp cận=26000; Z tăng 100 rồi 10 đơn vị nhỏ nhất, cuối khôi phục X=#3=0. Ca H có thể còn dừng ở lệnh I/O/di chuyển phụ thuộc máy; nó kiểm chứng #5900 và call routing, không khẳng định hoàn tất chu trình gia công. Phải so sánh kết quả chạy thật với bảng, không sao chép bảng làm bằng chứng đã chạy.

Bàn giao triển khai ghi cấu hình máy đo hiệu năng, input, chương trình, trạng thái cuối, tọa độ/biến và quỹ đạo. Không bổ sung chức năng xuất báo cáo trong app chỉ để tạo bằng chứng bàn giao.
