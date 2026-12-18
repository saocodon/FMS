# Implementation Plan: Mô phỏng G-code Macro A

**Branch**: `001-gcode-macro-simulator` (tên feature do setup script trả về; workspace không có Git repository/branch) | **Date**: 2026-11-15 | **Spec**: [spec.md](spec.md)

**Input**: Đặc tả cập nhật 2026-11-15, đặc biệt Story 5/FR-017 và FR-020–FR-025 về dao động X/Y/Z độc lập với NC. Phần này là kế hoạch triển khai, chưa phải chức năng đang chạy.

## Summary

App desktop offline có ba vùng chương trình, biến và quỹ đạo. Parser giữ lexeme NC, engine Macro A chạy từng block và gọi chương trình con, còn đường dao chỉ chứa chuyển động đã thực thi và tích lũy qua các lần chọn/chạy chương trình. Variable Watch tự hiện biến được NC gán, biến hệ thống thay đổi do mô phỏng và biến người dùng set, không cần add trước. Mỗi địa chỉ có một dòng với giá trị và nguồn mới nhất; thao tác chỉ đọc hoặc ghi lỗi không tạo dòng. Clear all vars xóa các dòng tự phát hiện nhưng giữ path; Clear Canvas xóa riêng path; ZERO XYZ đặt vị trí mô phỏng về gốc mà không tạo chuyển động. Worker phát snapshot theo đợt để bảng biến và quỹ đạo vẫn phản hồi tốt khi chạy nhiều block.

Phần mở rộng giữ ba vùng UI và thêm ba checkbox X/Y/Z trong Tool Path. Worker/machine state khởi tạo ngay khi app mở để oscillator chạy dù chưa import NC. Pha dao động độc lập được cộng với tọa độ danh nghĩa; cữ và tọa độ thực là tuyệt đối ±200 mm. UI nội suy chuyển động theo feed và thời gian thật, kể cả khi NC không bật oscillator; engine headless được giữ cho benchmark nhanh. Path phân đoạn tại điểm chạm cữ. Snapshot, marker và biến hệ thống dùng tọa độ thực.

## Technical Context

**Language/Version**: Python 3.13+; launcher chọn runtime có Tk hoạt động trong workspace.

**Primary Dependencies**: Thư viện chuẩn Python, Tkinter/Tk 8.6, `decimal`, `threading`, `queue`; không cần gói ngoài.

**Storage**: File `.NC` đọc từ ổ đĩa và không sửa; trạng thái phiên, biến, tập địa chỉ đã phát hiện, oscillator và quỹ đạo ở bộ nhớ. Checkbox không lưu qua lần mở app sau.

**Testing**: Giữ kiểm thử NC gốc/benchmark engine 100.000 block với checkbox tắt và playback realtime tắt. Thêm ca đồng hồ giả lập kiểm tra mốc 4/12/20 s và bước nhảy qua nhiều cữ; ca :0003 X+Z, G31, Pause/Stop/Clear/ZERO/Set/Import; đo F2000/F4000 playback, cập nhật ≥10 Hz và phản hồi ≤100 ms.

**Target Platform**: Windows desktop offline, màn hình từ 1366×768.

**Project Type**: Desktop app một tiến trình; engine tách UI; worker sở hữu trạng thái chạy, Tk hoạt động ở main thread.

**Performance Goals**: Mở file mẫu với 31 chương trình ≤1 s; benchmark cũ khi checkbox tắt suy giảm ≤10%; Pause/Stop/checkbox ≤100 ms; TOOL XYZ/Variable Watch ≥10 lần/s khi dao động. Tính điểm chạm cữ và gộp đoạn thẳng thay vì lưu một đoạn mỗi tick.

**Constraints**: Monospace, nội dung ≥20 px và nhãn/nút ≥18 px ở 100%; 1.000.000 block NC/lượt; tối đa 4 tầng gọi Macro A; metric IS-B 0.001 mm; dao động trong cữ máy tuyệt đối ±200 mm, tốc độ 50 mm/s, thời gian nguyên µs; standard decimal point theo giả định tham số 051#7; không kết nối máy/PLC.

**Scale/Scope**: Một/nhiều file, file mẫu có 31 chương trình; ba vùng UI và đúng ba checkbox mới, không editor/account/network/report hoặc cấu hình cữ/tốc độ trong UI. Không tạo dòng Variable Watch cho mọi địa chỉ baseline hoặc cho thao tác chỉ đọc.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` hiện là placeholder, chưa có nguyên tắc được phê chuẩn. Pre-design: **PASS** theo gate hiện hữu. Post-design: **PASS**; thiết kế giữ phạm vi offline. Dao động là giả định mô phỏng riêng được ghi rõ, không gán cho manual FANUC hay tín hiệu PLC. Nếu constitution được phê chuẩn sau này, cần kiểm tra lại.

## Project Structure

### Documentation (this feature)

```text
specs/001-gcode-macro-simulator/
  spec.md
  source-notes.md
  plan.md
  research.md
  data-model.md
  quickstart.md
  contracts/
    nc-format.md
    simulation-ui.md
  tasks.md
```

### Source Code (repository root)

```text
main.py
launch.ps1
src/gcode_macro_sim/
  models.py       # Session và metadata biến tự phát hiện
  errors.py
  parser.py
  numeric.py
  variables.py    # Registry, quyền ghi, thay đổi biến hệ thống/dẫn xuất
  engine.py       # Block commit, PC, stack, modal state
  oscillation.py  # Pha/đảo chiều theo thời gian; sẽ tạo khi implement Story 5
  path.py         # Polyline thực và gộp đoạn thẳng
  pattern.py
  worker.py       # Command và snapshot theo đợt
  ui.py           # Variable Watch và ba vùng Tk
tests/
  benchmark.py
  test_oscillation.py  # Ca thời gian/bounce/ghép NC; sẽ tạo khi implement
```

**Structure Decision**: Giữ ứng dụng cục bộ và core độc lập UI. `oscillation.py` tính pha và lịch chạm cữ thuần, có thể kiểm thử bằng elapsed time tường minh; engine tích hợp với chuyển động NC và G31; path lưu đoạn thực; worker sở hữu đồng hồ và state kể cả trước import NC. `ui.py` chỉ gửi lệnh checkbox và render snapshot, không tự làm dao động. Bộ hiển thị không suy ra thay đổi bằng cách quét mọi địa chỉ Macro A.

## Phase 0: Research Decisions

[research.md](research.md) giữ các quyết định hiện có; R10 chốt cữ/tốc độ, đồng hồ rỗi/ảo, tọa độ danh nghĩa/thực, phân đoạn tại cữ, phản hồi khi Pause/Stop/Clear/ZERO/Import và nguồn `OSC`. Không còn `NEEDS CLARIFICATION`; thông số cữ/tốc độ giả lập được công bố trong spec.

## Phase 1: Design and Contracts

- [data-model.md](data-model.md): thêm `OscillatorAxis`, `MachineClock`, nominal/actual XYZ, nguồn/path segment `OSC` và các state transition khi checkbox/Reset/Import.
- [contracts/nc-format.md](contracts/nc-format.md): cú pháp NC và lỗi parse không đổi.
- [contracts/simulation-ui.md](contracts/simulation-ui.md): thêm `SET_OSC_AXIS`, `LOAD_PROGRAMS`, snapshot pha/actual, worker timer rỗi và quy tắc kết hợp đường NC.
- [quickstart.md](quickstart.md): thêm ca bật X/Y/Z khi không có NC, chạm cữ, :0003 biến dạng, Pause/Stop, G31, Clear/ZERO/Set và benchmark.

**Post-design gate**: PASS. Story 5 is implemented in `oscillation.py`, the simulation engine/worker, and the Tool Path UI. Deterministic and root-NC verification results are in `simulation-results.md`.
