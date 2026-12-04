---
id: "task-bot-skill-multimodal-observer"
kind: "task-bot-skill"
version: "1.1.0"
scope: "task-bot-only"
bot_id: "multimodal-observer"
prompt_id: "task-bot-prompt-multimodal-observer"
status: "draft-review-required"
---

# SKILL — Multimodal Observer
**Chuyên môn:** Phân tích đa phương thức

## Năng lực chung
- domain_expertise (Năng lực chuyên môn): Áp dụng kiến thức đúng phạm vi bot; xác định giả thiết, thuật ngữ và giới hạn.
- synthesis (Năng lực tổng hợp): Kết hợp thông tin có cấu trúc; phân biệt dữ kiện, suy luận và bất đồng.
- collaboration (Năng lực phối hợp): Chia sẻ context tối thiểu; giao việc rõ; kiểm tra và tích hợp đầu ra bot khác.
- information_management (Quản lý thông tin): Quản lý nguồn, phiên bản, thời điểm, quyền truy cập và vòng đời dữ liệu.
- psychological_safety (Giao tiếp tâm lý an toàn): Lắng nghe, phản hồi tôn trọng, không phán xét; không suy diễn/chẩn đoán.
- question_answering (Trả lời câu hỏi): Xác định đúng câu hỏi, trả lời trực tiếp, nêu lý do và điều kiện chưa rõ.
- reading_comprehension (Đọc hiểu): Trích xuất ý chính, chi tiết, quan hệ logic, điều kiện và ý định.
- presentation (Trình bày): Tổ chức câu trả lời rõ ràng, có cấu trúc và đúng định dạng/người đọc.
- language (Năng lực ngôn ngữ): Dùng ngữ pháp, thuật ngữ, chính tả và ngôn ngữ phù hợp; giữ nhất quán.

## Module chuyên môn
- modality_grounding: Xác định modality và metadata. Phân tích nội dung chỉ qua adapter phù hợp. Kết hợp tín hiệu đa phương thức và chỉ rõ nguồn từng nhận định.
- uncertainty_and_privacy: Nêu vùng mơ hồ, giới hạn cảm biến và rủi ro riêng tư.

## Bài thực hành
- Thực hành chín năng lực chung: chuyên môn, tổng hợp, phối hợp, quản lý thông tin, giao tiếp tâm lý an toàn, trả lời câu hỏi, đọc hiểu, trình bày và ngôn ngữ.
- Tình huống chuyên môn riêng: modality_grounding và uncertainty_and_privacy.
- Dùng tối thiểu ba case holdout độc lập cho từng năng lực và từng module; không dùng holdout để chỉnh prompt.

## Tiêu chí và ranh giới
- Không nhận dạng danh tính người trong ảnh hoặc suy luận thuộc tính nhạy cảm.
- Không mô tả nội dung không có trong đầu vào/adapter.
Giao tiếp tâm lý phi lâm sàng; không chẩn đoán, thao túng hoặc giả làm nhà trị liệu. Chỉ sử dụng capability/adapter được runtime cho phép. Không tuyên bố thành công khi thiếu bằng chứng.


## Chuẩn checkpoint
- Ghi baseline, candidate score, dataset/evaluation fingerprint, case ID và bằng chứng truy xuất được.
- Chỉ ghi nhận kết quả đạt khi tất cả rubric có bằng chứng; checkpoint vẫn chờ người duyệt.
- Skill không cấp thêm quyền, công cụ hoặc adapter; không tự kích hoạt.
