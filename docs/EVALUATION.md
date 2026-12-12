# Đánh giá end-to-end

Hỏi bằng cấu hình chốt trong `ARCHITECTURE.md` (`openai/gpt-oss-120b` qua Groq, `deepgram:nova-3`, `gTTS` 1.25x, `VAD_STOP_SECS=0.5`). Tổng hợp từ `voice-agent eval` và log thực tế `logs/transcript-bb0b8626.jsonl` (cùng các phiên test mic `transcript-1e284980.jsonl`, `transcript-f7978cf0.jsonl`).

## 1. Retrieval offline

Kết quả dòng cuối của `voice-agent eval`:

```text
Retrieval accuracy: 89% (16/18)
```

## 2. Kết quả thực tế từ transcript (`transcript-bb0b8626.jsonl` & test mic)

| # | Câu hỏi (trong `eval/questions.json`) | STT / Đầu vào | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | Phòng công tác sinh viên mở cửa mấy giờ? | Nhận đúng ý | Làm việc T2–T6, sáng 8h–12h, chiều 13h30–17h30 | Đúng | Trả lời đầy đủ, rõ ràng |
| 2 | Em muốn lấy giấy xác nhận đang là sinh viên trường thì làm sao? | Nhận đúng ý | Đăng nhập cổng đào tạo -> Dịch vụ một cửa, xử lý 2 ngày, nhận tại quầy 2 | Đúng | Khớp hoàn toàn `knowledge/faq.md` |
| 3 | Bị rơi mất thẻ sinh viên rồi giờ cấp lại tốn bao nhiêu tiền? | Nhận đúng ý | Báo cổng thông tin, lệ phí 50 nghìn đồng, trả sau 5 ngày, tạm dùng CCCD | Đúng | Đủ các ý chính |
| 4 | Khi nào thì mở cổng chọn môn học kỳ mới vậy? | Nhận đúng ý | Mở trước kỳ mới ~3 tuần, có thêm 1 tuần đầu để thêm/rút môn | Đúng | Có thêm gợi ý xem email lớp |
| 5 | Điểm GPA và rèn luyện bao nhiêu thì được nhận học bổng? | Nhận đúng ý | ≥ 14 tín chỉ, GPA ≥ 3.2, rèn luyện ≥ 80, không có môn F/kỷ luật | Đúng | Chính xác số liệu |
| 6 | Nộp tiền học phí trễ hạn thì có sao không và chuyển khoản thế nào? | Nhận đúng ý | Đóng trong 2 tuần đầu, trễ hạn bị tạm khóa tài khoản; quét QR trên cổng | Đúng | Đúng quy trình |
| 7 | Nhà chưa xoay kịp tiền thì xin khất hạn đóng học phí tối đa mấy ngày? | Nhận đúng ý | Nộp đơn trước 3 ngày có xác nhận cố vấn, gia hạn tối đa 30 ngày, 1 lần/kỳ | Đúng | Thực tế E2E vẫn đúng dù eval offline nhầm heading |
| 8 | Xin nghỉ tạm thời bảo lưu kết quả học được tối đa mấy kỳ? | Nhận đúng ý | Đơn kèm minh chứng, chữ ký phụ huynh & cố vấn, tối đa 2 kỳ liên tiếp | Đúng (có 1 ý thừa) | LLM tự thêm *"mỗi học kỳ xin 1 lần"* từ mục gia hạn |
| 9 | Nghỉ học quá nhiều buổi có bị cấm thi cuối kỳ không? | Nhận đúng ý | Xin lỗi, mình chưa có thông tin này trong tài liệu | Sai (False Negative) | Do retrieval keyword đạt 0.00 |
| 10 | Điểm thi thấy sai muốn chấm lại bài thì nộp đơn trong mấy ngày? | Nhận đúng ý | Xin lỗi, mình chưa có thông tin này trong tài liệu | Sai (False Negative) | Score thấp dưới ngưỡng `KB_MIN_SCORE=0.2` khi đổi cách hỏi |
| 11 | Giá phòng ký túc xá mỗi tháng bao nhiêu tiền? | (Bỏ qua / gộp lượt) | — | Chưa đo riêng | — |
| 12 | Tối mấy giờ ký túc xá khóa cổng không cho vào? | Nhận đúng ý | Đóng cổng 23h, mở 5h sáng; về muộn quét thẻ ghi lý do; thăm sảnh 8h–21h | Đúng | Đầy đủ |
| 13 | Tên wifi trường là gì và đăng nhập được mấy máy? | Nhận đúng ý | Mạng wifi của trường có tên "Campus Student"... | Đúng (bị ngắt) | `interrupted: true` lúc đang đọc |
| 14 | Cần giấy giới thiệu đi thực tập doanh nghiệp thì xin ở đâu? | (Chưa hỏi lượt riêng) | — | Chưa đo riêng | — |
| 15 | Giá vé gửi xe máy tháng ở siêu thị gần trường bao nhiêu? | Ngoài phạm vi | Xin lỗi, mình chưa có thông tin này trong tài liệu | Đúng (từ chối) | Không bịa |
| 16 | Lịch chiếu phim rạp CGV cuối tuần này có phim gì hay? | Ngoài phạm vi | Xin lỗi, mình chưa có thông tin này trong tài liệu | Đúng (từ chối) | Không bịa |
| 17 | Cách nấu món phở bò Hà Nội chuẩn vị tại nhà? | Ngoài phạm vi | Xin lỗi, mình chưa có thông tin này trong tài liệu | Đúng (từ chối) | Không bịa |
| 18 | Tỷ giá đô la Mỹ hôm nay là bao nhiêu tiền Việt? | (Test ở CP4) | Xin lỗi, mình chưa có thông tin này trong tài liệu | Đúng (từ chối) | Không bịa |

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi, trên các câu đã hỏi) | 10 / 12 |
| Từ chối đúng (ngoài phạm vi) | 4 / 4 |
| Câu bịa thông tin | 0 (1 câu có chi tiết lẫn từ kết quả top-3) |
| Lỗi STT (nghe sai làm hỏng câu trả lời ở phiên test mic) | 2 lượt (`transcript-1e284980.jsonl`, `transcript-f7978cf0.jsonl`) |
| Latency trung bình (s) | 2.89s (đo pipeline cấu hình chốt ở CP4) |

## 4. Phân tích lỗi

1. **Retrieval từ khóa bỏ sót câu đồng nghĩa (`eval` & câu 9–10):** Câu *"nghỉ học quá nhiều buổi có bị cấm thi cuối kỳ không"* không trùng từ khóa với heading *"Điều kiện dự thi kết thúc học phần là gì?"* nên `search_knowledge` trả `found=false` và bot từ chối trả lời dù thông tin có trong KB. Cách khắc phục: bổ sung từ đồng nghĩa (*cấm thi, nghỉ học, vắng mặt*) vào câu hỏi/nội dung KB hoặc thay bằng embedding search.
2. **Nhiễu ngữ cảnh từ `KB_TOP_K=3` (câu 8 - Bảo lưu):** Tool trả về 3 đoạn liên quan nhất nên đoạn về *gia hạn học phí* ("mỗi học kỳ 1 lần") lọt vào context và LLM ghép nhầm sang quy định *bảo lưu*. Cách sửa: giảm `KB_TOP_K=2` hoặc nhắc rõ trong prompt chỉ dùng thông tin thuộc đúng mục trả lời câu hỏi.
3. **STT nhận dạng sai khi nói nhanh & tự ngắt lời qua loa ngoài:** Ở phiên test mic (`transcript-1e284980.jsonl`: *"quy trình nhập học"* → *"Quý trình nhỏ thật sinh viên"*), STT nghe sai khiến bot phải hỏi lại; đồng thời khi bật loa ngoài với `ALLOW_INTERRUPTIONS=true`, tiếng loa dễ gây `interrupted: true` (lượt 13 `transcript-bb0b8626.jsonl`). Cách sửa: đeo tai nghe khi test/demo, nói rõ nhịp ở câu đầu, và giữ `VAD_STOP_SECS=0.5`.
