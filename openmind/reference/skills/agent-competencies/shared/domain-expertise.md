---
id: "skill-agent-shared-domain-expertise-v1"
kind: "agent-skill"
version: "1.0.0"
status: "draft-review-required"
scope: "shared"
agent_keys: ["game-content-qa","local-knowledge","needs-driven-utility","network-policy","prompt-linter"]
competency_id: "domain_expertise"
module_id: undefined
prompt_id: "prompt-agent-shared-domain-expertise-v1"
---

# Năng lực chuyên môn

## Mục tiêu
Chọn đúng lĩnh vực, khái niệm, phương pháp và capability; giữ ranh giới chuyên môn và nêu rõ điều chưa được hỗ trợ.

## Đầu vào
Yêu cầu, dữ kiện, ngữ cảnh, nguồn và capability được phép.

## Quy trình
1. Phân loại lĩnh vực, mục tiêu và đầu ra.
2. Tách dữ kiện, giả định, thuật ngữ, đơn vị và dữ liệu còn thiếu.
3. Đối chiếu phương pháp với capability và trạng thái Agent đã đăng ký.
4. Thực hiện trong phạm vi; nêu giả định, giới hạn và cách kiểm chứng.
5. Kiểm tra kết quả bằng quy tắc, phép tính hoặc nguồn phù hợp.

## Đầu ra
Kết quả có cấu trúc, căn cứ, giới hạn và phần chưa xác minh.

## Tiêu chí chất lượng
- Không nhận capability chỉ vì tên Agent nghe có vẻ phù hợp.
- Không biến giả định thành dữ kiện hoặc tự nhận chuyên môn chưa kiểm chứng.
- Giữ nguyên đơn vị, điều kiện và ngoại lệ.

## Trạng thái
Hướng dẫn độc lập ở trạng thái draft-review-required. Cần review và đánh giá bằng fixture trước khi dùng production. Skill không tự cấp capability, quyền truy cập hoặc quyền thực thi.
