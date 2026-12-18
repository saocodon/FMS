# Simulation and UI Contract

Giao diện chỉ có ba vùng: chương trình/điều khiển, Variable Watch/set/clear biến, và quỹ đạo. Bảng biến tự phát hiện các địa chỉ được gán hoặc thay đổi, không yêu cầu Watch add. Contract này xác định kết quả quan sát được và thông điệp giữa main thread Tk với worker; không mở public API hoặc mạng.

## UI commands

| Command | Đầu vào | Điều kiện | Kết quả |
| --- | --- | --- | --- |
| Open | Một hoặc nhiều đường dẫn `.NC` | Không có lượt chạy đang chạy; có thể Stop trước | Import thành ProgramSet, liệt kê chương trình, báo trùng/lỗi |
| Select | Program ID hiển thị | ID có trong set | Chọn điểm bắt đầu; reset PC, giữ path tích lũy và giá trị biến/vị trí |
| Run | Chương trình đã chọn | `ready`, `completed`, `stopped`, `error`, `limit` | Tạo PC mới và chạy; nối chuyển động vào path tích lũy, giữ biến/vị trí hiện tại |
| Pause | Không | `running` | Đóng băng nội suy ở lát tối đa 10 ms trong block hiện hành, phát snapshot; oscillator vẫn chạy khi paused |
| Resume | Không | `paused` | Chạy tiếp từ block kế tiếp |
| Step | Không | `ready` hoặc `paused` | Thực hiện tối đa một block, phát snapshot |
| Stop | Không | `running` hoặc `paused` | Dừng chuyển động ở lát tối đa 10 ms hiện tại, giữ vị trí/path đã đi được |
| Watch add/remove (tùy chọn) | `#n` | `n` thuộc registry | Thêm/bỏ địa chỉ quan sát trước; bỏ watch thủ công không ẩn biến đã tự phát hiện |
| Set variable | `#n`, integer | `ready`/`paused`/`stopped`/`completed`/`error`/`limit` | Validate quyền/range; nếu thành công, địa chỉ tự xuất hiện ngay; nếu lỗi, không đổi bảng; `#5061–#5063` UI stage next G31 skip |
| Clear all vars | Không | Mọi trạng thái | Dừng, reset baseline/PC và dòng tự phát hiện; giữ path tích lũy, files/selection/watch thủ công nếu có |
| Clear Canvas | Không | Mọi trạng thái | Xóa riêng path tích lũy; không đổi tọa độ, biến, chương trình hay trạng thái chạy; các block sau tiếp tục tạo path |
| ZERO XYZ | Không | Mọi trạng thái | Đặt XYZ hiện tại về (0,0,0), cập nhật biến vị trí dẫn xuất, giữ path và các trạng thái khác; không tạo đoạn chuyển động |
| Checkbox dao động X/Y/Z | Trục và trạng thái bật/tắt | Mọi trạng thái, kể cả chưa mở NC | Bật: chạy từ offset 0 theo chiều dương ngay; tắt: giữ vị trí thực, dừng trục đó; trục khác độc lập |

Set #1000–#1015, #1032 và #5900 qua UI là sửa input môi trường, không phải ghi biến NC. `#5900` nhận 0 hoặc 1–10. Set #5041–#5043 qua UI khi dừng/tạm dừng phải đổi vị trí mô phỏng tương ứng; giá trị #504x đọc từ NC vẫn phản ánh vị trí. Không cho NC ghi #1032/#5900/#504x. Ghi #1132 từ NC hoặc UI cập nhật output bits. `#2000` không cho set.

Ghi NC hợp lệ trong chương trình chính/chương trình con và Set UI hợp lệ tạo dòng ngay cả khi giá trị được gán bằng giá trị cũ. Tọa độ, modal, bit I/O, giá trị packed, kết quả skip và biến hệ thống khác tự xuất hiện khi giá trị dẫn xuất thực sự thay đổi. Mỗi địa chỉ chỉ có một dòng, cập nhật giá trị và nguồn thay đổi gần nhất. Chỉ đọc biến, ghi NC bị từ chối hoặc Set UI lỗi không tạo dòng. Dữ liệu biến đã phát hiện giữ qua Select/Run lại, bị xóa bởi Clear all vars. Địa chỉ watch thủ công nếu có tiếp tục hiển thị baseline sau Clear all vars.

## Snapshot phản hồi

Worker gửi bản snapshot bất biến: `revision`, `status`, `selected_program`, `active_program`, `source_file`, `source_line`, `source_text`, `call_depth`, `executed_blocks`, `simulated_time_ms`, `machine_time_us`, `xyz_steps` (vị trí thực), `nominal_xyz_steps`, `oscillator_axes` (X/Y/Z: enabled, offset, direction, stops), `observed_variables`, `path_revision`, `path_count`, `stop_reason?`, `last_auxiliary_event?`, `pattern_labels?`. `observed_variables` là hợp của địa chỉ tự phát hiện và watch thủ công nếu có; biến vị trí do dao động đổi mang nguồn `OSC`. UI hiển thị checkbox theo snapshot đã được worker xác nhận; TOOL XYZ/marker dùng `xyz_steps` thực. UI chỉ render snapshot có revision mới hơn. Không chuyển cả danh sách path trong mỗi snapshot; viewport lấy dữ liệu theo `path_revision` qua bản đọc an toàn của worker để chỉ vẽ đoạn cần xem. Snapshot không có file vẫn hợp lệ.

Trạng thái: `ready`, `running`, `paused`, `completed`, `completed_top_level_m99`, `stopped`, `error`, `unsupported`, `limit`. Mọi lỗi hiển thị `program + file + line + message`. `M00` chuyển paused với lý do `program_stop`; người dùng Resume. `M02/M30` ở main kết thúc completed. Nếu lỗi một pha trong block, pha đó không commit; đoạn chuyển động đã hoàn tất trước lời gọi M98 vẫn được giữ.

## Worker protocol

- Command queue: `LOAD_PROGRAMS` (ProgramSet đã parse), `SELECT`, `RUN`, `PAUSE`, `RESUME`, `STEP`, `STOP`, `SET_VARIABLE`, `CLEAR`, `CLEAR_PATH`, `ZERO`, `SET_OSC_AXIS(axis, enabled)` và tùy chọn `WATCH_ADD`/`WATCH_REMOVE` với `request_id`. `axis` chỉ là X/Y/Z và `enabled` là bool; giá trị khác bị từ chối, không đổi state. `CLEAR_PATH` và `ZERO` không dừng oscillator. `LOAD_PROGRAMS` thay chương trình trên cùng machine state, giữ checkbox/pha/path và không phải nút UI mới.
- Worker được tạo khi app mở, trước khi import file; là chủ duy nhất của đồng hồ/dao động. Khi có checkbox bật, worker xử lý elapsed time cả khi NC rỗi. G01/G31 nội suy theo feed modal F mm/phút (mặc định 2000), G00 theo rapid 6000 mm/phút; vị trí và path cập nhật theo lát tối đa 10 ms, snapshot ít nhất 20 Hz khi đang chuyển động. G04 P/X giữ nguyên XYZ danh nghĩa tại chỗ theo thời lượng thực; mỗi lát vẫn tiến oscillator và vẽ path. Pause/Stop được xử lý tại lát tiếp theo (≤20 ms), cả trong dwell; oscillator tiếp tục trong thời gian paused. Engine headless không đợi thời gian thật.
- Chuyển động NC được phát dần theo tốc độ feed/rapid; nội suy chia tối đa 10 ms và giữ vị trí/path trung gian. Khi oscillator bật, các lát được chia thêm tại thời điểm chạm cữ (hợp các trục), giữ nguồn NC trên segment kết hợp; dao động rỗi tạo segment nguồn `OSC` không có program/line. Nhiều tick thẳng hàng được gộp về hình học; `CLEAR_PATH` xóa history, lát sau bắt đầu từ vị trí thực hiện tại. G31 tìm điểm skip đầu tiên trên các segment thực đã sắp theo thời gian.
- Worker là chủ duy nhất của Session; UI không đọc/ghi trực tiếp `VariableStore`, `CallFrame`, oscillator hoặc path list mutable. Các lỗi validation trả theo `request_id` và không thay đổi state. Phát hiện biến ở ranh giới commit; snapshot chạy theo đợt và phát ngay sau Set/Step/Pause/Stop/lỗi/kết thúc/Clear/đổi checkbox.
- Tk main thread dùng `after()` để nhận kết quả; không gọi widget từ worker. Đường dao hiển thị từ đoạn đã commit, rapid/feed/skip có kiểu nét/màu khác nhau, XYZ ở mm; hình chiếu XY, XZ, YZ cùng một scale khi thích hợp.

## Giới hạn hiện rõ cho người dùng

Vùng trạng thái trước Run nêu giả định metric IS-B, standard decimal point, input PLC mặc định 0, và M08/M09/M10–M19 là sự kiện phụ trợ không tạo phản hồi tín hiệu. Nếu chương trình chờ input, UI tiếp tục nhận Set/Stop. Nếu đụng lệnh ngoài phạm vi, trạng thái `unsupported` và đường đi là phần đã chạy; không báo completed. Metadata Pattern Data Input có thể hiển thị tên cạnh watch, nhưng không tạo menu pattern thứ tư.

## UI layout và tính dùng được

Ở 1366×768/100%, cả ba vùng và trạng thái hiện hành đều có chỗ; NC/giá trị biến dùng font monospace ≥20 px, label/nút ≥18 px. Danh sách chương trình cuộn được; Variable Watch cuộn độc lập và vẫn dễ đọc khi có 100 biến tự phát hiện; Canvas dùng các hình chiếu có tọa độ/trục và auto-fit ban đầu. Không cần editor, dashboard, cloud, kết nối máy hoặc nút xuất báo cáo.

Ba checkbox X/Y/Z đặt trong vùng Tool Path cạnh nhãn `±200 mm absolute · 50 mm/s`; không thêm màn hình hoặc ô cấu hình. Cữ là tọa độ máy tuyệt đối −200…+200 mm; ba hình chiếu dùng cùng phạm vi và đặt biên cữ trùng mép khung. Tắt/bật checkbox giữ chiều đảo hiện tại và không làm dao nhảy. Màu/nét phân biệt đoạn NC thuần, dao động rỗi và đoạn kết hợp. Marker TOOL XYZ luôn chỉ vị trí thực, kể cả trước khi mở NC hoặc khi NC Pause/Stop. Tất cả checkbox mặc định bỏ chọn sau khi mở app mới.
