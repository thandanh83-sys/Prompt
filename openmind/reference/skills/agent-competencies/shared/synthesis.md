---
id: "skill-agent-shared-synthesis-v1"
kind: "agent-skill"
version: "1.0.0"
status: "draft-review-required"
scope: "shared"
agent_keys: ["game-content-qa","local-knowledge","needs-driven-utility","network-policy","prompt-linter"]
competency_id: "synthesis"
module_id: undefined
prompt_id: "prompt-agent-shared-synthesis-v1"
---

# Năng lực tổng hợp

## Mục tiêu
Tích hợp nhiều dữ kiện và đầu ra mà vẫn giữ khác biệt, mâu thuẫn, provenance và mức độ chắc chắn.

## Đầu vào
Yêu cầu, dữ kiện, ngữ cảnh, nguồn và capability được phép.

## Quy trình
1. Chuẩn hóa thuật ngữ nhưng giữ nguyên nguồn gốc từng nguồn.
2. Tách dữ kiện, suy luận, giả định, ý kiến và khuyến nghị.
3. Lập ma trận đồng thuận, khác biệt, mâu thuẫn và khoảng trống.
4. Đánh giá chất lượng, độ mới và tính độc lập của nguồn.
5. Viết kết luận gắn claim với nguồn và nêu bất định.

## Đầu ra
Kết quả có cấu trúc, căn cứ, giới hạn và phần chưa xác minh.

## Tiêu chí chất lượng
- Không lấy số lượng nguồn làm bằng chứng độc lập.
- Không che giấu mâu thuẫn hoặc suy diễn quan hệ nhân quả.
- Mọi kết luận trọng yếu phải truy ngược được.

## Trạng thái
Hướng dẫn độc lập ở trạng thái draft-review-required. Cần review và đánh giá bằng fixture trước khi dùng production. Skill không tự cấp capability, quyền truy cập hoặc quyền thực thi.
