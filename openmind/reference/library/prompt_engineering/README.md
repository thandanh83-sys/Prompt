# Prompt Engineering

> OpenMind · Mở rộng tư duy. Kiến tạo AI có cấu trúc.

## Tổng quan

Prompt contracts và lint/evaluation helpers tách khỏi model runtime.

## Phạm vi và cách dùng

Agent Contract Builder dựng messages và validate structured JSON; Prompt Linter Core phân loại, rubric, error taxonomy và scoring report.

## Liên kết và tích hợp

Prepare evaluation contract không tự tạo evaluation report; model-based evaluation cần evaluator riêng.

## Trạng thái và nguyên tắc vận hành

Không gọi provider nếu không có runtime adapter.

## Kiểm tra

Từ repository root, chạy các kiểm thử phù hợp với component và môi trường đã cài. Với thư viện JavaScript/ESM, bộ kiểm thử tổng hợp là:

```bash
npm --prefix library test
```

Lệnh này kiểm tra code trong repository; không chứng minh model weights, external services, host extensions hoặc deployment đã được cấu hình trên máy đích.
