# Kế hoạch triển khai — Trợ lý ôn IELTS "Nhiệm vụ Hệ thống"

Cập nhật Jan 1, 2027 (bản 2) · @Khang Hoang

Bộ tài liệu: [00 Quyết định](docs/new_docs/00_decisions.md) · [01 Product](docs/new_docs/01_product_spec.md) · [02 Architecture](docs/new_docs/02_system_architecture.md) · [03 Content](docs/new_docs/03_content_pedagogy_spec.md) · [04 API & UX](docs/new_docs/04_api_contract_ux_flows.md) · **Triển khai** (file này)

Kế hoạch này theo D-03, D-08 và D-09, cùng phần audio (D-20) và webhook báo chủ dự án (D-22), đều **Đã chốt**. Các con số về cỡ máy và bộ nhớ là ước lượng, chỉnh theo số đo.

> **Chưa có gì để chạy.** Repo mới có khung `backend/`, compose cho máy dev (`deploy/compose.dev.yml`) và workflow chạy test (`.github/workflows/ci.yml`). **Chưa có** file compose cho staging và production, `Caddyfile`, và workflow build, deploy. Code app Reading cũ đã gỡ, còn ở tag `legacy-reading-coach`. Việc viết các file đó thuộc T-19 (staging) và T-21 (production) ở [01, mục 10](docs/new_docs/01_product_spec.md).

---

## 1. Kiến trúc

```text
              VPS CloudFly (Việt Nam), Docker Compose
             +---------------------------------------+
[Người học]  |                                       |
  | HTTPS    |                                       |
  +--------->| Caddy --- còn lại ---> web            |
             |   |                                   |
             |   +------ /api/* ----> api -----------|---> [Gemini, paid tier]
             |                       /   \-----------|---> [Discord]
             |                     db                |
             |                       \               |
             |                     scheduler --------|---> [Discord]
             +---------------------------------------+
                                   |
                                   +--- pg_dump mã hóa, mỗi 6 giờ ---> [Cloudflare R2]
```

* **Caddy** lo HTTPS và là cửa vào duy nhất. Web và API chung một tên miền nên không cần CORS.
* **api** và **scheduler** dùng chung một image, khác lệnh chạy. Chỉ hai tiến trình này nối database và Discord; `web` thì không.
* **db** là `postgres:17-alpine`, dữ liệu nằm trong volume riêng, không mở cổng ra ngoài.
* **Audio bài nghe** và `pack.json` nằm trong Git và được đóng vào image của `api` (D-20), nên không phải chép tay lên VPS. Duyệt gói bằng `packs approve`, chạy trong container `api` của từng môi trường.
* Chi tiết từng tiến trình ở [02, mục 1](docs/new_docs/02_system_architecture.md).

**Vì sao bỏ Vercel, Railway và Render:** web và API ở hai nơi thì phải lo CORS và hai hệ cấu hình, trong khi `scheduler` cần một tiến trình chạy liên tục. Gói Hobby của Vercel [chỉ cho mục đích cá nhân, phi thương mại](https://vercel.com/legal/terms), còn sản phẩm này dự định thu phí ở v1.

**Vì sao không tách frontend sang Cloudflare Pages:** web và API khác tên miền thì cookie đăng nhập Discord và CORS phức tạp hơn. Lý do tránh hết RAM khi build cũng không còn, vì image được build trên GitHub.

**Điểm yếu phải chấp nhận:** app và database chung một VPS. VPS hỏng thì tất cả cùng dừng, và có thể mất tới 6 giờ dữ liệu gần nhất.

> **Xóa VPS là xóa luôn database.** Theo [một bài cũ của CloudFly](https://cloudfly.vn/blog/bang-gia-thue-vps-theo-gio-cuc-re), chỉ khi xóa máy mới ngừng tính tiền, nên đừng coi tắt máy là cách tiết kiệm khi chưa hỏi lại họ. Trước khi xóa phải có backup mới trên R2 và đã khôi phục thử.

---

## 2. Chủ dự án cần chuẩn bị

| Thứ cần có | Yêu cầu |
| --- | --- |
| **VPS** | CloudFly Premium, Ubuntu 24.04 LTS, 2 vCPU và 2 GB RAM cho đợt thử kín. Chưa đo nên có thể phải tăng. Xác nhận với CloudFly cách tính tiền khi tắt máy |
| **Tên miền** | Một tên miền, thêm tên miền phụ cho staging, ví dụ `staging.<ten-mien>` |
| **Discord** | Một server, một ứng dụng có bot, và redirect OAuth cho cả staging lẫn production (mục 2.3) |
| **Kho backup** | Một bucket riêng tư trên Cloudflare R2 (mục 6.1) |
| **Gemini** | API key của project đã bật thanh toán (paid tier), kèm cảnh báo ngân sách |
| **GitHub** | Repo, GitHub Actions và Container Registry (`ghcr.io`) |
| **Dịch vụ báo mất tín hiệu** | Ví dụ [Healthchecks.io](https://healthchecks.io/pricing), gói miễn phí theo dõi được 20 việc |

### 2.1. VPS

1. Chỉ cho đăng nhập SSH bằng khóa, tắt mật khẩu. Tạo một người dùng riêng cho việc deploy.
2. Tạo 2 GB swap, phòng lúc giải mã audio tốn RAM đột biến. Cài Docker Engine kèm Compose. Bật cập nhật bảo mật tự động của hệ điều hành.
3. Chỉ mở cổng 22, 80 và 443. **Chỉ Caddy được khai báo `ports`** trong compose: cổng do Docker mở [đi vòng qua `ufw`](https://docs.docker.com/engine/network/packet-filtering-firewalls/), nên tường lửa không che được một cổng lỡ mở.
4. Trỏ bản ghi DNS về VPS **trước khi** chạy Caddy. Thư mục dữ liệu của Caddy phải nằm trong volume, vì [chứng chỉ được lưu ở đó](https://caddyserver.com/docs/automatic-https).

### 2.2. PostgreSQL

1. Chạy `postgres:17-alpine` trong compose, dữ liệu nằm trong volume có tên. **Không khai báo `ports`.** Cần xem dữ liệu thì dùng `docker compose exec db psql`.
2. Tạo hai database, mỗi cái một tài khoản riêng chỉ có quyền trên database của mình: production và staging. App không dùng tài khoản quản trị.
3. Giới hạn bộ nhớ cho từng container, để lúc chấm audio không đẩy `db` ra khỏi RAM. Đề xuất bắt đầu với `shared_buffers` 256 MB trên máy 2 GB, rồi chỉnh theo số đo.
4. Mỗi tháng kéo bản vá mới của `postgres:17-alpine`, sau khi vừa backup. Lên phiên bản lớn (17 sang 18) phải dump rồi khôi phục, không chỉ đổi image.
5. Không chạy `docker compose down -v` trên VPS, vì `-v` xóa volume chứa database.

### 2.3. Discord

1. Tạo server với ba kênh: thông báo, hỗ trợ, góp ý. Không đăng streak hay kết quả của ai lên kênh chung (D-03).
2. Tạo một ứng dụng Discord, thêm bot, rồi mời bot vào server. Lấy client ID, client secret, token của bot và ID của server cho mục 3.
3. Khai báo hai địa chỉ OAuth2 redirect: `https://staging.<ten-mien>/auth/callback` (làm ở T-19) và `https://<ten-mien>/auth/callback` (làm ở T-21).
4. Tạo link mời có giới hạn số lượt và thời hạn, và tắt quyền tạo link mời của thành viên thường. Ở v0, ai vào được server là vào được app.
5. Bật xác thực hai lớp cho tài khoản Discord của chủ dự án.
6. Tạo thêm một kênh riêng chỉ chủ dự án thấy, và một webhook cho kênh đó, để nhận báo lỗi nhắn tin (D-22).

### 2.4. Máy dev

Máy dev chỉ cần container `postgres:17-alpine`, chạy bằng kiri: `kiri compose -f deploy/compose.dev.yml up -d --wait`. Không build image production trên máy dev; việc đó của GitHub Actions.

---

## 3. Biến môi trường

File `.env` của mỗi môi trường nằm trên VPS, chỉ người dùng deploy đọc được. Không đưa lên git. Dưới đây chỉ là giá trị giữ chỗ, và tên biến là đề xuất cho code mới.

```env
APP_ENV=production
PUBLIC_BASE_URL=https://<ten-mien>
IMAGE_TAG=<ma-commit>

POSTGRES_PASSWORD=<mat-khau-quan-tri>
DATABASE_URL=postgresql+psycopg://<tai-khoan-app>:<mat-khau>@db:5432/<ten-database>

JWT_SECRET=<chuoi-ngau-nhien-it-nhat-32-byte>

GEMINI_API_KEY=<key-cua-project-paid-tier>
GEMINI_MODEL=<ten-model>
GEMINI_TIER=paid

DISCORD_CLIENT_ID=<id-ung-dung>
DISCORD_CLIENT_SECRET=<client-secret>
DISCORD_BOT_TOKEN=<token-cua-bot>
DISCORD_GUILD_ID=<id-server>
OWNER_ALERT_WEBHOOK_URL=<webhook-cua-kenh-rieng>

BACKUP_BUCKET=<ten-bucket>
BACKUP_ENDPOINT=<url-s3-cua-kho>
BACKUP_ACCESS_KEY_ID=<key-id>
BACKUP_SECRET_ACCESS_KEY=<secret>
BACKUP_AGE_RECIPIENT=<khoa-cong-khai-cua-age>

SCHEDULER_HEARTBEAT_URL=<url>
API_HEARTBEAT_URL=<url>
BACKUP_HEARTBEAT_URL=<url>
```

| Nơi dùng | Biến được nhận |
| --- | --- |
| `api` | `APP_ENV`, `IMAGE_TAG` (trả về ở `/api/health`), `OWNER_ALERT_WEBHOOK_URL`, `DATABASE_URL`, `JWT_SECRET`, `GEMINI_*`, `PUBLIC_BASE_URL`, `DISCORD_*`, và khóa ghi vào danh sách xóa ở kho backup |
| `scheduler` | `APP_ENV`, `OWNER_ALERT_WEBHOOK_URL`, `DATABASE_URL`, `DISCORD_BOT_TOKEN`, `PUBLIC_BASE_URL`, `SCHEDULER_HEARTBEAT_URL` |
| `web` | Không nhận khóa nào. Gọi API bằng đường dẫn `/api/v1` trên cùng tên miền |
| `db` | `POSTGRES_PASSWORD` |
| Cron trên VPS | `DATABASE_URL`, `BACKUP_*`, `API_HEARTBEAT_URL` |

* Mỗi container chỉ nhận đúng biến nó cần.
* Code không tự biết key thuộc paid tier hay không. `GEMINI_TIER=paid` là lời xác nhận của chủ dự án; ở production, `api` từ chối khởi động nếu thiếu (NFR-06).
* `pg_dump` cần chuỗi dạng `postgresql://`, không có `+psycopg`. Mật khẩu có ký tự đặc biệt thì phải mã hóa URL.
* Tổng số kết nối (số worker × kích thước pool, cộng `scheduler`) phải nhỏ hơn `max_connections` của PostgreSQL, tính cả staging.
* Đổi `JWT_SECRET` là mọi người phải đăng nhập lại. Production và staging dùng khóa khác nhau.
* Khóa riêng của `age` **không** nằm trên VPS hay trong `.env`. Chủ dự án giữ ở hai nơi, ví dụ trình quản lý mật khẩu và một bản ngoại tuyến. Mất khóa này là mọi backup thành vô dụng.

---

## 4. Staging

Staging dùng để thử bản mới trước production, và để thử ghi âm trên điện thoại thật ở T-02, vì trình duyệt chỉ cho ghi âm ở trang HTTPS.

* Chạy trên cùng VPS, có `web`, `api`, `scheduler` riêng. Một Caddy và một `db` phục vụ cả hai môi trường, mỗi bên một database và một tài khoản.
* **Tách riêng:** tên miền phụ, database, tài khoản database và `JWT_SECRET`.
* **Dùng chung ở v0:** ứng dụng Discord và bot. Bot của staging chỉ nhắn được cho người có trong database staging, nên database đó chỉ được có tài khoản thử. Token của bot nằm ở cả hai file `.env`, nên lộ staging thì phải đổi token cho cả production.
* Chỉ dùng dữ liệu giả. Không chép dữ liệu người học thật sang staging. Ngoại lệ duy nhất là buổi diễn tập khôi phục ở mục 6.3, làm xong thì xóa.
* Đặt giới hạn RAM cho các container staging để không làm chậm production. Thiếu RAM thì tắt staging trong 14 ngày thử.

---

## 5. CI/CD

### 5.1. Từ pull request tới production

1. **Pull request:** GitHub Actions chạy lint, `mypy --strict`, và toàn bộ test với [PostgreSQL thật](https://docs.github.com/actions/guides/creating-postgresql-service-containers) (`postgres:17-alpine`), gồm test gọi song song. Dựng một database trống từ migration. Build thử frontend.
2. **Merge vào `main`:** chạy lại test, build hai image (`web` và `api`), gắn tag bằng mã commit, đẩy lên `ghcr.io`.
3. **Staging:** tự deploy image vừa build.
4. **Production:** chủ dự án thử trên staging rồi bấm chạy workflow bằng tay. Dùng đúng image đã qua staging, không build lại.

Mỗi lần deploy làm theo thứ tự sau. Workflow chỉ cho một lần deploy chạy tại một thời điểm.

1. Kéo image mới về VPS.
2. Với production, chạy backup như mục 6.1 một lần trước khi đổi schema.
3. Chạy migration **đúng một lần**, bằng một container riêng (`alembic upgrade head`). Lỗi thì dừng; bản cũ vẫn đang chạy.
4. Khởi động lại `api`, `scheduler`, `web` bằng image mới. `api` có ít nhất 30 giây để làm nốt request đang chấm, vì một lần gọi AI có thể mất tới 15 giây.
5. Kiểm tra sức khỏe: `/api/health` trả 200, đúng mã commit và đọc được database; `scheduler` gửi được tín hiệu đầu tiên.
6. Không đạt trong 2 phút thì tự quay lại image trước.

Khi khởi động lại, app gián đoạn một lúc ngắn. Bản ghi âm đang gửi không mất, vì client giữ lại và gửi lại với cùng `client_attempt_id`.

`/api/health` mô tả ở [04, mục 1](docs/new_docs/04_api_contract_ux_flows.md), làm cùng T-05.

### 5.2. Migration phải chạy được với bản trước

Có hai lúc code cũ chạy trên schema mới: giữa bước 3 và bước 4, và sau khi quay lại bản trước. Migration xóa hoặc đổi tên cột mà code cũ còn dùng sẽ làm hỏng cả hai.

| Muốn | Cách làm |
| --- | --- |
| Thêm cột | Cho phép trống hoặc có giá trị mặc định. Muốn bắt buộc thì để bản sau |
| Xóa cột | Bản này ngừng dùng cột. Bản sau mới xóa |
| Đổi tên cột | Không đổi tại chỗ. Thêm cột mới, chuyển dần qua vài bản, rồi xóa cột cũ |

CI nên có thêm một bước: dựng schema mới rồi chạy bộ test của bản đang ở production.

### 5.3. Quay lại bản trước

1. Đặt `IMAGE_TAG` về mã commit trước và chạy lại `docker compose up -d`.
2. **Không** chạy `alembic downgrade` trên production, vì nó có thể xóa dữ liệu vừa ghi. Schema mới vẫn chạy được với code cũ nhờ mục 5.2.
3. Nếu chính migration làm hỏng dữ liệu thì khôi phục từ bản backup ở bước 2 của mục 5.1. Dữ liệu ghi sau bản đó sẽ mất.

---

## 6. Backup và khôi phục

### 6.1. Backup mỗi 6 giờ

Một cron trên VPS chạy ba bước nối nhau, không ghi file chưa mã hóa xuống đĩa:

1. `pg_dump` ngay trong container `db`, chỉ lấy database production.
2. Mã hóa bằng [`age`](https://github.com/FiloSottile/age) với khóa công khai. VPS không giữ khóa riêng, nên lộ VPS cũng không đọc được các bản backup cũ.
3. Tải lên bucket riêng tư trên R2, **ngoài VPS** (D-08, NFR-10).

* **Báo lỗi đúng:** script dùng `set -o pipefail` và kiểm tra dung lượng file đã tải lên. Thiếu hai việc này thì `pg_dump` hỏng giữa chừng vẫn bị coi là xong. Mọi bước xong mới gửi tín hiệu tới `BACKUP_HEARTBEAT_URL`.
* **Thời hạn:** đặt quy tắc tự xóa sau **6 ngày**, không phải 7. R2 thường xóa [trong vòng 24 giờ sau khi hết hạn](https://developers.cloudflare.com/r2/buckets/object-lifecycles/), nên đặt 6 ngày mới giữ được mức tối đa 7 ngày của D-08. Không bật lưu phiên bản cũ của file. Bản backup trước khi deploy cũng theo quy tắc này.
* **Đây là bản sao duy nhất** ngoài VPS. Không coi snapshot của nhà cung cấp VPS là backup, vì nó nằm cùng nơi với máy.
* **Giới hạn:** sự cố có thể làm mất tới 6 giờ dữ liệu gần nhất. Trước khi mở công khai, cân nhắc lưu WAL liên tục lên R2 (ví dụ bằng WAL-G hoặc pgBackRest) để rút còn vài phút. Litestream chỉ dùng cho SQLite nên không áp dụng được.

### 6.2. Danh sách yêu cầu xóa

Mỗi lần có người xóa tài khoản, `api` ghi `user_id` và thời điểm vào kho backup, trong một thư mục riêng, **trước khi** xóa trong database. Mỗi yêu cầu là một file nhỏ, nên hai worker không ghi đè nhau.

Giữ mỗi yêu cầu 14 ngày, dài hơn bản backup cũ nhất, rồi tự xóa. Khôi phục xong phải xóa lại theo danh sách này, nếu không thì tài khoản đã xóa sẽ quay lại (NFR-07).

### 6.3. Diễn tập khôi phục

Làm trước khi mời người thử (T-21), trước khi mở công khai, và sau mỗi lần đổi phiên bản PostgreSQL. Làm ngay trên VPS để dữ liệu đã giải mã không rời server.

1. Trên production, tạo hai tài khoản thử A và B. Chạy backup, rồi xóa tài khoản A.
2. Dựng một container `postgres:17-alpine` tạm trên VPS, không mở cổng.
3. Tải bản backup mới nhất về, giải mã bằng khóa riêng, rồi chạy `pg_restore --no-owner --no-privileges`. Chỉ đưa khóa riêng lên VPS trong lúc làm, xong thì xóa.
4. So số dòng của `users`, `daily_assignments`, `attempts`, và phiên bản trong `alembic_version`, với lúc backup.
5. Xóa lại theo danh sách yêu cầu xóa. Tài khoản A phải biến mất.
6. Tạm trỏ `api` và `web` của staging vào database này, đăng nhập bằng tài khoản B và mở được nhiệm vụ. **Tắt `scheduler` của staging trước**, để nó không nhắn cho người thật.
7. Ghi lại ngày, thời gian khôi phục và kết quả. Trả staging về database cũ, xóa container và volume tạm.

Khi có sự cố thật: dừng `api` và `scheduler`, khôi phục vào một database trống (VPS hỏng thì dựng VPS mới từ compose và image có sẵn), xóa lại theo danh sách yêu cầu xóa, chạy migration, rồi mới mở lại và trỏ DNS về máy mới.

---

## 7. Theo dõi

Người canh phải nằm ngoài VPS, vì VPS chết thì không tự báo được. Cách làm là gửi tín hiệu đều đặn ra một dịch vụ bên ngoài; mất tín hiệu thì dịch vụ đó báo cho chủ dự án. NFR-11 yêu cầu báo trong 10 phút.

| Canh gì | Ai gửi tín hiệu | Báo khi |
| --- | --- | --- |
| `scheduler` và database | `scheduler`, mỗi phút, chỉ sau khi chạy xong một vòng và đọc được database | 5 phút không có tín hiệu |
| Caddy, HTTPS, `web`, `api` và database | Cron trên VPS gọi trang chủ và `https://<ten-mien>/api/health` mỗi phút; cả hai trả 200 thì gửi tín hiệu | 5 phút không có tín hiệu |
| Backup | Script backup, sau khi tải lên xong | 7 giờ không có tín hiệu |

* Nhận cảnh báo qua **email**, có thể thêm Discord. Chỉ dùng Discord thì Discord lỗi là mất luôn cảnh báo.
* Không nhắn được cho một người học (`reminder_failed`) thì báo chủ dự án ngay qua webhook (D-22), vì người đó không nhận được lời nhắc nào và làm sai lệch M1, M2.
* `/api/health` chỉ đọc thử database, không gọi Gemini, để không tốn tiền và không báo giả khi AI chậm.
* Docker khởi động lại container bị thoát, nhưng không tự khởi động lại container còn chạy mà bị treo. Vì vậy vẫn cần tín hiệu ở trên.

**Xem mỗi ngày trong 14 ngày thử:** chi phí AI và số lần gọi lỗi từ `ai_usage_ledger`, số lượt không chấm được, lời nhắc lệch quá 5 phút (NFR-04), dung lượng đĩa và RAM của VPS, thời gian chấm Speaking buổi tối.

**Log:** giới hạn kích thước log của Docker. Không ghi token, audio hay bản chép lời. Địa chỉ `/auth/callback` có `code` và `state` của Discord trong URL, nên access log của Caddy và `web` phải tắt hoặc bỏ phần query.

---

## 8. Chi phí hằng tháng

Giá xem ngày 1/1/2027, chưa gồm thuế. Phần AI và số người học lấy từ [02, mục 6](docs/new_docs/02_system_architecture.md).

| Khoản | Thử kín (4–6 người) | Beta (20–30 người) | Mở công khai (500 người học đều) | Nguồn |
| --- | --- | --- | --- | --- |
| VPS, gồm cả database | 320.000đ (2 vCPU, 2 GB) | 440.000đ (2 vCPU, 4 GB) | từ 760.000đ (4 vCPU, 8 GB) | [CloudFly](https://cloudfly.vn/en/pricing), Premium, trả từng tháng |
| Gemini | < $1 cho cả đợt | ~$2–3 | ~$55 | 02, mục 6 |
| Kho backup | $0 nếu dưới 10 GB | Như bên | Như bên | [Cloudflare R2](https://developers.cloudflare.com/r2/pricing/) |
| GitHub Actions | $0 nếu trong $12 miễn phí mỗi tháng của repo riêng tư | Như bên | Như bên | [GitHub](https://docs.github.com/en/billing/concepts/product-billing/github-actions) |
| Container Registry | $0, hiện đang miễn phí | Như bên | Như bên | [GitHub](https://docs.github.com/en/billing/concepts/product-billing/github-packages) |
| Báo mất tín hiệu | $0 | $0 | $0 | [Healthchecks.io](https://healthchecks.io/pricing) |
| **Tổng** | **khoảng $12–13** | **khoảng $19–20** | **từ khoảng $84** | Tỷ giá giả định 26.000đ |

* Giá chưa gồm VAT và tên miền. Trả trước dài hạn thì rẻ hơn; chỉ nên mua sau khi S-03 đạt và G1 đạt.
* Cỡ VPS là ước lượng, chưa đo tải.

---

## 9. Checklist

### 9.1. Trước khi mời người thử (T-21)

- [ ] Production có tên miền, database và `JWT_SECRET` riêng với staging. Database staging chỉ có tài khoản thử.
- [ ] Redirect OAuth của Discord trỏ đúng tên miền production. Link mời có giới hạn số lượt và thời hạn; thành viên thường không tạo được link mời.
- [ ] Tài khoản ngoài server bị từ chối đăng nhập.
- [ ] Từ máy khác không kết nối được cổng 5432. Tài khoản staging không đọc được database production.
- [ ] Từ máy khác quét VPS, chỉ thấy cổng 22, 80, 443.
- [ ] Gemini key thuộc project đã bật thanh toán; có cảnh báo ngân sách.
- [ ] Đã deploy một bản và quay lại bản trước thành công.
- [ ] Khóa riêng của `age` có ở hai nơi ngoài VPS, và đã giải mã được một bản backup thật.
- [ ] Đã diễn tập khôi phục theo mục 6.3, có ghi ngày và thời gian.
- [ ] Đã thử cảnh báo: tắt `api`, tắt `scheduler`, ngắt database, tắt cả VPS, và cho backup lỗi một lần. Các cảnh báo của NFR-11 tới trong 10 phút.
- [ ] S-03 đã đo lúc 20:00–22:00 từ VPS này và đạt NFR-03.
- [ ] Chỉ có một `scheduler` production đang chạy. Khởi động lại không gửi trùng lời nhắc.
- [ ] Đi hết luồng vào server → đăng nhập → nhận lời nhắc → học → xóa tài khoản trên một iPhone và một Android.
- [ ] Thông báo quyền riêng tư ghi rõ hai mốc 24 giờ và 7 ngày, và việc gửi giọng nói tới Gemini.
- [ ] Log không có token, audio hay bản chép lời.
- [ ] Cổng G0 đã có kết quả.

### 9.2. Trước khi mở Beta 20–30 người (D-10)

- [ ] Cổng G0 và G1 đạt.
- [ ] VPS đã nâng lên 4 GB RAM hoặc có số đo cho thấy 2 GB vẫn đủ.
- [ ] Lời nhắc gửi cho 30 người cùng giờ không bị Discord giới hạn.

### 9.3. Trước khi mở công khai (D-10)

- [ ] Đợt Beta không còn lỗi chặn người học.
- [ ] Đã quyết định có lưu WAL liên tục hay không; diễn tập khôi phục lại một lần.
- [ ] Đã đo tải trên VPS dự định dùng và chọn lại cỡ máy theo số đo.
- [ ] Có thêm kênh nhắc ngoài Discord: Web Push hoặc email (D-03).
- [ ] Có giới hạn số lần gọi cho đăng ký, đăng nhập và các endpoint tốn tiền AI.
- [ ] Người có chuyên môn pháp lý đã xem phần xử lý giọng nói và quyền riêng tư.
- [ ] Audio bài nghe đến từ nguồn cho phép lưu và phát lại thương mại (D-11).
- [ ] Đã quyết định có chuyển staging sang máy khác và tách ứng dụng Discord riêng cho staging hay không.

---

## 10. Nhật ký thay đổi

**Bản 2 (Jan 1, 2027)**

* Viết lại cho sản phẩm mới theo D-09. Bản trước dành cho app Reading cũ, dùng Vercel, Railway hoặc Render.
* Thêm staging, CI/CD, migration chạy được với bản trước, theo dõi, chi phí có nguồn và checklist.
* Đăng nhập và nhắc học qua Discord (D-03). Backup mã hóa, lưu ngoài VPS, kèm danh sách yêu cầu xóa và cách diễn tập khôi phục (D-08).
* Theo tài liệu 05: VPS CloudFly, PostgreSQL chạy trên VPS thay Supabase, backup mỗi 6 giờ lên R2, thêm swap, chặng Beta và bài đo giờ cao điểm.
* Chủ dự án duyệt D-03, D-08 và D-09. Audio đóng vào image của `api` (D-20); thêm webhook báo chủ dự án (D-22); `api` nhận thêm `APP_ENV` và `IMAGE_TAG`.
* T-05: có compose cho máy dev và CI chạy test. Bước build thử frontend thêm vào CI khi có `web/`.
