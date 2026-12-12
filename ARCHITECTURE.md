# Voice Agent Architecture Record

Team cập nhật tài liệu này cùng source. Ghi quyết định kiểm chứng được (số liệu, file, lệnh),
không ghi API key. `voice-agent submission-check` fail nếu còn chữ `TODO`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`ARCHITECTURE.example.md`](docs/examples/ARCHITECTURE.example.md)

## 1. System overview

```text
Mic ─► WebRTC ─► VAD + smart-turn ─► STT ─► LLM ◄──► search_knowledge ◄──► embedding + faq.md
                                              │
Loa ◄── WebRTC ◄──────────────────── TTS ◄────┘          transcript ─► logs/*.jsonl
```

- **Domain:** quy chế đào tạo trình độ đại học theo Thông tư 56/2026/TT-BGDĐT.
- **Người dùng mục tiêu:** sinh viên đại học muốn hỏi nhanh về quy chế học vụ.
- **Phạm vi trả lời:** khóa áp dụng, thời gian học, học kỳ, đăng ký tín chỉ, học lại và cải thiện, thang điểm, xếp loại, thi và vắng thi, cảnh báo, buộc thôi học, gian lận, bảo lưu, chuyển ngành, học hai chương trình, tốt nghiệp, công nhận tín chỉ.
- **Ngoài phạm vi:** học phí, học bổng, ký túc xá, quy định riêng của từng trường và mọi chủ đề khác.

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | OpenAI `gpt-4o-transcribe` | `AGENT_LANGUAGE=vi` | Một API key; bản mini không nhanh hơn rõ rệt (mục 4) |
| LLM | OpenAI `gpt-4.1-mini` | `LLM_TEMPERATURE=0.3`, `LLM_MAX_TOKENS=300` | Gọi tool ổn định; `gpt-4o-mini` không nhanh hơn (mục 4) |
| TTS | OpenAI `gpt-realtime-2.1-mini` | `TTS_VOICE=marin`, `TTS_SPEED=1.0` | Giữ mặc định của starter, chưa thử giọng khác |
| VAD / turn-taking | Silero VAD và smart-turn của Pipecat | `VAD_STOP_SECS=0.2`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true` | 0.8 chậm thêm khoảng 1 giây (mục 4) |
| Knowledge base | `knowledge/faq.md`: 20 mục, diễn đạt lại từ bản đăng Thông tư 56/2026 trên luatnguyen.vn (không phải nguồn chính thức) | `KB_RETRIEVER=embedding`, `KB_EMBED_MODEL=text-embedding-3-large`, `KB_TOP_K=3`, `KB_EMBED_MIN_SCORE=0.35` | Tìm theo nghĩa, hiểu cách nói thường ngày |

### Retrieval bằng embedding (bài nâng cao A)

Code: `src/voice_agent/embeddings.py`, test: `tests/test_embeddings.py`. Giữ nguyên interface `search`. Vector tài liệu được cache ở `.cache/embeddings.json`. Chế độ `keyword` vẫn là mặc định trong code để test và CI chạy offline.

| Chỉ số trên `eval/questions.json` (25 câu) | keyword | embedding large |
| --- | ---: | ---: |
| `voice-agent eval` | 84% (21/25) | 88% (22/25) |
| Mục đúng đứng đầu (20 câu trong phạm vi) | 16/20 | 19/20 |
| Mục đúng trong top 3 (LLM nhận cả 3) | 18/20 | 20/20 |

Model `text-embedding-3-small` đạt 84% nên không chọn. Đánh đổi: mỗi lần tra cứu thêm khoảng 0,3 giây và cần gọi API. Model được chọn bằng chính bộ eval này nên con số có thể lạc quan. Điểm cosine của câu ngoài phạm vi (học phí, học bổng) vẫn vượt ngưỡng 0,35, nên việc từ chối các câu này dựa vào LLM.

## 3. Grounding và an toàn

- **System prompt** (`src/voice_agent/prompts.py`): trả lời tiếng Việt, tối đa 3 câu, không markdown; mọi câu hỏi kiến thức (kể cả khi người dùng chỉ kể tình huống) phải gọi `search_knowledge`; chỉ dùng thông tin tool trả về; không tự thêm giấy tờ hay thủ tục.
- **Khi `found=false`** hoặc kết quả chỉ gần chủ đề: nói chưa có thông tin trong tài liệu rồi gợi ý hỏi chủ đề khác.
- **Lỗi tra cứu** (ví dụ API embedding timeout): tool trả `found=false`, `reason=search_error`, bot không đoán.
- **Giới hạn:** các quy tắc trên chỉ là chỉ dẫn cho LLM, không bảo đảm tuyệt đối. Đã gặp hai lỗi thật: bot nói ngược quy định học cải thiện khi tìm kiếm từ khoá lấy nhầm mục, và tự thêm "giấy xác nhận y tế" khi hỏi về vắng thi. Cách sửa: embedding, siết prompt và ghi rõ trong mục "Vắng thi" rằng quy chế chung không quy định giấy tờ. Các sửa đổi cuối về giấy tờ được thực hiện sau thí nghiệm ở mục 4.
- **Log:** transcript chỉ ghi chữ của từng lượt, không ghi âm thanh hay API key; thư mục `logs/` không commit. Log terminal ở mức DEBUG có chứa nội dung hội thoại, không chia sẻ nguyên văn.

## 4. Thí nghiệm tuning

Đo latency = từ lúc ngừng nói đến lúc nghe tiếng đầu tiên của bot (bấm giờ hoặc đọc TTFB
trong log). Mỗi cấu hình hỏi cùng ≥ 5 câu.

| # | Thay đổi so với baseline | Latency TB (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | --- |
| 0 | Baseline (`.env.example`) | 4,9 | 0 | 5/5 | Phiên `7d27065f`, lần hỏi đầu của mỗi câu (3,0–5,9 s). STT nghe sai "ốm" thành "uổng" và "học phí một tín chỉ" thành "hào phí một tiếng" (bot vẫn xử lý đúng) |
| 1 | `STT_MODEL=gpt-4o-mini-transcribe` | 4,8 | 0 | 5/5 | Phiên `ddf9d28f` (4,5–5,8 s). STT TTFB TB 1,23 s (baseline 1,24 s). Không nghe sai câu nào. Câu "ốm" bot thêm "giấy xác nhận y tế", chi tiết không có trong tài liệu |
| 2 | `LLM_MODEL=gpt-4o-mini` | 5,4 | 0 | 5/5 | Phiên `9659bf2c` (4,6–6,6 s). LLM TTFB TB 0,89 s (baseline 0,88 s). STT nghe sai 2 câu ("ngành khác" thành "ngành pháp", "một tín chỉ" thành "một tiếng chỉ"). Câu đổi ngành thiếu điều kiện "không phải năm cuối". `gpt-4.1-nano` dự định thử đã bị OpenAI ngừng (lỗi 404) |
| 3 | `VAD_STOP_SECS=0.8` | 5,9 | 0 | 5/5 | Phiên `c93cc8a9` (5,2–6,7 s). Chậm hơn baseline 1,0 s. STT không nghe sai câu nào |

Cách đo: từ lúc ngừng nói (thời điểm có transcript trừ STT TTFB trong log) đến `Bot started speaking`. Mỗi cấu hình một phiên, 5 câu giống nhau, mỗi câu lấy lần hỏi đầu: học lại nâng điểm, ốm không đi thi, trường hợp bị đuổi học, đổi ngành, học phí một tín chỉ (câu ngoài phạm vi).

Kết luận cấu hình chốt và trade-off: giữ baseline (`gpt-4o-transcribe`, `gpt-4.1-mini`, `VAD_STOP_SECS=0.2`). `VAD_STOP_SECS=0.8` chậm thêm khoảng 1 giây, trong khi baseline 0.2 cũng không cắt lời lần nào, nên chưa thấy lợi ích. `gpt-4o-mini` không nhanh hơn (5,4 s so với 4,9 s, LLM TTFB gần bằng nhau) và có một câu trả lời thiếu điều kiện. STT mini cho độ trễ tương đương (4,8 s); số câu nghe sai ít hơn nhưng 5 câu một phiên chưa đủ để kết luận. Hạn chế: mẫu nhỏ, chênh lệch dưới khoảng 0,5 giây có thể chỉ là dao động mạng.

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý chủ đề khác | Có, bằng giọng nói: hỏi học phí ở nhiều phiên, lần nào cũng từ chối |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn | Có: khi STT nghe ra chữ vô nghĩa, bot hỏi lại hoặc từ chối (phiên `142075db`) |
| Người dùng ngắt lời | Bot dừng nói ngay và nghe câu mới | Có (phiên `1c9fedbf`, lúc còn dùng knowledge base mẫu): bot dừng ngay khi VAD phát hiện tiếng nói |
| Provider lỗi 401/429/timeout | Báo cho người dùng biết | Chưa thử 401/429/timeout. Đã gặp lỗi 404 (model LLM bị ngừng): bot im lặng hoàn toàn, lỗi chỉ hiện trong log. Đây là hạn chế chưa sửa |
| Người dùng im lặng lâu | Kết thúc phiên | Chưa thử. Mặc định của `PipelineWorker` là huỷ pipeline sau 300 giây không có hoạt động nói |

## 6. Reproducibility

- Python 3.12.10, `pipecat-ai` 1.18.0, `openai` 3.68.0.
- Model: như bảng mục 2.
- Cài và chạy:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
Copy-Item .env.example .env   # điền OPENAI_API_KEY
voice-agent check --online
voice-agent run               # http://localhost:7860/client
```

- Máy đo latency: Intel Core i5-13420H, 16 GB RAM, Windows 11, mạng Wi-Fi.
