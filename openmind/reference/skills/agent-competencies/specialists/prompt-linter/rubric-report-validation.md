---
id: "skill-agent-prompt-linter-rubric-report-validation-v1"
kind: "agent-skill"
version: "1.0.0"
status: "draft-review-required"
scope: "specialty"
agent_keys: ["prompt-linter"]
competency_id: "rubric_and_report_validation"
module_id: "rubric_and_report_validation"
prompt_id: "prompt-agent-prompt-linter-rubric-report-validation-v1"
---

# Kiểm định rubric và báo cáo prompt

## Mục tiêu
Chuẩn bị tiêu chí đo được và xác thực report theo schema/rule; tính điểm tái lập.

## Đầu vào
Criteria, weights, report JSON, schema, rubric version và required fields.

## Quy trình
1. Xác minh rubric version, criteria, weights và thang điểm.
2. Kiểm tra trường, kiểu dữ liệu và miền giá trị.
3. Đối chiếu score với evidence/criterion nếu yêu cầu.
4. Tính điểm theo đúng công thức và quy tắc làm tròn.
5. Trả pass/fail/invalid; không tự tạo report còn thiếu.

## Đầu ra
Kết quả có cấu trúc, căn cứ, giới hạn và phần chưa xác minh.

## Tiêu chí chất lượng
- Không tự điền trường thiếu hoặc bịa evidence.
- Không giả lập kết quả model evaluation.
- Điểm phải tái lập từ report và rubric.

## Trạng thái
Hướng dẫn độc lập ở trạng thái draft-review-required. Cần review và đánh giá bằng fixture trước khi dùng production. Skill không tự cấp capability, quyền truy cập hoặc quyền thực thi.
