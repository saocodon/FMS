# Kết quả mô phỏng và kiểm chứng

**Phần dao động X/Y/Z đặc tả ngày 2026-11-15 chưa được implement hoặc kiểm chứng runtime.** Các bảng bên dưới chỉ là bằng chứng cho chức năng baseline trước phần mở rộng; ca kỳ vọng mới nằm trong [quickstart.md](quickstart.md).

Chạy bằng engine của app trên file gốc `All program may mai FS- OA.NC` tại root; file không bị sửa. SHA-256 trước/sau kiểm tra: `40EE2EA99F870197DE2F61201620AC6E2CA6F0ABA1EF9AC5A445E3CA1E7D5A38`. Benchmark engine dùng Python 3.13.5; giao diện Tk 8.6 đã mở bằng Python 3.14.0 trên Windows 10 build 19045, CPU báo cáo `Intel64 Family 6 Model 142 Stepping 10, GenuineIntel`. Bản Python 3.13.5 trong `.venv` có Tcl runtime không khớp (script đòi Tcl 8.6.12 nhưng không khởi tạo được); `launch.ps1` tự dò Tk runtime phù hợp và chuyển sang Python cài sẵn nếu cần. Giả định mô phỏng metric IS-B, 1 bước = 0.001 mm, standard decimal point, input ban đầu bằng 0.

| Ca | Inputs | Kết quả thực tế |
| --- | --- | --- |
| Mở file | File NC gốc | 31 chương trình được index theo thứ tự file; thời gian parse 0.021 s. `:0001` và `:9001` chọn độc lập được. |
| Trục Z (:0003) | #29=10000 | `completed` tại `:0003` M30; XYZ=(0,0,10000) bước = (0,0,10.000) mm; 1 đoạn feed; #5043=10000. |
| Trục X (:0010) | #32=20000 | `completed` tại M30; XYZ=(20000,0,0) = (20,0,0) mm; 1 đoạn feed; không chạy tiếp :0011. |
| Dấu chấm (:0100) | baseline XYZ=0 | `completed` tại M30; `G00G91X-100.` đưa X tới -100000 bước = -100 mm; 1 đoạn rapid. |
| Subprogram (:0004) | #1=1000, #2=0, #508=100, #509=10, #510=100, #511=1, #28=0, #30=0 | Gọi :9001, M99 quay về :0004, rồi M30; `completed`, XYZ=(0,0,110) bước; 12 đoạn path. #15=0, #29=110, #27=-110, #26=-110, #505=0. |
| Nhánh pattern (:0001), lần 1 | X ban đầu 12 mm; #5900=0 | `completed`; #32=12000, #10=12000, #11=0; không tạo path. |
| Nhánh pattern (:0001), lần 2 | X ban đầu 12 mm; #5900=7 | `completed`; #11=12000, #32=0, #10=0; không tạo path. |
| I/O | Set #1009=1; sau đó #1032=240; NC ghi #1132=4 | #1009 làm #1032=512; packed input 240 bật #1004–#1007; packed output 4 bật #1102 duy nhất. Không có PLC feedback. |
| Metadata (:9500) | Không có input bổ sung | Nhận 7 khai báo H90–H93; không tạo path; top-level M99 hiện `completed_top_level_m99`. |
| Chọn pattern (:0009) | #5900 lần lượt 1, 2, 3 | Các lượt gọi lần lượt :9101, :9103, :9102; cả ba hoàn tất M30, không tạo path. |
| G04/G31 fixture nhỏ | Block G04 không P/X; G31 X10000; pending #5061=5000 | G04 cộng 0 ms và không tạo đoạn; G31 dùng điểm skip X=5000, lưu #5061=5000, tạo một đoạn `skip`. |
| Clear all vars (kiểm chứng ban đầu) | Sau khi chạy :0003, không thêm manual watch | Trạng thái `ready`; file/chương trình :0003 giữ lại; các dòng tự phát hiện bị xóa; XYZ=0, #29=0, #1032=0. Lượt kiểm chứng tích lũy path bên dưới xác nhận các đoạn được giữ qua thao tác này. |

Benchmark `tests/benchmark.py` baseline trước cập nhật: 100.000 block và 100 watch thủ công, parse 1.452 s, execute 1.725 s. Kết quả cập nhật có đo riêng bên dưới; redraw Tk không nằm trong benchmark.

## Kiểm chứng Variable Watch tự phát hiện (2026-11-12)

## Kiểm chứng quỹ đạo tích lũy (2026-11-12)

Chạy trực tiếp bằng engine hiện tại với file NC root; không dùng manual watch. Chọn/chạy :0003 với #29=10000 cho 1 đoạn, rồi chọn/chạy :0010 với #32=20000: tổng 2 đoạn, XYZ=(20000,0,10000) bước. Clear all vars reset XYZ về (0,0,0) nhưng giữ đủ 2 đoạn. Clear Canvas làm path rỗng trong khi XYZ vẫn bằng (0,0,0); chạy tiếp :0003 tạo lại 1 đoạn. Python 3.13.5; kiểm tra `compileall` thành công. Chưa kiểm tra trực quan vị trí nút trên desktop.

## Kiểm chứng ZERO XYZ (2026-11-13)

Chạy :0010 với #32=20000: XYZ=(20000,0,0), path có 1 đoạn. Gửi ZERO XYZ: XYZ và #5041–#5043 về 0; path vẫn có đúng 1 đoạn, lệnh zero không tạo chuyển động. Sau đó chạy :0003 với #29=10000: đoạn thứ hai bắt đầu từ (0,0,0) và kết thúc tại (0,0,10000). Python 3.13.5; `compileall` thành công.

## Hiển thị vị trí dao hiện tại (2026-11-13)

Canvas vẽ thêm marker vàng viền trắng từ XYZ hiện tại cho từng hình chiếu XY/XZ/YZ; điểm hiện tại cũng tham gia auto-fit để vẫn nằm trong vùng nhìn sau Set hoặc ZERO. Dòng phía trên đổi thành `TOOL XYZ` và hiển thị tọa độ mm. Marker được render cả khi chưa có đoạn path. `compileall` thành công; chưa chụp kiểm tra trực quan Tk ở độ phân giải mục tiêu.

Các ca dưới đây chạy bằng engine trên file NC gốc và fixture nhỏ; không thêm địa chỉ vào manual watch. File NC gốc không bị chỉnh sửa.

| Ca | Kết quả thực tế |
| --- | --- |
| Gán trực tiếp và đọc | Fixture gán `H01P#100Q0R0`; #100 tự xuất hiện dù giá trị bằng baseline 0. Đọc #101 trong điều kiện H80 không làm #101 xuất hiện. Gán #100 hai lần vẫn chỉ có một dòng. |
| Vị trí/modal | File gốc :0003 với UI set #29=10000 kết thúc `completed`, XYZ=(0,0,10000), #29/#5043 tự xuất hiện; tổng 8 địa chỉ được phát hiện, không có manual watch. Ca :0004 gọi :9001 và M99 quay về, kết thúc `completed`, 12 đoạn, XYZ=(0,0,110), 36 địa chỉ tự phát hiện. |
| Packed I/O | UI set #1009=1 làm #1032=512; set #1032=240 làm #1004–#1007=1 và #1009=0. Các địa chỉ đổi tự xuất hiện; tổng 6 địa chỉ trong snapshot. |
| Ghi lỗi/readonly | Set input #1009=2 và NC ghi #1009 đều bị từ chối, không thêm địa chỉ. Đọc #101 không thêm địa chỉ. |
| Clear | Xóa toàn bộ `discovered_variables` và `variable_sources`, giữ file/chương trình; manual watch chỉ còn nếu đã được thêm riêng. |
| Worker/UI snapshot | Worker snapshot có `observed_variables` kể cả khi `manual_watch` rỗng; UI render từ trường snapshot này. |

Benchmark cập nhật `tests/benchmark.py`, Python 3.13.5 trên Windows 10 build 19045, CPU `Intel64 Family 6 Model 142 Stepping 10, GenuineIntel`: parse 2.483 s; thực thi + lưu 100.000 đoạn 2.425 s; 100 địa chỉ được phát hiện (90 phép gán trực tiếp và 10 biến hệ thống), 0 manual watch; 100.001 block tính cả M30; trạng thái `completed`; endpoint 100.000 mm. Thời gian thực thi sau parse dưới ngưỡng 3 s. Benchmark không đo redraw Tk.

Benchmark baseline trước khi tự phát hiện biến đo 100 watch thủ công: Pause/Stop lần lượt 0.18/0.14 ms trên worker stress-loop (thời gian queue→snapshot). Canvas giảm số đoạn vẽ xuống tối đa 1.500 đoạn mẫu; snapshot worker phát theo đợt khoảng 20 Hz; Pause/Stop được xử lý tại ranh giới block, không đợi dwell thời gian thực.

## Giới hạn đã quan sát

- App mô phỏng trạng thái biến và quỹ đạo, không phản hồi PLC/máy; M08/M09/M10–M19 chỉ được ghi sự kiện phụ trợ.
- Các giả định đơn vị và input không thay thế parameter dump hoặc cấu hình máy thật.
- Đã kiểm tra luồng snapshot Worker→Variable Watch; chưa đo trực quan font/layout trên màn hình desktop ở 1366×768 trong phiên này.

## Dao động X/Y/Z (Story 5)

Đã triển khai bằng pha số nguyên và chạy kiểm chứng trên Python 3.13.5, Windows 10 build 19045, CPU `Intel64 Family 6 Model 142 Stepping 10, GenuineIntel`. `python -m unittest discover -s tests -v`: **10 tests passed**, gồm phản xạ ở 0,5/1,5/2,5 s, nhảy qua nhiều cữ, độc lập từng trục, path rỗi, path NC cắt tại cữ, G31, G04, Pause/Stop/Clear Canvas, ZERO/Set/Clear all vars, import chương trình và root NC. `compileall` cũng thành công.

| Ca chạy | Kết quả thực tế |
| --- | --- |
| File root :0003, #29=10000, X tắt | `completed`, M30, XYZ=(0,0,10000) bước = (0,0,10) mm, 1 segment, 2 block NC. |
| File root :0003, #29=10000, X bật từ pha 0 | `completed`, M30, thời gian ảo 300 ms, XYZ=(3000,0,10000) bước = (3,0,10) mm, path kết hợp. |
| Fixture G01 Z60 mm, F2000, X bật | Thời gian ảo 1,8 s; path có vertex tại X=+5 mm và X=−5 mm ngay trong block chuyển động. |
| Fixture G31 Z10 mm, F2000, X bật, skip=(1,0,3.333) mm | Dừng tại lần giao đầu tiên, XYZ và #5061–#5063=(1000,0,3333) bước; path không vượt điểm skip. |
| Headless G04 P500 | Dao động X đạt +5 mm sau 0,5 s thời gian mô phỏng; headless test chạy ngay, UI playback có dwell thời gian thực (xem phần cập nhật bên dưới). |
| Không NC, worker idle X/Y/Z | 11 snapshot trong 0,35 s (~31 Hz); checkbox/Pause/Stop được xác nhận lần lượt trong 0,49/0,39/0,30 ms. Worker tiếp tục pha/path khi Pause/Stop và sau Clear Canvas. |
| Benchmark 100.000 block / 100 biến / 100.000 segment, checkbox tắt | Parse 1,825 s; execute + retain path 2,580 s; completed. So với baseline đã ghi 2,425 s: +6,4%, trong ngưỡng suy giảm ≤10%. |
| Benchmark pha idle 60 giây cho cả ba trục | 0,004192 s tính toán; 61 segment path, không tạo segment theo từng lần vẽ lại. |

Các ca :0003, :0010, :0100 và :0004 trên file NC root vẫn completed với endpoint lần lượt (0,0,10000), (20000,0,0), (−100000,0,0) và (0,0,110) bước khi X/Y/Z tắt. Chưa kiểm tra trực quan bố cục Tk ở màn hình 1366×768; cần xác nhận hiển thị trên desktop.

## Cập nhật cữ tuyệt đối (2026-11-15)

Đổi ba cữ sang tọa độ máy tuyệt đối −200…+200 mm và đặt tỷ lệ XY/XZ/YZ cố định để biên cữ chạm khung. Checkbox tắt/bật không reset chiều đảo. Bổ sung kiểm tra bắt đầu X=150 mm chạm đúng +200 mm, tắt/bật tiếp tục về X=190 mm, và chuyển động NC vượt cữ bị chặn rồi oscillator tiếp tục chạy ổn định. `PYTHONPATH=src python -m unittest discover -s tests -v`: **12 tests passed**; `python -m compileall -q src tests` thành công.

## Playback G00/G01/G31 theo F thời gian thực (2026-11-15)

UI worker chia chuyển động thành lát 10 ms; G01/G31 dùng F modal (hoặc mặc định 2000 mm/phút), G00 dùng rapid 6000 mm/phút. Kiểm tra worker cho G01 X10 mm: F2000 mất xấp xỉ 0,3 s, F4000 xấp xỉ 0,15 s; snapshot có vị trí trung gian. Pause/Resume giữ nguyên lát đang dở và tiếp tục quãng đường còn lại; Stop dừng tại vị trí đã tới. Oscillator vẫn chạy khi Pause. `PYTHONPATH=src python -m unittest discover -s tests -v`: **16 tests passed**; `python -m compileall -q src tests` thành công. Engine trực tiếp/headless vẫn tính ngay để test và benchmark.

## G04 dwell chạy theo thời gian thực trong UI (2026-11-15)

G04 P/X giờ chờ đủ thời lượng trong UI playback, giữ XYZ danh nghĩa tại chỗ và tiếp tục cập nhật oscillator/path theo lát 10 ms; Pause/Stop được xử lý giữa các lát. Engine headless vẫn xử lý dwell tức thời để benchmark và test. Worker test G04 P200 với X bật kiểm tra thời gian xấp xỉ 200 ms, endpoint X xấp xỉ 10 mm và có snapshot/path trung gian.

## Tăng tốc mặc định oscillator lên 50 mm/s (2026-11-15)

Tăng tốc độ dao động mặc định từ 10 lên 50 mm/s để trục chuyển động rõ hơn trong khi mô phỏng feed theo thời gian thực. Cữ vẫn tuyệt đối ±200 mm; X từ 0 chạm +200 mm sau 4 s và −200 mm sau 12 s. Với root :0003, X bật từ pha 0 và F2000, endpoint thực là (15,0,10) mm sau 0,3 s; X tắt vẫn là (0,0,10) mm. Nhãn giao diện và spec/plan/tasks/quickstart/data model đã đồng bộ. Bộ kiểm thử được cập nhật theo mặc định mới.
