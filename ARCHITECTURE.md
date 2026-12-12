# Voice Agent Architecture Record

Team cập nhật tài liệu này cùng source. Ghi quyết định kiểm chứng được (số liệu, file, lệnh),
không ghi API key. `voice-agent submission-check` fail nếu còn chữ `TODO`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`ARCHITECTURE.example.md`](docs/examples/ARCHITECTURE.example.md)

## 1. System overview

Mô tả luồng từ âm thanh người dùng đến âm thanh trả lời, gồm transport, VAD, STT, LLM, tool,
TTS và nơi ghi transcript. Sửa sơ đồ nếu bạn thay đổi pipeline.

```text
Mic ─► WebRTC ─► VAD ─► STT ─► LLM ◄──► search_knowledge
                                │
Loa ◄── WebRTC ◄──────── TTS ◄──┘
```

- **Domain:** Trợ lý Hỗ trợ Thủ tục Sinh viên (Phòng Công tác Sinh viên & Đào tạo).
- **Người dùng mục tiêu:** Sinh viên cần tra cứu nhanh quy chế, thủ tục hành chính, học phí, học bổng, ký túc xá, thi cử.
- **Phạm vi trả lời:** Chỉ trả lời các câu hỏi nằm trong `knowledge/faq.md` (18 mục). Câu hỏi ngoài tài liệu được từ chối lịch sự.
- **Pipeline & ghi log:** Âm thanh đi qua WebRTC (`localhost:7860/client`), qua Silero VAD → STT → LLM (gọi tool `search_knowledge` trên `knowledge/faq.md`) → TTS → WebRTC. Transcript mỗi phiên được ghi tại `logs/transcript-<session>.jsonl`.

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | Deepgram (`nova-3`) | `language=vi` | Nhận dạng tiếng Việt tốt theo thời gian thực, hỗ trợ streaming và có free credit |
| LLM | Groq (`openai/gpt-oss-120b` qua `LLM_BASE_URL`) | `temperature=0.3`, `max_tokens=800` | Miễn phí trên Groq, hỗ trợ `role=developer` và function calling ổn định; `max_tokens=800` tránh bị cắt ở bước reasoning |
| TTS | gTTS (`GTTSService`) | `language=vi`, `TTS_SPEED=1.25` (PyAV `atempo` + `volume=0.85`) | Miễn phí, không cần key/thẻ; phản hồi nhanh (~0.49s) và ổn định hơn Edge TTS |
| VAD / turn-taking | Silero VAD | `VAD_STOP_SECS=0.5`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true` | Cân bằng giữa độ nhạy và tránh cắt ngang khi người dùng ngập ngừng ngắn |
| Knowledge base | `knowledge/faq.md` (18 mục, tự soạn) | `KB_TOP_K=3`, `KB_MIN_SCORE=0.2` | Đạt 89% (16/18) trên `voice-agent eval`, đủ chặn câu hỏi ngoài phạm vi |

## 3. Grounding và an toàn

- **System prompt (`src/voice_agent/prompts.py`):** Bắt buộc trả lời bằng tiếng Việt (`AGENT_LANGUAGE=vi`), tối đa 3 câu ngắn, không dùng markdown/emoji/bảng/gạch đầu dòng để TTS đọc tự nhiên.
- **Gọi tool:** Mọi câu hỏi về kiến thức đều phải gọi `search_knowledge(query)` trước khi trả lời; chỉ câu chào hỏi, cảm ơn, tạm biệt mới trả lời trực tiếp.
- **Xử lý `found=false`:** Khi `search_knowledge` trả `found=false` (không có kết quả đạt `KB_MIN_SCORE`), tool trả về `results: []` để LLM không có dữ liệu bịa; prompt bắt buộc trả lời *"Xin lỗi, mình chưa có thông tin này trong tài liệu."* rồi gợi ý hỏi chủ đề khác.
- **An toàn & log:** Không lưu API key hay file ghi âm trong repo (`.env` và `logs/*` nằm trong `.gitignore`); chỉ đưa trích đoạn transcript đã loại bỏ thông tin cá nhân vào `docs/EVALUATION.md`.

## 4. Thí nghiệm tuning

Đo latency = từ lúc ngừng nói đến lúc nghe tiếng đầu tiên của bot (bấm giờ hoặc đọc TTFB
trong log). Mỗi cấu hình hỏi cùng ≥ 5 câu.

| # | Thay đổi so với baseline | Latency TB (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | --- |
| 0 | Baseline (`openai/gpt-oss-120b`, `max_tokens=300`, `TTS_SPEED=1.0`, `VAD_STOP_SECS=0.2`) | 2.58 | 1 (test mic) | 5 / 5 | Nhanh nhưng `VAD_STOP_SECS=0.2` dễ cắt ngang khi ngập ngừng; `max_tokens=300` dễ thiếu token nếu reasoning dài |
| 1 | Đổi `LLM_MODEL=openai/gpt-oss-20b`, `max_tokens=800`, `VAD_STOP_SECS=0.5` | 2.66 | 0 (pipeline) | 5 / 5 | LLM+TTS thực tế nhanh hơn nhẹ (~2.16s + 0.5s VAD), trả lời đúng nhưng đôi khi lặp câu ngắn |
| 2 | Giữ `openai/gpt-oss-120b`, `max_tokens=800`, tăng `TTS_SPEED=1.25`, `VAD_STOP_SECS=0.5` | 2.89 | 0 (test mic) | 5 / 5 | Câu trả lời tự nhiên, tốc độ đọc vừa phải (1.25x), không bị cắt lời khi ngừng ngắn |
| 3 | Tăng `VAD_STOP_SECS=0.8`, hạ `KB_MIN_SCORE=0.15` | 4.11 | 0 (pipeline) | 4 / 5 | Độ trễ tăng rõ rệt do chờ VAD 0.8s; hạ `KB_MIN_SCORE` làm câu trả lời dễ nhiễu hơn |

Kết luận cấu hình chốt và trade-off: Chọn **cấu hình #2** (`openai/gpt-oss-120b`, `max_tokens=800`, `TTS_SPEED=1.25`, `VAD_STOP_SECS=0.5`, `KB_MIN_SCORE=0.2`). Đánh đổi thêm ~0.3s so với `VAD_STOP_SECS=0.2` để tránh cắt ngang lời người dùng và giữ chất lượng trả lời tiếng Việt ổn định nhất.

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý chủ đề khác | Đã kiểm tra (cả pipeline và `eval`: từ chối đúng *"Xin lỗi, mình chưa có thông tin này..."*) |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn | Đã kiểm tra (log `transcript-1e284980.jsonl`: bot hỏi lại làm rõ khi STT nghe nhầm) |
| Người dùng ngắt lời | Dừng phát âm thanh TTS ngay lập tức và chuyển sang nghe lượt mới (`ALLOW_INTERRUPTIONS=true`) | Đã kiểm tra (`botInterrupted` trên Pipecat Playground) |
| Provider lỗi 401/429/timeout | `voice-agent check --online` báo rõ HTTP status; khi chạy live log lỗi rõ ràng, không crash server | Đã kiểm tra (`404`/`400` trên Groq khi thử model không tương thích) |
| Người dùng im lặng lâu | Giữ kết nối WebRTC chờ lượt nói tiếp theo, không tự đóng phiên đột ngột | Đã kiểm tra trong phiên live trên trình duyệt |

## 6. Reproducibility

- **Môi trường:** Windows 11, Python `3.12.10`, `pipecat-ai==1.18.0`, `gTTS==2.5.4`, `av==19.0.2`.
- **Model:** STT `deepgram:nova-3`, LLM `openai/gpt-oss-120b` (qua Groq API), TTS `gTTS` (`vi`, `1.25x`).
- **Lệnh kiểm tra & chạy:** `pytest -q`, `voice-agent eval`, `voice-agent check --online`, `voice-agent run`.
- **Điều kiện đo:** Đo trên mạng Wi-Fi cá nhân (Việt Nam) kết nối tới Groq API, Deepgram và Google TTS endpoint.
