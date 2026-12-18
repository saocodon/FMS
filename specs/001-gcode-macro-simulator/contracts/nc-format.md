# NC Input Contract

Phạm vi: file `.NC` và block được chấp nhận bởi app theo [spec](../spec.md). Đây là contract parser/engine, không phải ngữ pháp CNC tổng quát.

## Program và block

```text
file          := preamble? (program)+ trailer?
preamble      := dòng truyền tệp trước program đầu tiên, ví dụ &HE:%
program       := program_header block*
program_header:= ':' digits | 'O' digits        # ở đầu dòng sau khoảng trắng
block         := label? word* comment? eob?
label         := 'N' digits                      # ở đầu block
word          := address signed_value
address       := A..Z
signed_value  := ('+'|'-')? (integer | decimal | variable)
variable      := '#' digits | '-' '#' digits    # #9j là tham chiếu gián tiếp Macro A
integer       := digits
decimal       := digits '.' digits? | '.' digits
eob           := ';' hoặc kết thúc dòng
trailer       := '%' và khoảng trắng
```

Khi import, parser bỏ qua dòng trắng, `%` ở ranh giới tệp, preamble `&HE:%`, comment `( ... )` và ký tự EOB; vẫn lưu `source_text`, dòng/cột. Header `:0004` và `O0004` đều có số chuẩn hóa 4 để M98 tra cứu, nhưng nhãn hiển thị giữ dạng gốc. Header trùng là lỗi rõ ràng.

Không yêu cầu khoảng trắng giữa word: `N120G65H01P#31Q#5041`, `G00G91X-100.` và `G91G1Z#33F#34` là hợp lệ. `G1` tương đương `G01`, `M2` tương đương `M02` khi diễn giải mã. Case-insensitive cho chữ địa chỉ. Ký tự không thuộc cú pháp hỗ trợ trong block là parse error có dòng/cột; không âm thầm lược bỏ.

## Quy tắc diễn giải word

1. Parser giữ `raw_value`, không đổi `X1000` thành float hoặc mm khi chưa biết G/mode. Standard decimal point: X1000 là 1000 bước = 1 mm; X1000. là 1000 mm; X#v dùng integer v bước.
2. H01–H34: P là địa chỉ đích, Q/R là toán hạng; Q/R cần cho phép tính nhưng bỏ trống nhận 0 theo B-62574EN/02 mục 15.2.3. H80–H86: P là N đích, Q/R là điều kiện. Giá trị H-code phải lấy từ G65 cùng block, không nhầm H tool offset.
3. H90–H93 trong O9500–O9510: giá trị P/Q/R/I/J/K là dữ liệu mã ký tự hoặc chỉ số menu/biến theo loại H. Các chuỗi 3 chữ số giữ số 0 đầu (`032`, `065`); bỏ khoảng trắng giữa các địa chỉ được vắng mặt theo bảng mã trong B-64304EN/02 chương 18. H90–H93 không tạo đoạn dao.
4. M98 P `fff ffff`: bốn chữ số cuối là số chương trình, tối đa ba chữ số đầu là số lặp, rỗng thì một lần; tối đa 999. Ví dụ `M98P51002` gọi :1002 năm lần. M98 trong block di chuyển chạy sau chuyển động đó. `M99Pn` trong callee trở về Nn của caller; `M99` ở top-level kết thúc lượt mô phỏng theo quy ước app.
5. G04 Pn: n×0.001 s trong IS-B; G04 X_ theo quy tắc thời gian X; G04 không X/P là exact stop. Dấu chấm và thứ tự G04/X trong block phải được giữ vì tài liệu mục 8.3 ghi nhận ngữ cảnh khác nhau.
6. G31 là one-shot. Đọc các trục được lệnh, áp dụng G90/G91, rồi ghi #5061–#5063 theo endpoint hoặc pending skip hợp lệ.
7. G90/G91 và G00/G01 là modal. Block chỉ `X#31` hoặc `Z#103` dùng mode hiện tại. G65 branch tìm N trong chương trình hiện tại, không sang program khác.
8. M00 làm pause; M02/M30 kết thúc lượt chạy tại chương trình bắt đầu; M99 quay về hoặc kết thúc nếu không có caller.

## Lỗi nhập và ưu tiên

| Tình huống | Kết quả |
| --- | --- |
| File không có header chương trình | `parse_error`, file/dòng |
| Số chương trình lặp | `duplicate_program`, vị trí cả hai bản |
| M98 trỏ đích không có | `missing_program`, dừng trước khi vào callee |
| H80–H86 trỏ N không có | `missing_label`, dừng tại branch |
| Word có ký tự dư/giá trị không hợp lệ | `parse_error` hoặc `bad_operand`, giữ dòng/cột |
| Mã G/M/H chưa được định nghĩa trong phạm vi | `unsupported`, dừng trước commit block |

Nguồn: B-62574EN/02 mục 2.3, 5.5, 8.3, 12, 15.1–15.2; B-64304EN/02 chương 18. Các lựa chọn riêng của app được ghi ở [research.md](../research.md).
