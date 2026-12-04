# Foundation Models

> OpenMind · Mở rộng tư duy. Kiến tạo AI có cấu trúc.

## Tổng quan

Mộc (mã kỹ thuật `openmind-om0`, OM-0) là decoder-only byte-level language model do OpenMind tự triển khai. Model khởi tạo ngẫu nhiên và chỉ học khi người vận hành thực hiện một lần huấn luyện thật với corpus được phép sử dụng.

**Giới hạn quan trọng:** cấu hình OM-0 hiện là prototype nhỏ (`d_model=128`, 4 layers, 4 heads, `max_seq_len=256`; CLI huấn luyện mới mặc định sequence length 128). Tokenizer byte-level dùng một token cho mỗi byte UTF-8, nên context tiếng Việt thực tế ngắn hơn số ký tự nhìn thấy. Cấu hình này chưa đủ căn cứ để tuyên bố trợ lý tổng quát có năng lực suy luận mạnh. Cần thiết kế tokenizer/context và huấn luyện lại trước khi đánh giá các mục tiêu code, toán và suy luận.

OpenMind cũng có một kiến trúc Sparse-MoE nghiên cứu bản địa trong `om0_hybrid_model.py`, với latent KV attention, shared experts và top-k routed experts. Đây chưa phải runtime mặc định; cần benchmark so sánh với OM-0 baseline trước khi hợp nhất vào một kiến trúc phát hành duy nhất.

## Native inference

Mộc nạp checkpoint trực tiếp vào worker Python/PyTorch. Node.js giao tiếp qua stdin/stdout pipes; không có HTTP model server, API key, Ollama, OpenAI-compatible provider hoặc dịch vụ inference bên ngoài.

Thành phần:
- om0_model.py: tokenizer byte-level UTF-8, model và cấu hình.
- om0_training.py: corpus validation, train loop, checkpoint và provenance.
- om0_worker.py: inference worker qua pipe nội bộ.
- openmind_lm.py: CLI train/status/generate.
- om0_server.py: compatibility stub; không tạo server.

## Huấn luyện và chạy

~~~bash
python -m pip install torch
python library/foundation_models/openmind_lm.py train \
  --data ./training-data/approved-corpus \
  --manifest ./training-data/approved-corpus/manifest.json \
  --output ./artifacts/openmind-om0.pt \
  --steps 1000

python library/foundation_models/openmind_lm.py status \
  --checkpoint ./artifacts/openmind-om0.pt

npm --prefix library run ai:health
npm --prefix library run ai:chat
~~~

Mọi corpus phải có `manifest.json` khớp hash từng file, quyền huấn luyện và privacy review được phê duyệt. Corpus mẫu hiện tại trong `training-data/om0/` chưa có nguồn/giấy phép được xác minh nên pipeline sẽ từ chối huấn luyện. Teacher data tạo từ OM-0 local cũng phải được duyệt thủ công trước khi dùng. Đây là self-distillation nghiên cứu, không phải nguồn teacher độc lập.

## Trạng thái

- Current product scope is text-only. Image/VLM and audio entrypoints are frozen; the VLM CLI/model loader/training functions and local speech adapters reject execution with `MEDIA_CAPABILITIES_FROZEN`.
- Chưa có checkpoint OM-0 đã huấn luyện được commit.
- Không có model checkpoint bên ngoài nào được phép thay thế trọng số OpenMind.
- Các model/framework upstream chỉ là tài liệu tham khảo; canonical training pipeline từ chối backend có trạng thái `reference-only`.
- Chưa có benchmark đủ căn cứ để gọi model là production-quality.
- Không tương thích trực tiếp với weights/tokenizer Qwen/GPT.
- PyTorch được dùng như thư viện tính toán/autograd; không cung cấp pretrained weights.
- Image/VLM source files and audio adapter source remain reference-only. Their direct model construction, training/inference CLI, speech adapter creation and registration entrypoints are disabled with `MEDIA_CAPABILITIES_FROZEN`.

## Kiểm thử

~~~bash
npm --prefix library test
python -m unittest discover -s library/foundation_models -p 'test_*.py' -v
~~~

Kiểm thử source không chứng minh checkpoint, phần cứng, chất lượng mô hình, adapters hoặc cấu hình offline của máy đích.
