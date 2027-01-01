# Nhiệm vụ Hệ thống

Web app luyện IELTS mỗi ngày 5–10 phút, có phần Speaking ghi âm được AI góp ý. Giao diện mặc định tiếng Anh, có chế độ tiếng Việt.

**Trạng thái:** mới có khung backend và lõi nhiệm vụ hằng ngày (chọn bài, streak, Lá chắn). Chưa có màn hình nào để dùng.

## Tài liệu

| File | Nội dung |
| --- | --- |
| [00 Quyết định](docs/new_docs/00_decisions.md) | Quyết định chung. Tài liệu khác nói khác thì file này đúng |
| [01 Product](docs/new_docs/01_product_spec.md) | Phạm vi, yêu cầu, danh sách task |
| [02 Architecture](docs/new_docs/02_system_architecture.md) | Kiến trúc, dữ liệu, lõi nghiệp vụ |
| [03 Content](docs/new_docs/03_content_pedagogy_spec.md) | Học liệu và quy tắc chấm |
| [04 API & UX](docs/new_docs/04_api_contract_ux_flows.md) | API và luồng màn hình |
| [Triển khai](DEPLOYMENT_PLAN.md) | VPS, backup, CI/CD, checklist |

## Chạy trên máy dev

Cần [uv](https://docs.astral.sh/uv/) và Kiri (hoặc Docker). Từ thư mục gốc:

```powershell
kiri compose -f deploy/compose.dev.yml up -d --wait
cd backend
copy .env.example .env
uv sync
uv run alembic upgrade head
uv run pytest
uv run uvicorn quest.api.main:create_app --factory --reload
```

Mở `http://127.0.0.1:8000/api/health` để kiểm tra.

## App cũ

App IELTS Reading Coach (FastAPI, Rust gateway, Next.js, Supabase) đã được gỡ khỏi `main`. Các file khác trong `docs/` là tài liệu của app này. Code cũ nằm ở tag `legacy-reading-coach`:

```powershell
git worktree add ../reading-coach-cu legacy-reading-coach
```

Lấy riêng một thư mục, ví dụ bộ component giao diện:

```powershell
git checkout legacy-reading-coach -- frontend-next/src/components/ui
```
