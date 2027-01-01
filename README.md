# Nhiệm vụ Hệ thống

Web app luyện IELTS mỗi ngày 5–10 phút, có phần Speaking ghi âm được AI góp ý. Giao diện mặc định tiếng Anh, có chế độ tiếng Việt.

**Trạng thái:** đang ở giai đoạn thiết kế, chưa có code.

## Tài liệu

| File | Nội dung |
| --- | --- |
| [00 Quyết định](docs/new_docs/00_decisions.md) | Quyết định chung. Tài liệu khác nói khác thì file này đúng |
| [01 Product](docs/new_docs/01_product_spec.md) | Phạm vi, yêu cầu, danh sách task |
| [02 Architecture](docs/new_docs/02_system_architecture.md) | Kiến trúc, dữ liệu, lõi nghiệp vụ |
| [03 Content](docs/new_docs/03_content_pedagogy_spec.md) | Học liệu và quy tắc chấm |
| [04 API & UX](docs/new_docs/04_api_contract_ux_flows.md) | API và luồng màn hình |
| [Triển khai](DEPLOYMENT_PLAN.md) | VPS, backup, CI/CD, checklist |

## App cũ

App IELTS Reading Coach (FastAPI, Rust gateway, Next.js, Supabase) đã được gỡ khỏi `main`. Các file khác trong `docs/` là tài liệu của app này. Code cũ nằm ở tag `legacy-reading-coach`:

```powershell
git worktree add ../reading-coach-cu legacy-reading-coach
```

Lấy riêng một thư mục, ví dụ bộ component giao diện:

```powershell
git checkout legacy-reading-coach -- frontend-next/src/components/ui
```
