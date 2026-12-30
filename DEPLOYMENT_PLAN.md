# Kế hoạch Triển khai (Deployment Plan) - IELTS Reading Coach

Tài liệu này hướng dẫn chi tiết cách triển khai dự án **IELTS Reading Coach** lên môi trường Production với quy mô từ **10 đến 20 người dùng**. Mục tiêu là tối ưu hóa chi phí (hoặc hoàn toàn miễn phí) nhưng vẫn đảm bảo độ ổn định và trải nghiệm mượt mà.

---

## 1. Tổng quan Kiến trúc

Hệ thống được thiết kế theo mô hình tách biệt giữa Frontend và Backend:

```mermaid
graph TD
    User([Người dùng 10-20 users]) -->|Truy cập| FE[Frontend Next.js - Vercel]
    FE -->|API Requests| BE[Backend FastAPI - Render/Railway]
    BE -->|Query / Auth| DB[(Database Supabase - Postgres)]
    BE -->|Lấy luồng âm thanh| TTS[Microsoft Edge TTS]
    BE -->|Phân tích & Phản hồi AI| AI[AI Providers: Groq / Gemini / OpenRouter]
```

*   **Frontend**: Next.js (chạy chế độ React Client Component kết hợp Server rendering).
*   **Backend**: FastAPI (Python), xử lý logic, điều phối AI, phân tích từ vựng, sinh âm thanh bài đọc qua `edge-tts`.
*   **Database & Storage**: Supabase (PostgreSQL để lưu dữ liệu, Supabase Storage lưu cache hoặc tài liệu nếu cần).

---

## 2. Lựa chọn Dịch vụ & Ước tính Chi phí

Với quy mô **10 - 20 người dùng**, các gói **Miễn phí (Free Tier)** của các nhà cung cấp dịch vụ đám mây hiện tại hoàn toàn đáp ứng được.

| Thành phần | Dịch vụ đề xuất | Gói dịch vụ | Chi phí dự kiến | Lý do chọn |
| :--- | :--- | :--- | :--- | :--- |
| **Database & Auth** | **Supabase** | Free Tier | **0 USD** | Free tier cung cấp 500MB DB, 5GB Storage, đủ cho hàng ngàn bài báo và từ vựng của 20 users. |
| **Frontend** | **Vercel** | Hobby | **0 USD** | Tích hợp Next.js hoàn hảo, tốc độ tải trang cực nhanh (CDN toàn cầu), hỗ trợ SSL miễn phí. |
| **Backend** | **Railway** <br> *(Khuyên dùng)* | Hobby/Developer | **~2 - 3 USD** / tháng | Khởi động cực nhanh, không bị chế độ ngủ (sleep) khi không có request, tính phí theo lượng CPU/RAM thực tế. |
| **Backend (Alt)** | **Render** | Free Tier | **0 USD** | Phù hợp nếu muốn hoàn toàn miễn phí. Điểm yếu: Server sẽ "ngủ" sau 15 phút không hoạt động (Cold Start mất ~50s cho request đầu). |
| **AI API** | **Groq / Gemini** | Developer / Free | Tùy lượng sử dụng | Groq có các model miễn phí hoặc cực rẻ. Gemini cung cấp API miễn phí ở hạn mức thấp. |

> [!TIP]
> **Khuyến nghị tối ưu**: Nên chọn **Vercel (Free)** + **Supabase (Free)** + **Railway (~2-3 USD/tháng)**. Khoản phí 2-3 USD từ Railway giúp loại bỏ hoàn toàn hiện tượng lag khi mở app sau một khoảng thời gian dài (Cold Start).

---

## 3. Các bước Triển khai Chi tiết

### Bước 1: Chuẩn bị Cơ sở dữ liệu (Supabase)
1. Tạo một project mới trên [Supabase](https://supabase.com/).
2. Vào mục **SQL Editor** trong Supabase Dashboard.
3. Copy nội dung file [schema.sql](file:///C:/Working/IELTSApp/supabase/schema.sql) chạy trước để tạo các bảng (articles, user_vocabulary, review_logs, v.v.).
4. Copy nội dung file [seed.sql](file:///C:/Working/IELTSApp/supabase/seed.sql) chạy để khởi tạo các dữ liệu mẫu cần thiết.
5. Vào mục **Settings -> API** để lấy các thông tin:
    *   `Project URL`
    *   `anon public API key`
    *   `service_role API key` *(chỉ điền vào biến môi trường Backend, tuyệt đối không đưa lên Frontend)*.

---

### Bước 2: Triển khai Backend (FastAPI)

#### Phương án A: Triển khai trên Railway (Khuyên dùng)
1. Đăng nhập vào [Railway.app](https://railway.app) bằng tài khoản GitHub.
2. Chọn **New Project -> Deploy from GitHub repo** và chọn repository chứa code của bạn.
3. Thêm các biến môi trường (Environment Variables) trong mục **Variables** (xem danh sách ở phần 4).
4. Railway sẽ tự động phát hiện Python và file `requirements.txt` để build.
5. Trong phần cấu hình Service, thêm Start Command:
   ```bash
   uvicorn backend.src.app.main:app --host 0.0.0.0 --port $PORT
   ```
6. Railway sẽ sinh ra một URL công khai cho backend (Ví dụ: `https://backend-production-xxxx.up.railway.app`).

#### Phương án B: Triển khai trên Render (Miễn phí hoàn toàn)
1. Tạo tài khoản trên [Render.com](https://render.com).
2. Chọn **New -> Web Service** và kết nối với GitHub repo.
3. Cấu hình dịch vụ:
    *   **Runtime**: `Python 3`
    *   **Build Command**: `pip install -r requirements.txt`
    *   **Start Command**: `uvicorn backend.src.app.main:app --host 0.0.0.0 --port $PORT`
4. Cấu hình các biến môi trường trong tab **Environment**.
5. Render sẽ cung cấp URL dạng: `https://ielts-backend.onrender.com`.

---

### Bước 3: Triển khai Frontend (Next.js) trên Vercel
1. Truy cập [Vercel.com](https://vercel.com) và kết nối với tài khoản GitHub.
2. Chọn **Add New -> Project**, sau đó import repo chứa mã nguồn.
3. Thiết lập thư mục gốc:
    *   Do dự án chứa Next.js trong thư mục con `frontend-next`, bạn cần chọn **Root Directory** là `frontend-next`.
4. Cấu hình **Framework Preset**: Vercel sẽ tự động nhận diện là **Next.js**.
5. Cấu hình các biến môi trường:
    *   `NEXT_PUBLIC_API_BASE_URL`: URL Backend vừa lấy ở **Bước 2** (Ví dụ: `https://backend-production-xxxx.up.railway.app/api`).
6. Nhấn **Deploy**. Sau khi hoàn tất, Vercel sẽ cấp một tên miền miễn phí dạng `https://your-project.vercel.app`.

---

### Bước 4: Cấu hình CORS cho Backend
Để Frontend ở tên miền Vercel có thể gọi API đến Backend ở tên miền Railway/Render, bạn phải cập nhật biến môi trường `BACKEND_CORS_ORIGINS` ở Backend.

Ví dụ cấu hình tại Backend:
```env
BACKEND_CORS_ORIGINS=["https://your-project.vercel.app", "http://localhost:3000"]
```

---

## 4. Cấu hình Biến Môi trường (Environment Variables)

### Biến môi trường cho Backend (Railway / Render)
Cần thiết lập đầy đủ các biến sau trong phần quản lý cấu hình của Hosting Provider:

```env
# Môi trường chạy ứng dụng
ENV=production

# Supabase Credentials (Lấy từ Settings -> API ở Supabase)
SUPABASE_URL=https://xxxx.supabase.co
SUPABASE_ANON_KEY=your-anon-key
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key

# Mặc định User ID (Sử dụng seed user ID hoặc cấu hình Auth sau này)
SUPABASE_DEFAULT_USER_ID=00000000-0000-0000-0000-000000000000

# AI APIs Keys (Ít nhất điền một nhà cung cấp)
GROQ_API_KEY=your-groq-api-key
GEMINI_API_KEY=your-gemini-api-key
OPENROUTER_API_KEY=your-openrouter-api-key

# Cho phép Frontend truy cập (CORS)
BACKEND_CORS_ORIGINS=["https://tên-miền-frontend-của-bạn.vercel.app"]
```

### Biến môi trường cho Frontend (Vercel)
```env
# Trỏ đến API của Backend (Nhớ thêm /api ở cuối)
NEXT_PUBLIC_API_BASE_URL=https://tên-miền-backend-của-bạn.up.railway.app/api
```

---

## 5. Vấn đề Vận hành & Bảo mật

*   **Bảo mật API Keys**: Tuyệt đối không để lộ `SUPABASE_SERVICE_ROLE_KEY` hay các API Key của Groq/Gemini trong mã nguồn frontend hoặc đẩy lên git công khai.
*   **Quản lý phiên bản bài đọc**: Do đối tượng là nhóm nhỏ 10-20 người, nếu không tích hợp hệ thống Auth (Đăng nhập), tất cả mọi người sẽ dùng chung một User ID mặc định (`00000000-0000-0000-0000-000000000000`). Mọi người sẽ thấy chung danh sách bài đọc và từ vựng.
    *   *Giải pháp nâng cao*: Nếu muốn phân tách dữ liệu cá nhân, bạn cần bật tính năng **Supabase Auth** trên Frontend và truyền Access Token qua Header `Authorization: Bearer <token>` lên Backend để xử lý phân quyền.
*   **Xử lý Cold Start ở Render (Nếu chọn Free Tier)**: Để tránh việc người dùng đầu tiên trong ngày phải đợi 50s tải trang, bạn có thể thiết lập một cronjob đơn giản ở máy cá nhân hoặc dùng dịch vụ miễn phí như `cron-job.org` để ping vào endpoint `/api/health` của Backend mỗi 10 phút nhằm giữ cho backend luôn hoạt động.
