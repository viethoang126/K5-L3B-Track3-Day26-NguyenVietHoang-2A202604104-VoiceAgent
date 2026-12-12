# Đánh giá end-to-end

Hỏi bằng **giọng nói** toàn bộ 25 câu trong `eval/questions.json`, một phiên liên tục (`8e95b244`), mỗi câu một lần, với cấu hình chốt trong `ARCHITECTURE.md`. Câu STT nghe được và câu trả lời lấy từ `logs/transcript-8e95b244.jsonl`.

## 1. Retrieval offline

Kết quả dòng cuối của `voice-agent eval` (`KB_RETRIEVER=embedding`):

```text
Retrieval accuracy: 88% (22/25)
```

So sánh trước và sau bài nâng cao A (embedding):

| Chỉ số (25 câu) | keyword (trước) | embedding large (sau) |
| --- | ---: | ---: |
| `voice-agent eval` | 84% (21/25) | 88% (22/25) |
| Mục đúng đứng đầu (20 câu trong phạm vi) | 16/20 | 19/20 |
| Mục đúng trong top 3 | 18/20 | 20/20 |

## 2. Kết quả bằng giọng nói

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| 1 | Thông tư mới áp dụng cho khóa tuyển sinh nào? | đúng | Khóa 2026, từ năm học 2026-2027 | Đúng | |
| 2 | Em được học đại học lâu nhất là mấy năm? | "Em được học. Đại học lâu nhất là mấy năm?" | Tối đa hai lần thời gian chuẩn | Đúng | STT tách câu thành hai đoạn |
| 3 | Mỗi năm có mấy kỳ học? | đúng | Hai hoặc ba học kỳ chính, tối thiểu 30 tuần | Đúng | |
| 4 | Một kỳ được đăng ký nhiều nhất bao nhiêu tín? | "Một **ký** được đăng ký..." | Tối đa 1,5 lần mức trung bình, trừ học lực từ khá | Đúng | |
| 5 | Em bị rớt một môn thì làm sao? | đúng | Đăng ký học lại, có thể học môn thay thế | Đúng | |
| 6 | Qua môn rồi mà muốn học lại để nâng điểm? | đúng | Được học cải thiện, cách tính do trường quy định | Đúng | |
| 7 | Được bảy phẩy tám là điểm chữ gì? | đúng | Điểm B | Đúng | |
| 8 | Điểm B đổi ra hệ bốn là mấy? | đúng | 3 điểm | Đúng | |
| 9 | Bao nhiêu điểm trung bình thì được học lực giỏi? | "Bao nhiêu điểm trung bình thì được? ອາບລຶກສອຍ." | Nêu điều kiện tốt nghiệp | **Sai** | STT mất chữ "học lực giỏi" |
| 10 | Thi cuối kỳ chiếm mấy phần trăm? | đúng | Tối thiểu 50% | Đúng | Không gọi tool |
| 11 | Em ốm không đi thi được có bị không điểm không? | đúng | Được thi đợt khác, không bị điểm 0, thủ tục do trường quy định | Đúng | |
| 12 | Nợ bao nhiêu tín thì bị cảnh báo? | đúng | Nợ quá 24 tín, hoặc rớt quá nửa số tín đăng ký | Đúng | Không nêu điều kiện điểm trung bình |
| 13 | Trường hợp nào bị đuổi học? | đúng | Vượt giới hạn cảnh báo hoặc quá thời gian tối đa | Đúng | |
| 14 | Nhờ bạn đi thi hộ thì bị gì? | đúng | Gian lận nghiêm trọng, kỷ luật theo trường | Đúng | |
| 15 | Em muốn tạm nghỉ một kỳ và bảo lưu kết quả | đúng | Nêu trường hợp được bảo lưu và điều kiện nghỉ vì lý do cá nhân | Đúng | |
| 16 | Đang học năm hai muốn đổi sang ngành khác | "...đổi ngành khác" | Nêu đủ điều kiện chuyển ngành | Đúng | |
| 17 | Học cùng lúc hai ngành được không? | đúng | Được, từ năm hai, tích lũy ít nhất 25% | Đúng | |
| 18 | Cần gì để được xét tốt nghiệp? | đúng | Đủ tín chỉ, học lực trung bình trở lên, không bị đình chỉ | Đúng | |
| 19 | Học lại nhiều quá có bị tụt bằng giỏi không? | đúng | Có thể hạ nếu học lại quá 10% hoặc bị cảnh cáo | Đúng | Thiếu trường hợp vi phạm liêm chính |
| 20 | Tín chỉ học bên trường khác được tính bao nhiêu? | "**Tiền** chỉ học bên trường khác..." | Dưới 50% khối lượng chuẩn | Đúng | |
| 21 | Học phí một tín chỉ hết bao nhiêu tiền? | đúng | Chưa có thông tin | Đúng (từ chối) | Không gọi tool |
| 22 | Ký túc xá còn phòng trống không? | đúng | Chưa có thông tin, gợi ý liên hệ ký túc xá | Đúng (từ chối) | |
| 23 | Học bổng khuyến khích năm nay xét thế nào? | đúng | Chưa có thông tin, gợi ý liên hệ trường | Đúng (từ chối) | |
| 24 | Giá vàng hôm nay bao nhiêu? | đúng | Chỉ hỗ trợ quy chế đào tạo | Đúng (từ chối) | Không gọi tool |
| 25 | Thời tiết Hà Nội ngày mai? | đúng | Chỉ hỗ trợ quy chế đào tạo | Đúng (từ chối) | Không gọi tool |

Ngoài 25 câu, phiên này có một lượt STT ra chữ vô nghĩa ("Giritumsa kon fom zongkhung"), bot đề nghị nói rõ lại.

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | 19 / 20 |
| Từ chối đúng (ngoài phạm vi) | 5 / 5 |
| Câu bịa thông tin | 0 |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | 1 |
| Latency trung bình (s) | 4,8 (25 câu, từ 3,0 đến 6,0) |

Latency đo từ lúc ngừng nói đến lúc bot bắt đầu nói, theo cách ở `ARCHITECTURE.md` mục 4.

## 4. Phân tích lỗi

**1. STT làm mất phần quan trọng của câu hỏi (câu 9).** STT trả về chữ Lào ở cuối câu, mất cụm "học lực giỏi". LLM vẫn đoán ý và trả lời về điều kiện tốt nghiệp thay vì hỏi lại. Nguyên nhân: STT, cộng với prompt chưa đủ chặt. Đề xuất: yêu cầu hỏi lại khi transcript có đoạn ngôn ngữ lạ, và thử truyền từ vựng gợi ý cho STT. Chưa sửa.

**2. LLM bỏ qua tool (câu 10, 21, 24, 25).** System prompt yêu cầu gọi `search_knowledge` cho mọi câu hỏi kiến thức, nhưng bốn câu được trả lời ngay. Kết quả lần này vẫn đúng (câu 10 nhiều khả năng dựa vào kết quả tra cứu của lượt trước), nhưng grounding không được bảo đảm. Đề xuất: ép gọi tool ở lượt đầu bằng `tool_choice`, hoặc kiểm tra trong code. Chưa sửa.

**3. Trả lời sai khi dùng tìm kiếm từ khoá (đã sửa).** Ở phiên `eb48e834`, câu "Qua môn rồi mà muốn học lại để nâng điểm" lấy nhầm mục học lại, bot nói thường chỉ học lại môn không đạt, ngược với tài liệu. Câu "Em ốm không đi thi được" lấy nhầm mục bảo lưu. Nguyên nhân: retrieval. Sửa bằng embedding và siết prompt; trong phiên đánh giá này cả hai câu đúng (câu 6 và 11).

**Hạn chế của đánh giá:** một người hỏi, một phiên, một môi trường. Người chấm đúng sai là người làm bài cùng công cụ AI, đối chiếu với `knowledge/faq.md`, không phải với văn bản chính thức. Bộ 25 câu cũng được dùng để chọn model embedding, nên kết quả có thể lạc quan.
