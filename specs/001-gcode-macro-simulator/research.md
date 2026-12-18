# Phase 0 Research: G-code Macro A simulator

Ngày: 2026-11-10. Nguồn nghiệp vụ: [source-notes.md](source-notes.md), `docs/28771047.pdf` (FANUC B-62574EN/02), `docs/f14f5fbbdd54c89b520ee61fc971365938ad3cd5121b07b3391557511de53743.pdf` (B-61392E/03), [B-64304EN/02 chương 18](https://www.drivesul.com.br/template/imagens/manuais/manuais-fanuc/fanuc-series-0i-model-d/B-64304EN02%20-%20Series%200i%20-MODEL%20D%20-%20Operator%C2%B4s%20Manual.pdf).

## R1 - Runtime và giao diện

**Decision**: Python 3.13+ với runtime có Tk 8.6 hoạt động do `launch.ps1` chọn, một cửa sổ desktop offline, không phụ thuộc gói ngoài. Engine thuần Python, Tk chỉ tạo/điều khiển UI.

**Rationale**: Workspace có PDF, NC và app hiện hữu. Runtime cục bộ đã đủ để mở file, chạy logic số nguyên, hiển thị ba vùng và quỹ đạo. Giữ một tiến trình, không cần cài web server hoặc kết nối mạng.

**Alternatives considered**: Web app cần browser/server hoặc đóng gói thêm; Qt cần dependency mới; CLI không đáp ứng quỹ đạo trực quan.



**Updated decision (2026-11-15)**: C? l? t?a ?? m?y tuy?t ??i ?200?+200 mm, kh?ng ph?i bi?n ?? ?5 mm quanh nominal. Pha v?n l? offset n?i b?; NC v? dao ??ng c?ng x?c ??nh t?a ?? m?y, gi?i h?n tuy?t ??i ch?n v? tr? th?c. T?t/b?t tr?c kh?ng reset h??ng ??o. C? ba h?nh chi?u kh?a c?ng extents ?? c? tr?ng m?p khung.
## R2 - Decimal và đơn vị tọa độ

**Decision**: Phiên mô phỏng dùng metric IS-B, một đơn vị nội bộ = 0.001 mm. Với literal không có dấu thập phân, chọn *standard decimal point* (tham số FANUC 051#7) cho file mẫu: `X1000` = 1 mm, `X1000.` = 1000 mm; `X#100` đọc integer #100 như số bước nhỏ nhất. Parser giữ nguyên dấu `.` và dấu âm để converter quyết định sau khi biết ngữ cảnh G-code. Tọa độ lưu dạng integer bước nhỏ nhất; giá trị có dấu thập phân chuyển đổi bằng `Decimal`, không qua float.

**Rationale**: B-62574EN/02 mục 2.3, 8.3, 15.2.3 phân biệt các cách nhập. File mẫu dùng `X-15000` trong đoạn dịch chuyển 15 mm và biến như #29. Không có dump tham số máy, nên đây là giả định cố định có ghi rõ, không khẳng định cài đặt của CNC thật. Khi gặp literal không thể biểu diễn bằng 0.001 mm, cắt phần nhỏ hơn bước theo manual.

**Alternatives considered**: Calculator-type (`X1000` = 1000 mm) sẽ tạo đường dao không tương thích các số trong file mẫu; float nhị phân gây sai lệch tại bước 0.001 mm; tự phát hiện từ dữ liệu có thể âm thầm chọn sai.

## R3 - Macro A và điều khiển luồng

**Decision**: Lexer/parse một lần thành Program/Block/Word, index chương trình và các nhãn N. Interpreter đánh giá quyền ghi và phép tính trước khi commit kết quả; lỗi ở phép tính giữ giá trị trước phép đó. Block có M98 và chuyển động được thực hiện theo hai pha: commit chuyển động rồi thực hiện lời gọi, nên lỗi lời gọi không xóa chuyển động đã chạy. Q/R cần cho phép Macro A mà vắng mặt được tính là 0 theo mục 15.2.3. Stack frame chứa caller/program counter và số lần M98 còn lại. H80–H86 chỉ nhảy trong chương trình hiện tại, tìm theo hướng trong B-62574EN/02 mục 15.2.3; M98 P `fff ffff` lặp tối đa 999 lần. M99 quay lại caller; `M99Pn` trong callee chọn nhãn Nn của caller theo mục 12; M99 trực tiếp ở top-level kết thúc theo quy ước app trong spec. G66/G67 giữ modal call state và argument/flag như mục 15.1. Chặn call depth 4 và tổng 1.000.000 block.

**Rationale**: Cho phép step chính xác, lỗi có dòng nguồn và pause giữa các block. Các pha trong block tôn trọng thứ tự được tài liệu mô tả; các phép H được định nghĩa bằng bảng thay vì suy ra từ số H.

**Alternatives considered**: Regex thay thế trực tiếp trên từng dòng khó xử lý word viết liền, nhánh, dấu thập phân và vị trí nguồn; chạy toàn bộ rồi tái dựng watch/path không hỗ trợ step/pause hoặc trạng thái lỗi một phần.

## R4 - G04 và G31

**Decision**: G04 Pn cộng n×0.001 s vào thời gian mô phỏng trên IS-B; G04 X dùng quy tắc dwell X ở mục 5.5; G04 không P/X là exact stop, không tăng thời gian và không tạo đoạn. G31 là một block linear skip độc lập: mặc định đi đến endpoint và ghi #5061–#5063 bằng endpoint. UI cho đặt *điểm skip kế tiếp* qua các địa chỉ #5061/#5062/#5063 trong khu set môi trường; chỉ áp dụng nếu điểm nằm trên đoạn G31 theo dung sai một bước. Sau block, #506x trở lại vai trò kết quả chỉ đọc từ NC và pending skip được tiêu thụ.

**Rationale**: Mục 5.5 xác nhận trường hợp G04 thiếu P/X; mục 4.5 và 15.2.2 xác nhận ý nghĩa G31/#506x. Giao diện đã có set biến hệ thống, nên không cần bộ điều khiển probe riêng.

**Alternatives considered**: Coi G04 không P là lỗi sẽ cản các luồng của file mẫu dù tài liệu đã định nghĩa; tự phát sinh tín hiệu skip không có dữ liệu máy; vẽ cả endpoint sau khi skip sớm sẽ sai quỹ đạo.

## R5 - Biến và quyền ghi

**Decision**: Registry tường minh cho từng dải/địa chỉ trong bảng Macro A, kèm `nc_write`, `ui_set`, `derived`, `environment_input`. Không mặc nhiên nhận toàn bộ số giữa hai đầu dải. Common #100–#149/#500–#531; #1–#99 là tool offset theo manual và vẫn dùng được làm input trong file mẫu. #1032/#1132 là packed bit với cập nhật hai chiều; #2000 là hằng 0; #504x/#502x theo trạng thái tọa độ; #5900 là pattern selection môi trường 0 (chưa chọn) hoặc 1–10. Set #506x qua UI trước G31 là pending skip, khác ghi vào biến chỉ đọc từ NC. Clear khôi phục baseline app cho mọi vùng, kể cả common giữ nguồn.

**Rationale**: Manual phân biệt biến common, offset, input, output, modal, position, argument. Một dictionary vô kiểu sẽ cho NC ghi biến chỉ đọc hoặc làm lệch packed/bit và tọa độ.

**Alternatives considered**: Cho mọi `#n` đọc/ghi đơn giản hơn nhưng sai nghĩa; cấm UI đặt biến chỉ đọc sẽ làm chương trình phụ thuộc I/O không chạy trong môi trường offline.

## R6 - Pattern Data Input và #5900

**Decision**: H90–H93 trong O9500–O9510 là khai báo metadata nhãn; giải mã nhóm ký tự 3 chữ số theo B-64304EN/02 chương 18, không đổi tọa độ/biến và không xây màn hình Pattern Data Input riêng. Có thể hiển thị tên biến đã giải mã cạnh watch. #5900 do UI đặt, code NC chỉ đọc, điều khiển nhánh :0001/:0002/:0009. Nếu H90–H93 xuất hiện ngoài ngữ cảnh đã xác định, báo thiếu ngữ nghĩa.

**Rationale**: Tài liệu chính thức chỉ ra O9500 định nghĩa menu, O9501–O9510 định nghĩa các mẫu. File mẫu dùng đúng nhóm số này. H90–H93 không nằm trong bảng phép toán H01–H86 của Macro A.

**Alternatives considered**: Coi chúng là phép tính hoặc no-op vô danh làm mất nghĩa; dựng màn hình pattern của FANUC là chức năng người dùng không yêu cầu.

## R7 - Lệnh phụ trợ và phụ thuộc máy

**Decision**: M08/M09/M10–M19 trong file mẫu chỉ ghi nhận sự kiện phụ trợ vào trạng thái hiện tại, không thay đổi dao hoặc input PLC; quy ước này hiện trong vùng trạng thái trước khi chạy. Lệnh chưa có ngữ nghĩa hình học hoặc macro được xác thực dừng với `unsupported`, chương trình, dòng và block. Không tự động đổi #100x sau M10/M11. G31 không có sự kiện skip dùng endpoint như manual.

**Rationale**: Chưa có tài liệu nhà chế tạo cho M-code và ánh xạ PLC, nhưng vẫn có thể mô phỏng phần hình học/biến có bằng chứng. Trạng thái dừng một phần được phân biệt với hoàn thành.

**Alternatives considered**: Đoán M-code là kẹp/nhả cụ thể sẽ có thể dẫn đến điều kiện sai; bỏ qua không thông báo khiến người dùng tin nhầm kết quả.

## R8 - Phản hồi UI và quỹ đạo lớn

**Decision**: Worker duy nhất sở hữu Session/VariableStore/Path, nhận command từ queue. `step()` là đơn vị hủy được; vòng chạy kiểm tra Pause/Stop và giới hạn sau mỗi block, gửi snapshot tối đa 10–20 lần/s, không gửi từng đoạn qua Tk. Path lưu danh sách đoạn đúng ở đơn vị integer; renderer canvas chỉ vẽ các đoạn thấy được trong viewport, dùng giảm mẫu khi cần để giữ số item hữu hạn, nhưng không làm mất dữ liệu logic. Ba hình chiếu XY/XZ/YZ dùng cùng dữ liệu; redraw khi zoom/resize hoặc snapshot theo đợt. Widget Tk chỉ được truy cập trên main thread.

**Rationale**: 100.000 đoạn không nên tạo 100.000 canvas item ở mỗi lần refresh; worker tách tính toán khỏi event loop để Pause/Stop phản hồi. Benchmark sau cập nhật đo core + 100 biến tự phát hiện/path sau mở file và đo riêng phản hồi UI theo spec.

**Alternatives considered**: Chạy cả vòng lặp trên Tk `after()` có thể vượt 100 ms giữa redraw; vẽ đủ 100.000 item liên tục tốn thời gian hơn tính toán; lưu path chỉ dưới dạng ảnh làm mất khả năng kiểm tra tọa độ.

## R9 - Variable Watch tự phát hiện (cập nhật 2026-11-12)

**Decision**: Session giữ tập địa chỉ đã được gán hoặc thay đổi và nguồn thay đổi mới nhất. Ghi NC và Set UI hợp lệ thêm địa chỉ sau khi commit, kể cả khi gán cùng giá trị cũ. Thay đổi trạng thái mô phỏng như tọa độ, modal, I/O và skip chỉ thêm các địa chỉ hệ thống có giá trị thực sự đổi. Với packed I/O, cả địa chỉ packed và bit liên quan có giá trị đổi đều xuất hiện. Chỉ đọc không thêm địa chỉ. Watch thủ công, nếu giữ trong UI, là danh sách quan sát trước riêng với tập tự phát hiện. Snapshot sắp xếp theo địa chỉ và chỉ chứa hợp của hai tập, không quét toàn bộ registry ở mỗi block. Clear xóa tập tự phát hiện và nguồn của phiên, giữ watch thủ công nếu có.

**Rationale**: Phân biệt hành động gán biến với thay đổi giá trị dẫn xuất giúp không bỏ sót phép gán cùng giá trị, đồng thời tránh hiện mọi biến hệ thống ở baseline. Ghi nhận tại ranh giới commit bảo đảm lỗi không làm bảng biến thay đổi. Theo dõi địa chỉ theo sự kiện giữ chi phí mỗi block thấp; gửi snapshot theo đợt giữ UI đáp ứng mục tiêu hiệu năng.

**Alternatives considered**: Quét toàn bộ danh mục biến sau mỗi block tốn chi phí và có thể hiện những biến chỉ được đọc; suy danh sách từ giá trị khác 0 bỏ sót phép gán 0; chỉ giữ watch thủ công trái FR-007.

## R10 - Dao động trục độc lập (cập nhật 2026-11-15)

**Decision (updated 2026-11-15)**: Ban đầu mỗi trục được thiết kế với độ lệch tương đối ±5 mm quanh tọa độ danh nghĩa. Quyết định hiện hành dùng cữ tọa độ máy tuyệt đối ±200 mm, tốc độ mặc định 50 mm/s. Pha vẫn là offset nội bộ; XYZ thực bị chặn tại cữ tuyệt đối và checkbox tắt/bật giữ chiều đảo. Ba hình chiếu cùng phạm vi để cữ chạm mép khung.

**Time decision (updated)**: Dùng đồng hồ đơn điệu và chạy chuyển động NC theo thời gian thật ở UI. G01/G31 dùng feed modal F (mm/phút), mặc định 2000 mm/phút khi chưa đặt hoặc bằng 0; G00 dùng rapid giả lập 6000 mm/phút. Chia block thành lát tối đa 10 ms, nội suy vị trí danh nghĩa + oscillator và phát path/snapshot liên tục; Pause/Stop được xử lý giữa các lát. Khi NC rỗi hoặc paused, oscillator tiếp tục theo thời gian thật. G04 P/X giữ nominal XYZ nhưng cũng chờ đủ dwell trong UI, tiến oscillator/path; Pause/Stop xử lý được giữa dwell. Headless vẫn tính ngay. Benchmark tốc độ engine tách khỏi playback.

**Geometry decision (updated for playback)**: Nội suy nominal tuyến tính theo đồng hồ thời gian thật của block; engine playback chia tối đa 10 ms mỗi lát và phát snapshot theo đợt. Khi oscillator bật, mỗi lát dùng cùng pha/thời lượng và phân đoạn thêm tại cữ để không bỏ điểm gãy. Thời gian idle/paused vẫn làm oscillator chạy. Path có nguồn `NC`, `OSC` hoặc kết hợp và các đoạn thẳng cùng hướng được gộp. Engine headless vẫn có thể tính endpoint trực tiếp cho unit test/benchmark. G31 kiểm tra skip theo các đoạn thực có thứ tự thời gian và dừng ở lần gặp đầu tiên.

**State decision**: Khởi tạo worker/machine state ngay khi mở app thay vì chỉ sau khi import NC. Import thay ProgramSet của cùng machine state, giữ checkbox/pha/path. Pause/Stop chỉ ngừng NC. Clear all vars và ZERO XYZ đặt vị trí thực 0 ngay, giữ checkbox/pha, chỉnh nominal tương ứng; Set #504x làm tương tự cho trục đặt. Clear Canvas xóa history nhưng không dừng oscillator. System position getters và TOOL XYZ đọc cùng tọa độ thực, nguồn thay đổi do dao động là `OSC`.

**Rationale**: Cữ tuyệt đối làm vị trí đảo chiều cố định khi checkbox bị tắt/bật và cho phép căn cữ trùng mép khung. Phân đoạn tại điểm phản xạ tạo quỹ đạo kết hợp; đồng hồ kiểm thử được và một thread sở hữu trạng thái giữ kết quả lặp lại được, đồng thời cho phép dao động chạy khi không có file NC.

**Alternatives considered**: Cữ tuyệt đối toàn máy sẽ cắt các chương trình NC hiện có dù chưa biết hành trình thật; chỉ vẽ hiệu ứng trên canvas làm sai vị trí biến hệ thống; lấy mẫu đều mỗi 20 ms có thể sinh quá nhiều đoạn và bỏ lỡ điểm chạm cữ nếu bước lớn; chờ thời gian thực cho từng block làm mất mục tiêu chạy mô phỏng nhanh.

## Research result

Không còn `NEEDS CLARIFICATION`. Các thông số máy chưa có được biểu diễn thành giả định công khai (metric IS-B, standard decimal point, cữ tuyệt đối ±200 mm, tốc độ mặc định 50 mm/s), không cản plan. Dao động là mô hình mô phỏng, không tuyên bố là hành vi FANUC hoặc giới hạn máy thật.
