---
id: "skill-agent-shared-skill-prompt-authoring-v1"
kind: "agent-skill"
version: "1.0.0"
status: "draft-review-required"
scope: "shared"
agent_keys: ["game-content-qa","local-knowledge","needs-driven-utility","network-policy","prompt-linter"]
competency_id: "skill_prompt_authoring"
prompt_id: "prompt-agent-shared-skill-prompt-authoring-v1"
---

# Thiết kế và quản trị Skill/Prompt

## Mục tiêu
Tạo, kiểm tra, đăng ký và duy trì Skill cùng Prompt độc lập, có định danh ổn định, hợp đồng rõ ràng và liên kết một-một.

## Khi sử dụng
Dùng khi bổ sung năng lực cho Agent, tạo hướng dẫn có thể tái sử dụng, thiết kế prompt vận hành hoặc rà soát tài nguyên trước khi mở rộng.

## Quy trình
1. Xác định mục tiêu, Agent đích, phạm vi, điều kiện kích hoạt và phần ngoài phạm vi.
2. Kiểm tra registry để tránh trùng chức năng, ID hoặc tài nguyên gần giống không cần thiết.
3. Tạo một file Skill riêng và một file Prompt riêng; mỗi file có `id` riêng.
4. Liên kết Prompt với đúng Skill bằng `skill_id`; liên kết Agent bằng entity ID hoặc khóa đã đăng ký.
5. Khai báo input/output contract, capability phụ thuộc, quyền truy cập, giới hạn, lỗi và tiêu chí nghiệm thu.
6. Viết test cho đầu vào thiếu, dữ liệu không đáng tin cậy, xung đột chỉ dẫn, đầu ra sai cấu trúc và trường hợp ngoài phạm vi.
7. Đăng ký metadata; xác thực ID, đường dẫn và mọi tham chiếu.
8. Chỉ đổi trạng thái khỏi draft sau review, test và phê duyệt theo governance.

## Quy tắc định danh
- `id` xác định duy nhất một Skill hoặc Prompt, không phụ thuộc tên hiển thị.
- Không dùng đường dẫn làm khóa quan hệ; đường dẫn chỉ là vị trí lưu trữ.
- Không tham chiếu ID chưa đăng ký hoặc tái sử dụng ID đã cấp.

## Đầu ra
Một Skill file, một Prompt file, registry entry, quan hệ ID, contract và test tương ứng.

## Tiêu chí chất lượng
- Mỗi Skill và Prompt có một file nội dung riêng.
- Mỗi file có ID duy nhất; Skill ID và Prompt ID không trùng nhau.
- Prompt tham chiếu đúng Skill; registry trỏ đúng đường dẫn.
- Không tự cấp quyền, capability hoặc trạng thái production.
- Mọi tuyên bố về test, review, triển khai phải có bằng chứng.

## Trạng thái
Draft review required. Đăng ký không đồng nghĩa Agent đã thành thạo hoặc mô hình đã được huấn luyện.
