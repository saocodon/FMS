# Phase 1 Data Model

Liên quan: [spec.md](spec.md), [research.md](research.md), [contracts/nc-format.md](contracts/nc-format.md), [contracts/simulation-ui.md](contracts/simulation-ui.md). Phần baseline đã triển khai; phần dao động trục bên dưới là thiết kế cho lần implement tiếp theo.

## SourceFile và ProgramSet

`SourceFile`: `path` (đường dẫn tuyệt đối), `display_name`, `text` (nguyên bản), `encoding`, `programs`, `parse_diagnostics`. Dòng nguồn đánh số từ 1. Không chỉnh file khi import.

`ProgramSet`: index `number -> Program`, danh sách theo thứ tự file rồi thứ tự xuất hiện. Một số chương trình trùng giữa hai file là lỗi import, không ghi đè.

`Program`: `number` (số nguyên để liên kết M98), `display_id` (giữ `:0004` hoặc `O0004`), `source_file`, `start_line`, `blocks`, `label_index`. Chương trình mới bắt đầu tại `:nnnn` hoặc `Onnnn`; `M02/M30/M99` xử lý khi chạy, không được dùng làm ranh giới cắt file để tránh mất block cuối/nhãn.

## Block, Word và Operand

`Block`: `program_id`, `source_line`, `source_text`, `label?`, `words[]`, `ordinal`. Không sửa thứ tự word, vì `G04 X1.0` và `X1.0 G04` có thể có nghĩa khác theo B-62574EN/02 mục 8.3. Block chỉ có `%`, preamble hoặc comment không được đưa vào `Program.blocks`.

`Word`: `address` chữ hoa, `raw_value` giữ dấu/dấu chấm/#, `start_column`, `end_column`, `kind` (`integer_literal`, `decimal_literal`, `variable`, `indirect_variable`). Ví dụ `X-#17` giữ phần dấu và tham chiếu; P của H90–H93 giữ chuỗi số raw gồm 0 đầu để giải mã mã ký tự.

`Operand`: sau khi biết loại lệnh mới diễn giải `Word`. Các macro operand Q/R có integer, dấu và #; Q/R cần cho phép tính mà vắng mặt nhận 0 theo PDF. P của phép H01–H34 là đích biến, P của H80–H86 là số N, P của M98 là số lặp+program; P của H90–H93 là nhóm mã ký tự hoặc số menu/biến. Không ép tất cả P thành cùng một kiểu khi parse.

## VariableDefinition, VariableStore và Environment

`VariableDefinition`: `number`, `category`, `source_reference`, `nc_read`, `nc_write`, `ui_set_mode`, `validation`, `display_name?`. Danh mục là bảng tường minh theo [research R5](research.md), không tự suy từ khoảng số chung. Các địa chỉ không có trong manual hoặc không được công bố trong spec báo `unknown_variable`.

`VariableStore`: `common_int32`, `offset_int32`, `output_bits`, `parts_count`, `modal`, `argument_values`, `argument_flags`, `position` và `skip_result`; các packed/derived variables được đọc bằng getter thay vì lưu bản sao độc lập. `#1032 = sum(input_bit_i * 2^i)`, `#1132 = sum(output_bit_i * 2^i)`; đặt packed qua UI hoặc ghi output packed qua NC phải cập nhật bit nền. `#2000=0` cố định.

`Environment`: `input_bits[16]`, `pattern_number` (#5900, 0 hoặc 1–10), `pending_skip_xyz?` (tọa độ bước nhỏ nhất, dùng một lần ở G31), và `machine_assumptions` (metric, IS-B, standard decimal point). Set UI với #1000–#1015/#1032 và #5900 sửa `Environment`; NC không ghi các input đó. Set #5061–#5063 qua UI dựng `pending_skip_xyz` với giá trị các trục chưa đặt mặc định theo endpoint dự kiến của G31; renderer không tự tạo skip. Chỉ dùng pending skip khi nó nằm trên đoạn G31, sau đó xóa pending và lưu `skip_result`.

`ObservedVariable`: `variable_number`, `display_name?`, `value`, `unit?`, `category`, `write_permission`, `last_change_source` (`NC`, `UI`, `OSC`, `environment`, `derived`, `baseline`). Một địa chỉ có tối đa một dòng hiển thị. Giá trị lấy từ VariableStore ở thời điểm snapshot; không lưu bản sao giá trị độc lập để tránh lệch trạng thái.

`discovered_variables`: tập địa chỉ đã được NC hoặc UI gán thành công, hoặc có giá trị hệ thống/dẫn xuất đổi sau một commit. `variable_sources`: địa chỉ → nguồn thay đổi gần nhất. Phép gán trực tiếp được ghi nhận kể cả khi giá trị mới bằng giá trị cũ; biến dẫn xuất chỉ được ghi nhận khi giá trị đổi. Ghi lỗi và thao tác chỉ đọc không thay đổi hai cấu trúc này. `manual_watch`: tập địa chỉ người dùng thêm trước nếu UI giữ tùy chọn đó; bảng hiển thị hợp của `discovered_variables` và `manual_watch`, sắp xếp theo địa chỉ. `manual_watch` giữ qua Clear; `discovered_variables` và `variable_sources` bị xóa khi Clear.

## Session, CallFrame và ModalState

### Phần mở rộng dao động trục (thiết kế 2026-11-15; đã triển khai)

`OscillatorAxis` cho mỗi X/Y/Z: `enabled` mặc định false, `offset_substeps` mặc định 0, `direction` mặc định +1, `lower_stop_substeps=-20000000`, `upper_stop_substeps=+20000000`, `speed_substeps_per_us=5` (50 mm/s). Một substep = 0,01 bước IS-B = 0,00001 mm. Stop là tọa độ máy tuyệt đối; offset là pha so với XYZ danh nghĩa. XYZ thực không vượt cữ; nếu NC đẩy trục bật qua cữ, tọa độ danh nghĩa được rebased tại điểm chặn. Ở cữ, chiều hướng vào trong. Tắt trục nhập offset vào nominal liên tục vị trí; bật lại giữ nguyên chiều đảo.

`MachineClock`: `machine_time_us` nguyên. Worker giữ mốc `time.monotonic()` riêng để tính thời gian rỗi; G00/G01/G31 trong playback tiến clock và vị trí theo thời gian thật/F modal theo các lát tối đa 10 ms. G04 P/X trong UI playback chờ duration theo các lát tối đa 10 ms, giữ nominal XYZ và tiếp tục cập nhật oscillator/path; headless cộng duration ngay. Truyền bước thời gian tường minh cho phép kiểm chứng engine không cần chờ.

`nominal_xyz_steps`: tọa độ danh nghĩa NC theo bước IS-B nguyên. Tọa độ thực theo trục là `nominal_xyz_steps + round_half_away_from_zero(offset_substeps/100)`; #5001–#5003/#5021–#5023/#5041–#5043, marker TOOL XYZ và snapshot cùng lấy từ tọa độ thực theo bước 0.001 mm. Khi không trục nào bật, nominal khớp tọa độ hiện có và hành vi cũ không đổi. G90 đặt đích danh nghĩa tuyệt đối, G91 cộng vào danh nghĩa; độ lệch không làm đổi đích NC. Khi checkbox tắt, cộng offset đã làm tròn hiện tại vào nominal, đặt offset=0 và `enabled=false`, không tạo đoạn path hoặc làm tọa độ thực nhảy. Bật lại bắt đầu offset=0/chiều dương.

Thao tác ZERO XYZ, Clear all vars hoặc Set #5041–#5043 đặt giá trị `actual` được yêu cầu tại thời điểm thao tác bằng cách chỉnh nominal tương ứng, giữ pha/checkbox của các trục đang bật. Các lệnh này không thêm đoạn path; nhịp oscillator sau đó có thể làm vị trí đổi. Clear all vars vẫn xóa `discovered_variables`, `variable_sources` và biến khác theo baseline, nhưng giữ `OscillatorAxis`, `MachineClock` và path. Chọn hoặc import NC mới cũng giữ oscillator, đồng hồ và path. Worker/machine state phải tồn tại trước lúc import file đầu tiên.

`Session`: `selected_program`, `status`, `program_counter`, `call_stack`, `modal`, `variables`, `environment`, `discovered_variables`, `variable_sources`, `manual_watch?`, `path`, `executed_blocks`, `simulated_time_ms`, `last_source`, `stop_reason`, ba `OscillatorAxis`, `MachineClock` và tọa độ danh nghĩa/thực. Worker sở hữu mutation. `executed_blocks <= 1_000_000` chỉ tính block NC. Select/Run tạo PC mới nhưng giữ path tích lũy, biến và vị trí hiện tại; Clear all vars reset biến/vị trí và PC nhưng giữ path/checkbox/pha dao động. Clear Canvas chỉ làm rỗng path. Block chuyển động+M98 có pha chuyển động trước pha gọi.

`CallFrame`: `caller_program`, `return_pc`, `called_program`, `remaining_repeats`, `argument_snapshot?`. Lời gọi M98 vào đích sau khi hoàn tất chuyển động trong cùng block. `M99` lặp lại nếu `remaining_repeats > 1`, nếu không thì pop; `M99Pn` trong callee quay lại Nn của caller. Top-level `M99` kết thúc với `completed_top_level_m99` theo quy ước app. Call depth tối đa 4.

`ModalState`: `distance_mode` (`G90`/`G91`), `motion_mode` (`G00`/`G01`), `feed`, `unit_mode`, `macro_modal_call?`, modal G/M/T liên quan #400x/#410x. G31 là one-shot; không thay thế G00/G01 cho block kế tiếp. H của G65 không chọn tool offset.

### Session state transitions

| Hiện tại | Sự kiện | Kế tiếp | Ràng buộc |
| --- | --- | --- | --- |
| ready/completed/stopped/error/limit | Run | running | Tạo PC mới, giữ path/biến/vị trí |
| ready/completed/stopped/error/limit | Step | paused hoặc completed | Thực hiện đúng một block |
| running | Pause hoặc M00 | paused | Giữ PC tại block kế tiếp |
| paused | Resume | running | Dùng set biến mới nếu đã đặt |
| paused | Step | paused/completed/error/limit | Một block, không qua block tiếp theo |
| running/paused | Stop | stopped | Giữ biến/path đã commit |
| bất kỳ | Clear all vars | ready | Reset baseline và PC/biến tự phát hiện; giữ path/files/selection/watch thủ công nếu có |
| bất kỳ | Clear Canvas | không đổi | Chỉ xóa path; trạng thái mô phỏng giữ nguyên |
| bất kỳ | ZERO XYZ | không đổi | Đặt XYZ về 0, cập nhật biến vị trí; giữ path và trạng thái khác, không tạo đoạn chuyển động |
| bất kỳ, kể cả chưa có NC | Bật checkbox trục | không đổi | Offset 0, chiều dương; timer bắt đầu chạy, checkbox khác không đổi |
| bất kỳ | Tắt checkbox trục | không đổi | Nhập offset vào nominal và đặt offset 0; vị trí thực liên tục, trục khác tiếp tục |
| bất kỳ, checkbox bật | Tick đồng hồ | không đổi | Tích phân dao động, phản xạ ở cữ, cập nhật vị trí/biến/path; không tăng số block NC |
| running/paused | fault/unsupported/limit | error/unsupported/limit | Có program, line, block; giữ pha đã thực thi (nếu có), không commit pha lỗi |

## MotionSegment và PatternMetadata

`MotionSegment`: `from_xyz_steps`, `to_xyz_steps`, `motion_kind` (`rapid`, `feed`, `skip`, `oscillation`), tùy chọn `source_program`/`source_line`, `feed`, và `provenance` (`NC`, `OSC`, `COMBINED`). Segment dao động rỗi không có nguồn NC; segment kết hợp giữ nguồn block NC. Không tạo đoạn có đầu/cuối giống nhau. Trên một block chuyển động, phân hoạch thời gian tại hợp các lần X/Y/Z chạm cữ và endpoint; nội suy nominal tuyến tính, cộng ba offset tại mỗi mốc, làm tròn nhất quán về bước 0,001 mm. Các đoạn thẳng cùng hướng của cùng nguồn có thể gộp, nhưng phải giữ điểm đổi chiều. Segment cuối có thể được thay bằng bản bất biến mới khi kéo dài; snapshot đã phát không được biến đổi. Quỹ đạo logic đầy đủ được giữ, canvas có thể giảm số đoạn vẽ.

`PatternMetadata`: `menu_title?`, `pattern_names[1..10]?`, `pattern_titles[1..10]?`, `variable_names[pattern_id][variable_number]?`, `source_program`, `source_line`. H90–H93 chỉ cập nhật metadata; không tạo biến hoặc ghi giá trị. Không có màn hình pattern riêng. #5900 chỉ chọn nhánh của NC, không tự gọi program.

## ErrorRecord

`ErrorRecord`: `kind` (`parse`, `duplicate_program`, `unknown_variable`, `readonly_variable`, `bad_operand`, `division_by_zero`, `arithmetic_domain`, `overflow`, `missing_label`, `missing_program`, `call_depth`, `unsupported`, `block_limit`), `message`, `program?`, `file`, `line`, `column?`, `block_text`, `status`. Thông báo ngắn trong vùng chương trình/trạng thái, đủ để tìm dòng lỗi trong file gốc. Pha đã thực hiện trước khi lỗi vẫn hiện; pha gây lỗi không ghi kết quả.

## Invariants

1. Nguồn import và index chương trình là bất biến trong một lượt Run; Clear không xóa chúng. Path tích lũy qua Select/Run/Clear all vars và chỉ bị xóa bởi Clear Canvas. Tập biến tự phát hiện tăng khi có commit hợp lệ và bị xóa khi Clear all vars.
2. Chỉ một thread sở hữu Session/VariableStore/Path; UI nhận bản snapshot bất biến.
3. Phép tính/ghi biến lỗi không commit kết quả; block chuyển động+M98 có thể đã commit chuyển động trước khi lỗi ở pha gọi, đúng thứ tự trong manual.
4. #5041–#5043 và vị trí dao dùng cùng tọa độ đã commit; #1032/#1132 luôn bằng packed bits.
5. Đoạn path do NC có block nguồn; đoạn dao động rỗi có nguồn `OSC` và không gán dòng NC giả. Endpoint bằng vị trí thực đã commit. Path liên tục trong mỗi khoảng chuyển động; sau ZERO/Set có thể bắt đầu từ tọa độ khác và không được vẽ đường nối giả. Tắt checkbox giữ vị trí liên tục.
6. Số bước nhỏ nhất là integer; việc hiển thị mm không thay đổi giá trị lưu.
7. Mỗi địa chỉ xuất hiện tối đa một lần trong Variable Watch; phép gán lỗi hoặc chỉ đọc không thay đổi tập biến tự phát hiện. Snapshot phản ánh giá trị mới nhất của các địa chỉ đã phát hiện và watch thủ công nếu có.
8. Pha của ba trục không bị Reset/Select/Run/Pause/Stop/Import/Clear Canvas làm thay đổi; Clear all vars và ZERO giữ pha nhưng chỉnh nominal để vị trí thực tại thời điểm thao tác bằng 0. Với mọi trục, `lower_stop <= offset <= upper_stop`; không dùng đồng hồ dao động để tăng `executed_blocks`.
