# Prompt — Prompt Evaluator

Ứng dụng phân tích, đánh giá và tối ưu hóa prompt bằng bộ tiêu chí tiếng Việt, phát hiện lỗi có bằng chứng và xác thực cấu trúc báo cáo trước khi trả kết quả.

## AI backend

OpenMind OM-0 là backend mặc định, chạy cục bộ và không gửi prompt đến dịch vụ AI bên ngoài. Thiết lập trong `openmind/README.md`.

- `AI_BACKEND=openmind`: mô hình OM-0 cục bộ (mặc định).
- `AI_BACKEND=groq`: chế độ tương thích cũ, chỉ bật khi chủ động cài `requirements-groq.txt` và cung cấp `GROQ_API_KEY`.

OpenMind hiện là mô hình thử nghiệm. Mã nguồn đã được tích hợp nhưng **chưa có checkpoint đã huấn luyện**; API đánh giá sẽ trả lỗi rõ ràng cho tới khi checkpoint hợp lệ có mặt. Không có fallback âm thầm giữa hai backend.

## Cấu trúc

- `main.py`: FastAPI API, phân loại prompt, điều phối model và lưu lịch sử.
- `rules_v38.py`, `error_rules.py`, `validator.py`: bộ tiêu chí và hợp đồng đầu ra hiện tại.
- `openmind/foundation_models/`: OM-0 model, training, worker và preflight.
- `openmind/prompt_engineering/prompt_linter/`: implementation tham chiếu Prompt Linter của OpenMind.
- `openmind/reference/`: registry, agent/bot/expert, prompt/skill, proxy và tài liệu kiến trúc từ OpenMind.

## Chạy local

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:ADMIN_PASSWORD = "set-a-local-admin-password"
$env:ADMIN_SECRET_TOKEN = "set-a-long-random-token"
$env:AI_BACKEND = "openmind"
uvicorn main:app --host 127.0.0.1 --port 8000
```

Để kiểm tra cấu hình OM-0 trước khi huấn luyện, xem `openmind/README.md`. Không commit mật khẩu, token, API key, dữ liệu cá nhân hoặc checkpoint.
