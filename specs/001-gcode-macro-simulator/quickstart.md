# Quickstart kiểm chứng sau triển khai

Tài liệu này hướng dẫn kiểm chứng app hiện có và phần dao động X/Y/Z được đặc tả ngày 2026-11-15. Đối chiếu [spec.md](spec.md), [data-model.md](data-model.md) và [source-notes.md](source-notes.md). Các ca dao động bên dưới là kịch bản xác minh; kết quả đã chạy được ghi tại [simulation-results.md](simulation-results.md).

## Chuẩn bị

1. Dùng Windows desktop, màn hình ≥1366×768 ở 100%, Python có Tk 8.6.
2. Từ root `C:\Users\alain\Desktop\FMS`, sau implement chạy `./launch.ps1` trong PowerShell.
3. Open `All program may mai FS- OA.NC` ngay tại root. App phải hiện đủ 31 chương trình trong ≤1 s. Chọn các chương trình theo số hiển thị; không nối các chương trình độc lập.
4. Trước từng ca baseline dưới đây, bỏ chọn cả X/Y/Z, dùng Clear all vars để về metric IS-B, XYZ=0, G90/G00 và input=0, rồi set các biến qua vùng variable. Dùng Clear Canvas riêng khi cần một ca quỹ đạo sạch; Clear all vars giữ path tích lũy. Không bấm Watch add trước các ca tự phát hiện. Các giá trị #n là số nguyên theo bước 0.001 mm khi dùng làm tọa độ.

## Các ca bắt buộc

| Ca | Chọn và set | Thao tác | Kết quả cần kiểm tra |
| --- | --- | --- | --- |
| Đọc chương trình | Mở file mẫu | Quan sát danh sách | 31 chương trình; :0001 và :9001 có thể chọn riêng; không báo trùng |
| Trục Z | :0003, set #29=10000 | Run | #29 tự xuất hiện ngay sau Set; M30/completed, một đoạn Z 0→10 mm; #5043=10000 tự xuất hiện sau chuyển động |
| Trục X | :0010, set #32=20000 | Run | #32 tự xuất hiện ngay sau Set; M30/completed, X 0→20 mm; #5041=20000 tự xuất hiện |
| Dấu chấm | :0100 | Run | G00G91X-100. tạo X=-100 mm, rapid; không phải -0.1 mm |
| Subprogram | :0004, #1=1000, #2=0, #508=100, #509=10, #510=100, #511=1, #28=0, #30=0 | Run, Step ở M98/M99 nếu cần | :9001 được gọi, M99 về :0004, cuối M30; X=0, Z=0.110 mm; #15=0, #29=110, #27=-110, #26=-110, #505=0 tự xuất hiện theo phép gán/chuyển động |
| Pattern metadata | :9500 | Run | H90/H91 ghi metadata, không có đoạn dao; M99 ở top-level kết thúc có ghi rõ |
| Pattern selection | :0009, #5900=1; ca mới #5900=2; ca mới #5900=3 | Run/Step đến M98 | 1→:9101, 2→:9103, 3→:9102; nếu lệnh phụ thuộc máy phát sinh lỗi, kết quả là partial/unsupported, không completed sai |
| Branch theo #5900 | :0001, đặt X ban đầu=12 mm cho cả hai lượt; #5900=0 rồi Clear all vars và #5900=7 | Run mỗi lượt | #5900=0: #32/#10=12000; #5900=7: #11=12000; M30 |
| Bit input/output | Set #1009=1; rồi set #1032=240; dùng block nhỏ ghi #1132=4 | Set/Step | #1009 và #1032 tự xuất hiện sau Set đầu, #1032=512; sau set 240 các bit 4–7 đổi thành 1 và tự xuất hiện; #1102=1 và #1132=4 tự xuất hiện sau ghi output |
| G04 không P | Một block `G04` trong chương trình NC được mở | Step | Exact stop, không cộng dwell và không tạo đoạn dao |
| G31 không skip | Chương trình với `G31 X...` và không set pending #506x | Run/Step | Điểm cuối là #5061; một đoạn skip đến endpoint |
| Clear all vars | Sau bất kỳ ca trên, không thêm watch thủ công | Clear all vars | Variable Watch không còn dòng tự phát hiện; giá trị nền #29=0, #1032=0, #5900=0, XYZ=0; path được giữ nguyên; file và selection còn |
| Path tích lũy và Clear Canvas | Clear Canvas, chạy :0003 với #29=10000; chọn :0010, set #32=20000 rồi chạy | Run từng chương trình rồi Clear Canvas | Sau lượt đầu có 1 đoạn; sau lượt hai có 2 đoạn và XYZ=(20000,0,10000). Clear Canvas làm path rỗng nhưng XYZ và biến giữ nguyên; chạy tiếp sẽ thêm các đoạn mới |
| Zero vị trí | Sau khi chạy :0010 và có path | Nhấn ZERO XYZ, rồi chạy :0003 với #29=10000 | XYZ và #5041–#5043 về 0 ngay, path cũ giữ nguyên và không thêm đoạn do thao tác ZERO; chuyển động :0003 bắt đầu tại gốc |
| Vị trí dao hiện tại | Sau khi Step/Run hoặc ZERO XYZ | Quan sát ba hình chiếu | Dòng TOOL XYZ hiển thị tọa độ hiện tại bằng mm; marker vàng/trắng nằm đúng điểm trên XY/XZ/YZ và cập nhật theo vị trí hiện hành, kể cả khi chưa có đoạn path |

## Ca dao động X/Y/Z cần đạt sau implement

Các ca có mốc thời gian chính xác phải chạy bằng đồng hồ giả lập trong `tests/test_oscillation.py`; quan sát bằng mắt trong app chỉ kiểm tra có chuyển động và đổi chiều. Mỗi ca bắt đầu bằng một phiên app mới hoặc tắt cả ba checkbox, ZERO XYZ và Clear Canvas; mặc định checkbox tắt. Cữ mặc định là tọa độ máy tuyệt đối ±200 mm, tốc độ 50 mm/s; ba hình chiếu dùng cùng vùng tọa độ để dao chạm mép khung tại cữ. Đây là cữ simulator, không phải cữ máy thật.

| Ca | Thao tác | Kết quả cần kiểm tra |
| --- | --- | --- |
| Trước khi mở NC | Dùng `tests/test_oscillation.py` khởi tạo worker với ProgramSet rỗng rồi bật X; trong UI thông thường file mẫu vẫn tự mở nhưng chưa Run | TOOL XYZ/marker X đổi và path OSC xuất hiện, status NC vẫn ready; Y/Z không đổi; checkbox X mặc định tắt ở app mới |
| Cữ và bước thời gian lớn | Đặt X=0; bật X rồi tiến đồng hồ 4 s, 12 s, 20 s; trong ca khác tiến thẳng 120 s | X lần lượt +200, −200, +200 mm; không vượt cữ, đổi chiều đúng, các điểm chạm cữ được giữ trong path; bước 120 s vẫn có mọi lần đổi chiều |
| Ba trục độc lập | Bật X trước, sau 0,2 s bật Y/Z; tắt Y khi nó đang dịch chuyển | Y giữ nguyên vị trí thực tại, X/Z tiếp tục theo pha riêng, không có đoạn nhảy vị trí do thao tác tắt |
| Chương trình làm lệch path | Bật X từ pha 0 rồi chạy :0003 từ XYZ=0, #29=10000 | F2000 chạy trong khoảng 0,3 s theo thời gian thực; thấy vị trí trung gian và path nghiêng X+Z, endpoint (15,0,10) mm; khi tắt cả ba, endpoint/path là (0,0,10) mm |
| Chạm cữ giữa block | Dùng một block G01 đủ dài để X đang bật từ tọa độ máy 0 chạm +200 mm | Polyline thực có vertex tại cữ tuyệt đối X=+200 mm; sau vertex X quay vào trong, block nguồn vẫn là NC |
| NC dừng, dao động vẫn chạy | Bật X rồi Pause, Stop, M00, hoàn thành :0003 và lỗi fixture trong các ca riêng | Chỉ NC dừng; X tiếp tục đổi theo thời gian, path OSC tiếp tục, số block NC không tăng lúc đứng yên |
| Clear và Zero | Bật X, để X khác 0, nhấn Clear Canvas; sau đó ZERO XYZ rồi Clear all vars trong ca riêng | Clear Canvas xóa history nhưng tick tiếp theo tạo path mới. ZERO/Clear all vars làm XYZ thực bằng 0 tức thời, không bỏ checkbox hoặc tạo đoạn nhảy; tick tiếp theo X lại thay đổi. Clear all vars xóa watch cũ, biến vị trí mới có thể tự xuất hiện sau tick |
| Set và import | Bật X rồi Set #5041=2000; import file NC khác; chọn chương trình | Vị trí thực X=2 mm ngay sau Set, không tạo đoạn nhảy; dao động/checkbox/pha/path vẫn tiếp tục qua import/chọn chương trình |
| G31 và skip | Dùng fixture G31 Z10000 F2000, X bật từ pha 0, đặt pending skip tại tọa độ thực gần (1,0,0.667) mm | Dừng tại lần gặp đầu tiên trên path thực, #5061–#5063 là điểm thực; không có segment vượt qua điểm skip |
| Tốc độ F | Chạy G01 X10.000 F2000 từ X=0, quan sát TOOL XYZ; chạy lại cùng quãng đường với F4000 | F2000 mất khoảng 0,3 s, F4000 khoảng 0,15 s; marker/path đi dần qua vị trí trung gian, không nhảy endpoint. Test worker dùng đồng hồ thật và sai số lập lịch cho phép ±0,1 s |
| Pause giữa chuyển động | Chạy G01 X100.000 F2000, Pause khi dao đang đi rồi Resume | Vị trí đứng yên trong lúc Pause; Resume tiếp tục phần quãng đường còn lại; Stop dừng tại vị trí thực đã tới |
| G04 dwell theo thời gian | Chạy fixture `G04 P200` khi X bật | UI giữ XYZ danh nghĩa tại chỗ khoảng 0,2 s, oscillator tiếp tục cập nhật path/vị trí thực; Pause/Stop ngắt được trong dwell; headless test không phải chờ |
| Hiệu năng | Đo engine benchmark 100.000 block không playback realtime; đo phản hồi khi ba trục bật và NC rỗi | Engine benchmark suy giảm ≤10%; marker/watch ≥10 lần/s; checkbox, Pause, Stop phản hồi ≤100 ms; path không thêm segment thẳng mới cho mỗi lần redraw |

Ca subprogram là kỳ vọng tính tay trong `source-notes.md`; phải ghi lại output app thực tế trong báo cáo bàn giao triển khai. Nếu kết quả khác, kiểm tra ngữ nghĩa literal và đường chạy trước khi tuyên bố đúng.

## Kiểm tra lỗi và tương tác

- Đặt #1009 hoặc #5900 ngoài giới hạn từ NC trong một fixture nhỏ: phải báo readonly/invalid rõ nguồn; set #1009 từ UI vẫn được.
- Đọc một biến chưa từng được gán/thay đổi: biến đó không tự xuất hiện. Gán cùng giá trị hiện tại: địa chỉ xuất hiện một lần. Gán cùng địa chỉ nhiều lần trong chương trình chính và con: chỉ một dòng, giá trị và nguồn mới nhất. Set lỗi hoặc block lỗi trước commit: không thêm dòng và không đổi dòng cũ.
- M98 trỏ program không có, H80 trỏ nhãn không có, H05 chia 0, H chưa hỗ trợ ngoài O9500–O9510: phải dừng đúng block và không commit pha gây lỗi. Với block vừa chuyển động vừa M98 lỗi, đoạn đã đi trước lời gọi vẫn được giữ.
- Run một vòng đọc input #100x, Pause, đổi input từ UI, Resume: dùng giá trị mới; Stop phản hồi trong 100 ms. M00 phải paused và có thể Resume.
- Với 100 biến tự phát hiện và 100.000 block tạo 100.000 đoạn, đo elapsed sau open file, ghi cấu hình máy và thời gian; mục tiêu ≤3 s, Pause/Stop ≤100 ms, cập nhật Variable Watch ≥10 Hz cho lượt >1 s. Cập nhật `tests/benchmark.py` khi implement để đo đúng ca này.
- Kiểm tra ba vùng và font tại 1366×768/100%; path có đủ hình chiếu XY/XZ/YZ và phân biệt rapid/feed/skip.

## Bàn giao mô phỏng file root

Sau implement, ghi cho từng ca đã chạy: số chương trình, biến/đầu vào đặt, mode và gốc, trạng thái cuối, dòng dừng nếu có, tọa độ cuối, Variable Watch cuối, số đoạn dao và giới hạn còn lại. Dùng file NC nguyên bản; không coi bảng kỳ vọng trong tài liệu này là bằng chứng chạy app. Không thêm chức năng xuất báo cáo vào app.
