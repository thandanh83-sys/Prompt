# Prompt Linter

> OpenMind · Mở rộng tư duy. Kiến tạo AI có cấu trúc.

## Tổng quan

Python package deterministic cho prompt classification, technique detection, rubric, error taxonomy, report validation và weighted scoring.

## Phạm vi và cách dùng

Facade Node dùng Python runtime adapter với JSON stdin/stdout; chuẩn bị evaluation instructions không tạo report.

## Liên kết và tích hợp

Không cần hosted database hoặc API key.

## Trạng thái và nguyên tắc vận hành

Chạy `python -m unittest discover -s library/prompt_engineering/prompt_linter/tests -v`.

## Kiểm tra

Từ repository root, chạy các kiểm thử phù hợp với component và môi trường đã cài. Với thư viện JavaScript/ESM, bộ kiểm thử tổng hợp là:

```bash
npm --prefix library test
```

Lệnh này kiểm tra code trong repository; không chứng minh model weights, external services, host extensions hoặc deployment đã được cấu hình trên máy đích.
