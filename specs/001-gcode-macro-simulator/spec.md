# Feature Specification: Mô phỏng G-code Macro A

**Feature Branch**: Không tạo nhánh; định vị feature bằng `.specify/feature.json`.

**Created**: 2026-11-10

**Updated**: 2026-11-15

**Status**: Đã triển khai và kiểm chứng; xem [simulation-results.md](simulation-results.md) để biết các ca đã chạy và kết quả benchmark.

**Input**: Yêu cầu gốc: mô phỏng Macro A từ PDF/NC với chọn chương trình, biến và quỹ đạo. Bổ sung 2026-11-15: ba checkbox X/Y/Z; mỗi trục được bật tự dao động qua lại giữa các cữ kể cả khi không chạy NC; chuyển động này có thể làm đổi đường dao khi NC chạy.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Chọn và chạy đúng chương trình (Priority: P1)

Người dùng mở một hoặc nhiều file NC, chọn chương trình bắt đầu và chạy mô phỏng. Một file có thể chứa nhiều chương trình độc lập; chương trình con có thể nằm trong tập file đã mở.

**Why this priority**: Luồng thực thi đúng là điều kiện để biến và quỹ đạo có ý nghĩa.

**Independent Test**: Mở file root, chọn :0010, đặt #32=10000, chạy từ XYZ=0; kết thúc tại X=10 mm và không chạy sang :0011.

**Acceptance Scenarios**:

1. **Given** file `All program may mai FS- OA.NC`, **When** mở file, **Then** danh sách có đủ 31 chương trình riêng biệt, giữ số 0 đầu, chọn được từng chương trình.
2. **Given** :0004 và input hợp lệ theo ca D trong source-notes, **When** gặp M98P9001, **Then** chạy :9001, chia sẻ biến Macro A và M99 trở về lệnh sau lời gọi trước khi M30 kết thúc :0004.
3. **Given** nhiều chương trình có cùng N110, **When** nhảy H80–H86, **Then** chỉ tìm nhãn trong chương trình hiện tại theo hướng tìm của tài liệu.
4. **Given** phiên đang chạy, **When** Pause, Step, Resume hoặc Stop, **Then** trạng thái biến, tọa độ và block hiện tại tương ứng được hiển thị; Step xử lý một block kể cả block macro.
5. **Given** :9500–:9506 chứa các khai báo Pattern Data Input đã được nhận dạng, **When** chạy, **Then** lưu metadata nhãn menu/mẫu/biến, không tạo chuyển động và không dừng như lệnh không hỗ trợ.
6. **Given** :0009 và một pattern number đặt qua #5900, **When** chạy, **Then** điều kiện đọc giá trị selection giả lập và đi đúng nhánh; dừng rõ nếu dừng ở lệnh máy chưa hỗ trợ.

---

### User Story 2 - Tự động theo dõi, set và clear biến (Priority: P1)

Người dùng xem tự động mọi biến đã được chương trình gán, được mô phỏng cập nhật hoặc được người dùng set, rồi có thể đặt giá trị và xóa toàn bộ trạng thái biến. Người dùng không cần add địa chỉ vào danh sách trước khi biến xuất hiện. Cùng khu vực này cho đặt input môi trường giả lập cho các biến hệ thống chỉ đọc từ NC.

**Why this priority**: Macro thực tế phụ thuộc biến công nghệ, vị trí và tín hiệu máy.

**Independent Test**: Không add watch trước; đặt #29=10000, chạy :0003 và kiểm tra #29 cùng #5043 tự xuất hiện với giá trị/nguồn đúng; đặt #1009 và kiểm tra #1009/#1032 tự xuất hiện, sau đó Clear.

**Acceptance Scenarios**:

1. **Given** dừng/tạm dừng và Variable Watch chưa có địa chỉ đó, **When** người dùng đặt một biến hợp lệ, **Then** biến tự xuất hiện ngay với giá trị hiện tại và nguồn là người dùng; block tiếp theo dùng giá trị mới, còn input không hợp lệ giữ nguyên trạng thái.
2. **Given** #1009 là input chỉ đọc từ NC, **When** đặt qua giao diện môi trường, **Then** thay đổi input giả lập; lệnh NC ghi vào #1009 vẫn bị từ chối.
3. **Given** input=0, **When** đặt #1009=1, **Then** #1032=512; đặt #1032=240 làm input bit 4–7 bằng 1, các bit khác bằng 0. Output bit và #1132 cũng đồng bộ hai chiều.
4. **Given** tạm dừng trong vòng đọc input, **When** đổi tín hiệu và Resume, **Then** nhánh tiếp theo dùng input mới, không tự sinh phản hồi PLC.
5. **Given** chương trình gán biến macro và chuyển động làm thay đổi biến vị trí/modal, **When** chạy hoặc Step mà không add watch trước, **Then** mỗi biến được gán hoặc thay đổi tự xuất hiện một lần trong Variable Watch với giá trị mới nhất và nguồn thay đổi.
6. **Given** có biến, override và quỹ đạo, **When** Clear all vars, **Then** dừng phiên, reset cả biến lưu giữ và override, tái tính biến hệ thống dẫn xuất, giữ nguyên quỹ đạo đã vẽ và xóa các dòng tự phát hiện khỏi Variable Watch; giữ file và chương trình được chọn.
7. **Given** input thập phân, vượt miền số hoặc địa chỉ không hợp lệ, **When** set, **Then** có lỗi tại thao tác và không thay đổi trạng thái hoặc danh sách Variable Watch.

---

### User Story 3 - Xem quỹ đạo dao (Priority: P1)

Người dùng xem đường đi XYZ và vị trí dao từ các block NC đã chạy cùng chuyển động dao động độc lập khi được bật.

**Why this priority**: Là đầu ra trực quan chính được yêu cầu.

**Independent Test**: Chạy :0003/:0010/:0100 từ baseline đã biết, kiểm tra trục, hướng, chiều dài và tọa độ cuối.

**Acceptance Scenarios**:

1. **Given** XYZ=0, #29=10000, **When** chạy :0003, **Then** một đoạn Z từ 0 đến 10 mm, vị trí cuối (0,0,10), #5043=10000.
2. **Given** XYZ=0, **When** chạy :0100 với G00G91X-100., **Then** đoạn chạy nhanh đến X=-100 mm; dấu thập phân của literal được hiểu đúng.
3. **Given** block chỉ có tọa độ, **When** thực thi, **Then** giữ mode chuyển động, giữ các trục không được lệnh thay đổi, áp dụng đúng G90/G91.
4. **Given** G31 không có skip giả lập, **When** chạy, **Then** đi hết block và cập nhật vị trí skip bằng điểm cuối theo PDF; nếu có điểm skip hợp lệ được đặt, dừng đoạn tại điểm đó.
5. **Given** lỗi hoặc giới hạn thực thi, **When** xem hình, **Then** chỉ có các đoạn đã chạy và trạng thái chưa hoàn tất.
6. **Given** đã có quỹ đạo, **When** chọn/chạy chương trình khác hoặc Clear all vars, **Then** quỹ đạo cũ vẫn hiển thị và các chuyển động tiếp tục được nối vào đó.
7. **Given** có quỹ đạo tích lũy, **When** nhấn Clear Canvas, **Then** chỉ xóa các đoạn đang hiển thị; tọa độ, biến và lựa chọn chương trình giữ nguyên, các chuyển động tiếp theo được vẽ mới.
8. **Given** dao đang ở tọa độ khác gốc, **When** nhấn ZERO XYZ, **Then** vị trí XYZ và các biến vị trí dẫn xuất về 0 ngay, không tạo đoạn chuyển động; path cũ và các biến khác vẫn giữ nguyên.
9. **Given** có hoặc chưa có đoạn path, **When** xem Tool Path, **Then** tọa độ XYZ hiện tại được ghi rõ bằng mm và marker riêng hiện ở đúng vị trí trên cả ba hình chiếu; marker cập nhật sau Zero, Set vị trí, Step và Run.

---

### User Story 4 - Dùng giao diện tối giản để chạy file mẫu (Priority: P2)

Người dùng thao tác trong ba vùng chính: chương trình, biến, quỹ đạo; chữ lớn monospace. Bàn giao triển khai có kết quả chạy thật tái lập được trên file root.

**Why this priority**: Kiểm chứng app xử lý đúng dữ liệu của người dùng và dễ sử dụng.

**Independent Test**: Dùng app thực hiện các ca source-notes, đối chiếu input, chương trình, kết quả biến/tọa độ và trạng thái cuối.

**Acceptance Scenarios**:

1. **Given** màn hình 1366×768, phóng đại 100%, **When** sử dụng, **Then** NC/giá trị biến monospace tối thiểu 20 px, nhãn/nút tối thiểu 18 px, không chồng lấn và thao tác chính luôn truy cập được.
2. **Given** app đã triển khai và file mẫu nguyên bản, **When** bàn giao, **Then** có kết quả chạy thật ca chuyển động đơn và ít nhất một lời gọi M98/M99, kèm input và giới hạn; kỳ vọng tính tay không được coi là bằng chứng chạy app.
3. **Given** chương trình thiếu định nghĩa hoặc chờ I/O, **When** chạy, **Then** phân biệt hoàn thành, tạm dừng, lỗi, giới hạn và thiếu định nghĩa; không báo mô phỏng toàn bộ máy đã thành công.

---

### User Story 5 - Dao động X/Y/Z độc lập với NC (Priority: P1)

Người dùng bật riêng từng checkbox X, Y, Z trong vùng Tool Path. Trục được bật tự dao động từ vị trí hiện tại qua lại giữa hai cữ giả lập ngay khi app đang mở, kể cả chưa chọn/chạy chương trình. Khi NC chạy, vị trí dao thực tế là chuyển động được NC yêu cầu cộng với dao động đang diễn ra, nên quỹ đạo quan sát được có thể lệch hoặc gấp khúc so với quỹ đạo NC thuần.

**Why this priority**: Đây là tác động trực tiếp lên vị trí dao và hình học đường chạy, không chỉ là hiệu ứng hiển thị.

**Independent Test**: Từ XYZ=0, chỉ bật X. Sau 4 s dao ở X=+200 mm, sau 12 s ở X=−200 mm và tự đổi chiều tại mỗi cữ tuyệt đối, không cần chạy NC. Từ một phiên mới với X bật, chạy :0003 với #29=10000, F2000: path thực có X tăng trong khi Z đi từ 0 đến 10 mm; khi không bật checkbox, kết quả cũ vẫn là đoạn Z thuần.

**Acceptance Scenarios**:

1. **Given** không có chương trình đang chạy, **When** bật X, Y hoặc Z, **Then** chỉ trục được bật tự dịch chuyển, marker TOOL XYZ và biến vị trí đổi theo thời gian; checkbox có hiệu lực ngay cả trước khi mở file NC.
2. **Given** X bắt đầu tại tọa độ máy 0 và chiều dương, **When** chạy đến cữ tuyệt đối +200 mm sau 4 s, **Then** trục đổi sang chiều âm không vượt cữ; đến tọa độ −200 mm sau 12 s thì đổi lại chiều dương. Bước thời gian lớn đi qua nhiều cữ vẫn cho vị trí và chiều đúng.
3. **Given** đang bật nhiều trục, **When** các trục chạm cữ ở thời điểm khác nhau, **Then** mỗi trục đảo chiều độc lập; tắt một checkbox không làm đổi pha/hướng của trục còn lại hoặc làm dao nhảy vị trí.
4. **Given** X đang dao động, **When** NC thực hiện G00/G01/G31, **Then** quỹ đạo thực và tọa độ/biến vị trí phản ánh tổng chuyển động; path có điểm gãy ở mỗi lần chạm cữ, kể cả giữa một block dài.
5. **Given** NC ở ready, paused, stopped, completed, error, unsupported hoặc limit, **When** còn checkbox bật, **Then** dao động vẫn tiếp diễn; Pause/Stop chỉ dừng NC. Clear Canvas xóa lịch sử path nhưng chuyển động tiếp theo lại vẽ; Clear all vars và ZERO XYZ đưa vị trí hiện tại về 0 tức thời nhưng không tắt checkbox.
6. **Given** tất cả checkbox tắt, **When** chạy các ca NC cũ, **Then** tọa độ, biến và quỹ đạo giữ đúng hành vi hiện tại, không phát sinh đoạn dao động.

### Edge Cases

- Trùng số chương trình trong hoặc giữa các file: báo trùng, không tự chọn bản để chạy.
- Có %, tiền tố truyền tệp &HE:%, dòng trống, :nnnn/Onnnn, G1/G01, M2/M02, word viết liền: nhận dạng và giữ ánh xạ dòng nguồn.
- Đích nhảy là biến, nhãn lặp hoặc mất nhãn: tìm theo PDF hoặc báo lỗi nếu không có đích.
- M99 trong chương trình được chọn trực tiếp: kết thúc lượt chạy, báo không có caller; đây là quy ước app.
- Chia 0, căn âm, BCD sai hoặc tràn số: dừng trước khi ghi kết quả phép tính. Với block vừa chuyển động vừa M98, chuyển động diễn ra trước lời gọi theo PDF; nếu lời gọi lỗi thì quỹ đạo đã chạy vẫn còn.
- Vòng lặp vô hạn hoặc input đứng yên: không khóa giao diện; người dùng vẫn Pause/Stop được.
- G04 không có P/X trong file mẫu: exact stop theo B-62574EN/02 mục 5.5, không phát sinh dwell hay chuyển động.
- H90–H93, #5900 và M-code phụ thuộc máy: xử lý minh bạch theo FR-013.
- Một biến chỉ được đọc khi chưa từng được gán/thay đổi trong phiên: không tự xuất hiện trong Variable Watch chỉ vì thao tác đọc.
- Một biến được gán lặp lại bởi chương trình, chương trình con, hệ thống mô phỏng hoặc người dùng: chỉ có một dòng; giá trị và nguồn được cập nhật theo lần thay đổi mới nhất.
- Phép gán thất bại hoặc block dừng trước khi commit: không tạo dòng Variable Watch mới và không thay đổi dòng hiện có.
- Bật/tắt một trục đúng lúc đang ở cữ hoặc trong lúc NC chạy: không vượt cữ, không tạo đoạn nhảy vị trí; chuyển động tiếp sau bắt đầu tại vị trí hiện tại.
- Một bước thời gian đi qua nhiều cữ hoặc ba trục chạm cữ cùng lúc: phản xạ đủ số lần, ghép thành các đoạn liên tục, không bỏ qua điểm đổi chiều.
- G31 có điểm skip giả lập khi dao động đang bật: dùng lần gặp đầu tiên trên quỹ đạo thực; kết quả #5061–#5063 là tọa độ thực tại điểm dừng.
- Dwell, Pause, M00, Stop, hoàn thành, lỗi hoặc chạm giới hạn block NC: đồng hồ dao động vẫn tiến; số block NC đã chạy không tăng vì dao động.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: MUST mở một/nhiều file NC, liệt kê và chọn chương trình bắt đầu; nhận :nnnn và Onnnn, giữ nguyên file nguồn, không tự chạy nối tiếp các chương trình độc lập.
- **FR-002**: MUST mô phỏng FANUC Custom Macro A theo B-62574EN/02 chương 15 và B-61392E/03 mục 17.1. Khi khác biệt, ưu tiên mô tả chi tiết của B-62574EN/02; quy tắc số học, biến và điều khiển phải đối chiếu nguồn.
- **FR-003**: MUST hỗ trợ G65 H01–H05, H11–H13, H21–H28, H31–H34, H80–H86, H99 của Custom Macro A và khai báo Pattern Data Input H90–H93 trong ngữ cảnh chương trình định nghĩa màn hình O9500–O9510 theo B-64304EN/02 chương 18. Toán hạng Q/R cần cho phép tính nhưng bị bỏ trống được coi bằng 0 theo mục 15.2.3. H90 định nghĩa tiêu đề menu; H91 tên mẫu và chỉ số menu 1–10; H92 tiêu đề màn hình macro; H93 tên biến và địa chỉ. H85 là >=; H86 là <=; H99 alarm 500+n. H90–H93 là metadata, không tạo chuyển động; giải mã chuỗi ký tự theo mã ký tự của manual khi cần nhãn. Không nhận chúng như phép toán macro ở nơi khác.
- **FR-004**: MUST dùng số nguyên có dấu 32 bit của Macro A, cắt phần lẻ về 0 sau mỗi phép toán, góc theo 0.001 độ. X#100 khi #100=10 nghĩa là 0.01 mm trong metric. Với file mẫu, mặc định kiểu nhập standard của tham số 051#7: X1000 = 1 mm, X1000. = 1000 mm; biến tọa độ vẫn là số bước nhỏ nhất. Không áp dụng ngữ nghĩa số thực Macro B. Ngoài miền hợp lệ phải báo lỗi.
- **FR-005**: MUST xử lý M98/M99, số lần lặp lời gọi tối đa 999 theo định dạng P của tài liệu và tối đa 4 tầng gọi Macro A; G66/G67, biến argument/flag theo mục 15.1. Lời gọi qua M/T chỉ có hiệu lực nếu có ánh xạ tham số được xác định, không tự suy diễn ánh xạ máy.
- **FR-006**: MUST có Run, Pause/Resume, Step, Stop và trạng thái chương trình/block hiện tại. M00 tạm dừng; M02/M30 kết thúc chương trình hiện tại. Step dừng sau mỗi block kể cả macro để quan sát biến.
- **FR-007**: Variable Watch MUST tự động liệt kê, không cần add trước: (a) mọi biến được NC gán trong chương trình chính hoặc chương trình con; (b) mọi biến hệ thống/dẫn xuất thay đổi do trạng thái mô phỏng đã commit, gồm vị trí, modal, I/O và kết quả skip khi có thay đổi; và (c) mọi biến được người dùng set hợp lệ. Mỗi địa chỉ chỉ có một dòng với giá trị hiện tại, loại/mô tả, quyền ghi và nguồn thay đổi gần nhất. Danh sách cập nhật định kỳ khi chạy và ngay sau set/step/dừng/kết thúc. Chỉ đọc một biến chưa được gán hoặc chưa thay đổi không làm biến đó tự xuất hiện. Giao diện MAY cho phép người dùng thêm trước một địa chỉ để quan sát trước khi nó thay đổi, nhưng khả năng tự động liệt kê không được phụ thuộc vào thao tác này.
- **FR-008**: MUST set biến khi dừng/tạm dừng, phân biệt ghi từ NC với đặt input môi trường. Tọa độ ban đầu đặt qua giao diện phải cập nhật vị trí thực của mô phỏng và các biến dẫn xuất nhất quán; không sửa riêng bản sao biến vị trí.
- **FR-009**: MUST có danh mục các địa chỉ Macro A được tài liệu liệt kê: common #100–#149/#500–#531; offset #1–#99/#2000/#2001–#2200; input #1000–#1015/#1032; output #1100–#1115/#1132/#1133; #3901/#3902; địa chỉ modal trong #4001–#4120, vị trí trong #5001–#5083, argument/flag #8000/#8100 được các bảng chỉ định; và #5900 là số Pattern Data Input được chọn. #5900 là input selection môi trường giả lập: 0 nghĩa là chưa chọn, 1–10 là số menu; có thể watch/set bằng giao diện vì máy/tool external signal không tồn tại trong app; ghi NC vào #5900 bị từ chối. Không coi mọi số nằm giữa hai đầu khoảng là hợp lệ. #2000 luôn đọc 0. Không quảng cáo biến riêng Macro B là biến Macro A.
- **FR-010**: MUST tuân thủ quyền ghi NC của PDF; giao diện cho đặt môi trường của input chỉ đọc, đồng bộ packed/bit và ghi rõ giá trị giả lập. Không tự đổi input theo output. Biến modal/vị trí phải theo trạng thái đã chạy.
- **FR-011**: Clear all vars MUST đưa common kể cả loại lưu giữ, offset, output và override về baseline: metric XYZ=0, offset=0, G90/G00, input/output/common=0; tái tính biến modal/vị trí/argument. Dừng phiên NC và xóa tập biến tự phát hiện khỏi Variable Watch nhưng giữ quỹ đạo tích lũy, file/chương trình được chọn. Dao động trục đang bật tiếp tục chạy: XYZ=0 tại đúng thời điểm Clear và có thể đổi ở nhịp kế tiếp. Watch thủ công nếu có được giữ ở giá trị baseline. Đây là reset app, khác quy tắc mất nguồn của CNC.
- **FR-012**: MUST dựng quỹ đạo XYZ theo chuyển động NC đã chạy và dao động trục đã bật; hỗ trợ G00/G01, G90/G91, G04, G31 và kế thừa mode. Hiển thị XYZ thực tế hiện tại theo mm và marker riêng trên hình chiếu XY/XZ/YZ, đơn vị, tỷ lệ hình học, phân biệt nhanh/chạy dao/dao động. Path tích lũy xuyên suốt chọn/chạy chương trình và Clear all vars; chỉ Clear Canvas xóa danh sách đoạn đã vẽ. G31 dùng điểm cuối khi không có skip hoặc điểm skip được cung cấp rõ; G04P dùng 0.001 s trên IS-B; G04 không P/X là exact stop.
- **FR-013**: MUST báo nguồn/dòng và dừng ở lệnh không định nghĩa. Pattern Data Input declarations chỉ được nhận diện trong vùng định nghĩa O9500–O9510; ngoài vùng đó dừng nếu H-code không có ngữ nghĩa xác định. #5900 là pattern selection theo B-64304EN/02 chương 18; không mô phỏng màn hình Pattern Data Input của FANUC hoặc hành vi PLC/external signal. M08/M09/M10–M19 có thể ghi nhận là sự kiện phụ trợ không gây chuyển động/phản hồi PLC trong mô phỏng hình học; phải hiển thị quy ước trước chạy.
- **FR-014**: MUST giới hạn 1.000.000 block NC/lượt, dừng NC với trạng thái giới hạn và giữ kết quả một phần; Pause/Stop phải dùng được cả trong dwell và phản hồi trong tối đa 20 ms. Dao động không tính là block NC và tiếp tục nếu checkbox còn bật.
- **FR-015**: MUST chỉ có mở/chọn/chạy chương trình, watch/set/clear biến, quỹ đạo và ba checkbox dao động trong vùng Tool Path; trạng thái/lỗi/môi trường cần thiết đặt trong các vùng này. Không thêm tài khoản, cloud, NC editor, CAM, postprocessor, điều khiển máy, xuất báo cáo trong app hoặc dashboard. Cỡ chữ theo Story 4.
- **FR-016**: Bàn giao triển khai MUST dùng nguyên file NC root: nhận đủ 31 điểm bắt đầu, chạy ca chuyển động đơn và M98/M99, ghi input giả lập, kết quả biến/tọa độ/quỹ đạo, trạng thái cuối và hạn chế. Ghi riêng chương trình chưa thể hoàn tất; không tự chạy nối tiếp 31 chương trình.
- **FR-017**: MUST có đúng ba checkbox độc lập X/Y/Z trong Tool Path, mặc định tắt mỗi lần mở app. Bật trục nào thì trục đó bắt đầu dao động ngay từ độ lệch 0 theo chiều dương, không cần file/chương trình hay nút Run. Chọn/chạy chương trình, Pause/Stop, M00, hoàn thành, lỗi hoặc giới hạn NC không tự thay đổi checkbox; tắt trục giữ nguyên vị trí dao thực tại và ngừng dao động trục đó.
- **FR-018**: MUST cung cấp Clear Canvas để xóa riêng quỹ đạo tích lũy, giữ nguyên tọa độ, biến, trạng thái thực thi, chương trình được chọn và môi trường; các chuyển động sau đó tiếp tục tạo đường dao mới. Lệnh có thể xử lý tại ranh giới block khi chương trình đang chạy.
- **FR-019**: MUST cung cấp ZERO XYZ để đặt vị trí dao thực về (0,0,0) ngay và cập nhật các biến vị trí dẫn xuất, không tạo đoạn dao hoặc đổi biến khác/path. Checkbox đang bật không bị tắt, nên vị trí có thể đổi ở nhịp dao động kế tiếp. Lệnh được xử lý tuần tự ở ranh giới block khi chương trình đang chạy.
- **FR-020**: Mỗi trục bật MUST dao động độc lập giữa tọa độ máy tuyệt đối −200 mm và +200 mm, tốc độ 50 mm/s, phản xạ đúng tại cữ, không vượt cữ kể cả khi một lần cập nhật thời gian đi qua nhiều cữ. Đây là cữ của mô phỏng và là giới hạn hiển thị chung cho ba hình chiếu, không phải giới hạn máy thật.
- **FR-021**: Vị trí dao thực MUST bằng vị trí danh nghĩa NC cộng độ lệch dao động từng trục; G90/G91 thay đổi vị trí danh nghĩa, còn dao động tự tiến theo thời gian. TOOL XYZ, marker, quỹ đạo thực và các biến hệ thống vị trí #5001–#5003/#5021–#5023/#5041–#5043 phản ánh vị trí thực; Variable Watch ghi nguồn dao động khi chỉ dao động làm biến đổi tọa độ.
- **FR-022**: MUST phát chuyển động NC theo thời gian thực thay vì cập nhật endpoint tức thời. G01/G31 dùng F modal (mm/phút; F ghi trong block cập nhật tốc độ cho các block sau), F mặc định mô phỏng là 2000 mm/phút nếu chưa được đặt; G00 dùng rapid mặc định 6000 mm/phút. Thời lượng block là quãng đường danh nghĩa chia cho tốc độ tương ứng; nội suy vị trí danh nghĩa, oscillator và path theo thời gian, chia bước tối đa 10 ms và cập nhật UI liên tục. Khi checkbox bật, đường thực là tổng hợp NC với dao động; path giữ mọi điểm chạm cữ và điểm đổi hướng. Pause/Stop phải được xử lý giữa block đang chạy hoặc dwell. G04 P/X phải giữ XYZ danh nghĩa tại chỗ đủ dwell duration theo thời gian thực trong UI playback, đồng thời oscillator tiếp tục cập nhật path và tọa độ thực; engine headless vẫn tính ngay.
- **FR-023**: Bật/tắt checkbox, Clear Canvas, Clear all vars, ZERO XYZ và Set tọa độ #5041–#5043 MUST không tạo đoạn nhảy giả trên path. Khi tắt trục, vị trí thực tại được giữ, độ lệch được nhập vào tọa độ danh nghĩa; các trục khác tiếp tục. Clear Canvas không tắt dao động; từ vị trí sau Clear, các đoạn dao động mới lại được ghi.
- **FR-024**: Với G31 và dao động bật, điểm skip hợp lệ MUST được xét trên quỹ đạo thực theo thứ tự thời gian; dừng tại lần gặp đầu tiên và ghi #5061–#5063 bằng tọa độ thực. Nếu không gặp điểm skip, dùng endpoint thực như hiện tại.
- **FR-025**: MUST giữ phản hồi UI khi dao động chạy rỗi: TOOL XYZ/marker/Variable Watch cập nhật ít nhất 10 lần/s, checkbox và Pause/Stop có phản hồi trong 100 ms. Path chỉ lưu các điểm đổi hướng hoặc chuyển động cần thiết, không tạo đoạn trùng thẳng theo mỗi lần vẽ lại; hiệu năng SC-004 khi cả ba checkbox tắt phải giữ nguyên.

### Key Entities *(include if feature involves data)*

- **Tập chương trình**: File nguồn, số chương trình, nhãn hiển thị giữ số 0 đầu, dòng nguồn, quan hệ gọi.
- **Block**: Lệnh, nhãn N, vị trí nguồn, trạng thái trước/sau.
- **Phiên mô phỏng**: Điểm bắt đầu, chương trình hiện tại, tầng gọi, mode, vị trí, số block, thời gian mô phỏng, lý do dừng.
- **Biến**: Địa chỉ, loại, số nguyên, mô tả, quyền ghi, trạng thái đã được gán/thay đổi trong phiên, nguồn thay đổi gần nhất và trạng thái được người dùng thêm trước nếu có.
- **Môi trường**: Baseline tọa độ/offset, input I/O, điểm skip, input mở rộng.
- **Trục dao động**: X/Y/Z, trạng thái checkbox, offset pha so với tọa độ danh nghĩa, hướng, hai cữ tọa độ máy tuyệt đối ±200 mm và tốc độ.
- **Đồng hồ mô phỏng**: Thời điểm và thời lượng dùng để tiến pha dao động khi NC chạy hoặc đứng yên.
- **Quỹ đạo**: Đầu/cuối XYZ thực, kiểu chuyển động (NC/dao động/kết hợp), đơn vị; block nguồn khi có NC, hoặc dấu nguồn dao động khi chạy rỗi.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: File mẫu hiển thị đủ 31 chương trình, sẵn sàng chọn trong 1 giây sau mở trên máy kiểm thử có ghi cấu hình; không chạy ngoài chương trình được chọn và các lời gọi của nó.
- **SC-002**: 100% ca đối chiếu các nhóm lệnh FR-003–FR-005 và nhóm biến FR-009 đúng ví dụ hoặc tính toán độc lập từ PDF, bao gồm số âm, cắt phần lẻ, đơn vị, I/O và quyền ghi.
- **SC-003**: Ca :0003/:0010/:0100 có vị trí cuối, chiều dài và hướng đúng trong 0.001 mm metric; ca chương trình con đúng điểm quay về và biến chia sẻ.
- **SC-004**: Benchmark engine không bật real-time playback với 100 biến tự động được theo dõi và 100.000 block tạo 100.000 đoạn phải hoàn tất trong 3 giây. Ở chế độ UI phát chuyển động thật, thời gian G01/G31 phải khớp quãng đường/F trong sai số ±50 ms cho fixture ngắn; G00 dùng rapid rate. Pause/Stop phản hồi trong 100 ms; Variable Watch cập nhật ít nhất 10 lần/giây. Ghi cấu hình máy và tách riêng thời gian parse, engine benchmark và playback.
- **SC-005**: 100% ca lỗi/thiếu định nghĩa/giới hạn/ghi biến chỉ đọc dừng có lý do và dòng nguồn; không báo hoàn thành sai.
- **SC-006**: Người dùng mở file, chọn chương trình, set 3 biến và chạy xem các biến chương trình/hệ thống tự xuất hiện cùng tọa độ cuối trong 2 phút theo hướng dẫn ngắn; không cần add watch và đạt bố cục/cỡ chữ Story 4.
- **SC-007**: Clear all vars đưa 100% biến/override đã đặt về baseline FR-011 tại thời điểm nhấn, giữ quỹ đạo và xóa các dòng tự phát hiện, đồng thời giữ file/chương trình được chọn; trục đang bật có thể làm vị trí đổi ở nhịp tiếp theo.
- **SC-008**: Chọn/chạy hai chương trình liên tiếp vẫn giữ đủ đoạn đã chạy; Clear Canvas xóa hết đoạn mà không đổi XYZ/biến/chương trình, và chuyển động kế tiếp được hiển thị.
- **SC-009**: ZERO XYZ đưa cả ba trục và biến vị trí tương ứng về 0 tại thời điểm nhấn, giữ nguyên path và biến không liên quan; khi checkbox tắt, block chuyển động sau đó bắt đầu từ gốc.
- **SC-010**: Với X bật từ tọa độ máy 0, X đạt +200 mm sau 4 s, −200 mm sau 12 s và +200 mm sau 20 s (sai số vị trí ≤0,001 mm); Y/Z tắt giữ nguyên.
- **SC-011**: Với chỉ X bật từ pha 0, :0003 có #29=10000 và F2000 tạo quỹ đạo thực từ (0,0,0) đến (15,0,10) mm trong khoảng 0,3 s thời gian thật; UI hiển thị các vị trí trung gian. Cùng ca khi checkbox tắt kết thúc ở (0,0,10) mm sau khoảng 0,3 s. Trường hợp chạm cữ giữa một block phải có điểm gãy đúng cữ.
- **SC-012**: Trong một phút không chạy NC, ba trục bật vẫn di chuyển và đảo chiều đúng; Pause/Stop/M00/kết thúc không làm dừng dao động; tắt một trục không làm vị trí dao nhảy hoặc thay đổi chu kỳ hai trục còn lại.
- **SC-013**: Khi dao động chạy, hiển thị vị trí/watch cập nhật ≥10 lần/s và thao tác checkbox, Pause, Stop phản hồi ≤100 ms trên máy kiểm thử; benchmark SC-004 với checkbox tắt không suy giảm quá 10% so với bản trước.

## Assumptions

- Ngôn ngữ phiên bản này là Custom Macro A, phù hợp macro trong NC mẫu. Các chương Macro B dùng để phân biệt cú pháp, không mở rộng thành trình thông dịch Macro B hay toàn bộ chức năng CNC trong sách.
- PDF là chuẩn ngôn ngữ; NC là input, không đủ để suy ra các mở rộng nhà chế tạo.
- Mặc định metric hệ IS-B bước 0.001 mm, tham số 051#7 theo standard decimal point, không compensation hình học; gốc máy và phôi trùng nhau khi offset=0. Đây là cấu hình giả lập cho file mẫu vì chưa có bản ghi tham số máy thật.
- Mô phỏng offline trên máy tính, không CNC/PLC thật; input=0 là baseline giả lập được công bố, không phải trạng thái máy xác minh.
- Ba checkbox mặc định tắt và không lưu qua lần đóng/mở app. “Bật máy” trong yêu cầu được hiểu là app đang mở: sau khi người dùng bật checkbox, dao động chạy cả khi chưa chọn chương trình hoặc NC đã dừng.
- Cữ dao động giả lập là tọa độ máy tuyệt đối ±200 mm, không đại diện cho công tắc giới hạn hành trình thật. Tốc độ mặc định là 50 mm/s. Các con số này là mặc định của tính năng vì chưa có thông số máy/cữ thực; không thêm ô chỉnh thông số vào UI phiên này. Ba hình chiếu khóa cùng tỷ lệ theo cữ ±200 mm để dao chạm sát mép khung.
- F của chuyển động G01/G31 được hiểu là mm/phút và block chạy trong thời gian tương ứng ở UI. Feed modal được giữ qua block; mặc định simulator là 2000 mm/phút trước F đầu tiên hoặc khi F=0. G00 dùng rapid mặc định 6000 mm/phút. Dao động chạy theo thời gian thật khi NC đứng yên, cùng với chuyển động khi NC chạy và suốt G04 dwell; UI playback chờ đủ thời lượng G04 P/X, engine headless vẫn tính ngay.
- Checkbox bật lần đầu giữ vị trí hiện tại và bắt đầu đi theo chiều dương; checkbox tắt giữ nguyên vị trí thực rồi nhập offset vào tọa độ danh nghĩa. Khi bật lại, chiều đảo trước đó được giữ nguyên để vị trí đổi chiều luôn cố định trong hệ tọa độ máy.
- Chọn chương trình khác/chạy lại giữ quỹ đạo đã tích lũy, biến và vị trí hiện tại. Chỉ Clear Canvas xóa quỹ đạo; Clear all vars về baseline biến/vị trí nhưng giữ quỹ đạo. Không yêu cầu lưu phiên qua đóng app.
- Variable Watch là danh sách biến đã được gán/thay đổi trong phiên, không phải danh mục toàn bộ địa chỉ được hỗ trợ. Giá trị hệ thống ở baseline không tự xuất hiện cho đến khi thay đổi, được người dùng set hoặc được thêm trước để quan sát nếu giao diện giữ tùy chọn đó.
- Input ví dụ phải ghi rõ là giả định. Pattern Data Input H90–H93 và #5900 được định nghĩa bởi B-64304EN/02, nhưng phạm vi UI của app chỉ cho chọn chương trình và đặt/watch biến; không xây menu nhập pattern chuyên dụng hay giả lập tín hiệu ngoài.
- Constitution hiện tại còn placeholder, chưa có nguyên tắc dự án đã phê chuẩn. Không có extensions.yml hoặc hook specify.
- Bằng chứng và kỳ vọng chạy mẫu nằm tại [source-notes.md](source-notes.md). Kết quả mô phỏng thực tế chỉ được xác nhận sau khi app đã triển khai và chạy.
