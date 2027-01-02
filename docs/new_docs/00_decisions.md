# 00. Bảng quyết định chung

Jan 1, 2027 · @Khang Hoang

Bộ tài liệu: **00 Quyết định** (file này) · [01 Product](01_product_spec.md) · [02 Architecture](02_system_architecture.md) · [03 Content](03_content_pedagogy_spec.md) · [04 API & UX](04_api_contract_ux_flows.md) · [Triển khai](../../DEPLOYMENT_PLAN.md)

File này ghi những quyết định ảnh hưởng tới nhiều tài liệu. Khi một tài liệu khác nói khác file này thì file này đúng, và tài liệu kia phải sửa.

| ID | Quyết định | Trạng thái | Chi tiết ở |
| --- | --- | --- | --- |
| D-01 | PostgreSQL ngay từ v0, không dùng SQLite | Đã chốt | 02 |
| D-02 | Mỗi tiến trình một việc: `web`, `api`, `scheduler` | Đã chốt | 02 |
| D-03 | Dùng Discord thay Telegram để mời, đăng nhập và nhắc học | Đã chốt | 01, 02, 04 |
| D-04 | JWT sống 30 ngày, không có refresh token ở v0 | Đã chốt | 02, 04 |
| D-05 | Ôn từ bằng trắc nghiệm 4 lựa chọn | Đã chốt | 03, 04 |
| D-06 | Chấm nghe chép theo từ, có dung sai | Đã chốt | 03, 04 |
| D-07 | `words_hit` nhận cụm từ và mọi loại dấu câu | Đã chốt | 02, 03 |
| D-08 | Xóa dữ liệu trong 24 giờ; backup hết hạn sau 7 ngày | Đã chốt | 01, 02 |
| D-09 | Production: một VPS CloudFly chạy Docker Compose, gồm cả PostgreSQL; backup lên Cloudflare R2 | Đã chốt | 01, 02, Triển khai |
| D-10 | Thử kín, rồi Beta 20–30 người, rồi mới mở đăng ký công khai | Đã chốt | 01 |
| D-11 | Audio bài nghe tạo bằng Kokoro; bản trả phí (v1) dùng giọng Gemini; không dùng `edge-tts` | Đã chốt | 01, 03 |
| D-12 | Không bao giờ giao nhiệm vụ rỗng | Đã chốt | 01, 02, 04 |
| D-13 | Hệ thống giao bài trễ thì người học không bị tính lỡ | Đã chốt | 02 |
| D-14 | Nghe chép: nghe cả bài, rồi nghe lại từng câu để chép | Đã chốt | 03, 04 |
| D-15 | Cách cộng điểm kỹ năng để chọn bài bổ sung | Đã chốt | 02, 03 |
| D-16 | App mặc định tiếng Anh, có chế độ tiếng Việt | Đã chốt | 01, 02, 03, 04 |
| D-17 | Từ ôn đến hạn tính theo ngày, không theo giờ | Đã chốt | 02 |
| D-18 | Khung repo và công cụ | Đã chốt | 02 |
| D-19 | Định nghĩa "bắt đầu" và danh sách event | Đã chốt | 01, 02, 04 |
| D-20 | Audio bài nghe phát ở đường dẫn không cần JWT | Đã chốt | 02, 04, Triển khai |
| D-21 | Câu trả lời gõ cũng gửi cho Gemini, và phải nói rõ | Đã chốt | 01, 02, 04 |
| D-22 | Báo chủ dự án qua webhook của một kênh Discord riêng | Đã chốt | 02, 04, Triển khai |
| D-23 | Bài bổ sung ghi đúng loại bài, không có loại `extra` | Đã chốt | 02, 03 |
| D-24 | Một backend và một bộ API chung cho web và mobile | Đã chốt | 02 |
| D-25 | Backend chỉ dùng Python, không tách service Rust | Đã chốt | 02 |

---

## D-01. PostgreSQL từ v0

* **Lý do:** app hướng tới người dùng thật. Chuyển database khi đã có dữ liệu thật rủi ro hơn làm ngay từ đầu.
* **Production:** container `postgres:17-alpine` trên chính VPS CloudFly (D-09). Dữ liệu nằm trong volume riêng. Chỉ `api`, `scheduler` và các lệnh chạy một lần (migration, backup) kết nối.
* **Dev và test:** container `postgres:17-alpine`, chạy bằng kiri trên máy dev.
* **Truy cập:** SQLAlchemy 2.0 (D-18). Mọi thay đổi schema đi qua Alembic.
* **Bảo mật:** không mở cổng 5432 ra ngoài VPS. App dùng tài khoản database riêng, không dùng tài khoản quản trị.
* **Kiểu thời gian:** `timestamptz` cho thời điểm, `date` cho `local_date`.
* **Ghi đồng thời:**
  * Tạo nhiệm vụ bằng `INSERT ... ON CONFLICT DO NOTHING` rồi đọc lại.
  * `complete` và `close_day` khóa dòng `learner_states` của người học (`SELECT ... FOR UPDATE`) trong cùng transaction.
  * Không gọi Gemini khi đang giữ transaction.
  * Test gọi song song phải chạy trên Postgres thật.
* **Tự quản trị:** chủ dự án tự lo backup, cập nhật bản vá và dung lượng đĩa. Đổi lại, database nằm cạnh `api` nên không tốn thời gian đi mạng quốc tế.

## D-02. Các tiến trình

* `web` (Next.js), `api` (FastAPI), `scheduler` (Python, **đúng một** tiến trình), cộng `db` (PostgreSQL) và Caddy. Máy dev chỉ cần `db` chạy trong container.
* `scheduler` giao bài, gửi nhắc qua Discord và chốt ngày. Nó chỉ gọi REST API của Discord, không cần giữ kết nối Gateway. `api` có thể tăng số worker mà không nhắc trùng.
* `daily_assignments` có `sent_at` (nhắc lần đầu) và `reminded_at` (nhắc lại). Trước khi gửi, scheduler giành quyền bằng `UPDATE ... WHERE sent_at IS NULL`.

## D-03. Discord: mời, đăng nhập và nhắc học

**Mời.** Chủ dự án tạo link mời vào server Discord, có giới hạn số lượt và thời hạn. Ở v0, ai là thành viên server thì được dùng app, nên phải tắt quyền tạo link mời của thành viên thường.

**Đăng nhập.** Không có link đăng nhập dùng một lần, nên bỏ bảng `login_tokens`.

1. Người học bấm "Đăng nhập bằng Discord". `GET /auth/discord/start` tạo `state`, lưu vào cookie HttpOnly rồi chuyển sang Discord (OAuth2 authorization code, scope `identify guilds.members.read`).
2. Discord trả về trang `/auth/callback` của web app kèm `code` và `state`.
3. Web gọi `POST /auth/exchange` với `code` và `state`. Server đối chiếu `state` với cookie, đổi `code` lấy token Discord, đọc ID người dùng và kiểm tra họ có trong server không.
4. Đúng thì tạo hoặc tìm `users` theo `discord_user_id` rồi trả JWT của app. Chưa vào server thì trả 403 `NOT_A_MEMBER`; app bảo liên hệ người đã mời. **Không** trả link mời, để người lạ tình cờ thấy địa chỉ app không tự vào được đợt thử kín.
5. Token của Discord bỏ ngay sau bước 3, không lưu.

**Nhắc học.** Bot nhắn riêng cho từng người, kèm link thường mở thẳng nhiệm vụ. Link không chứa token.

* Ở màn hình cài đặt ban đầu, người học bấm "Gửi thử lời nhắc". Bot mở cuộc trò chuyện riêng một lần và lưu `discord_dm_channel_id`; các lần sau gửi vào đó. Discord khuyến cáo tin nhắn riêng nên bắt đầu từ thao tác của người dùng.
* Không gửi được (mã lỗi 50007 do người học tắt tin nhắn riêng, hoặc 50278 do đã rời server): ghi `dm_failed_at` và event `reminder_failed`, hiện hướng dẫn bật lại trong app, báo cho chủ dự án. Người không nhận được lời nhắc làm sai lệch M1 và M2.
* **Không** nhắc tên ai bị lỡ ngày, không đăng streak hay kết quả của ai lên kênh chung.
* Discord cảnh báo bot mở quá nhiều cuộc trò chuyện riêng có thể bị giới hạn hoặc chặn. Với 3–5 người thì ổn; trước khi mở công khai phải có thêm Web Push hoặc email (v1).

**Server Discord** còn dùng làm nơi thông báo, hỗ trợ và góp ý. Ba kênh là đủ cho v0.

**Phải thử ở T-02:** mở link từ app Discord trên iPhone và Android có vào được trình duyệt, đăng nhập và ghi âm được không. Xem kỹ cookie `state` có còn không khi Discord mở trình duyệt khác giữa chừng.

Nếu Q-02 (người thử không dùng Discord) xảy ra, thay bằng email ở cả bước mời, đăng nhập và nhắc.

Nguồn: [OAuth2](https://docs.discord.com/developers/topics/oauth2), [Create DM](https://docs.discord.com/developers/resources/user#create-dm), [mã lỗi](https://docs.discord.com/developers/topics/opcodes-and-status-codes).

## D-04. JWT

* Sống 30 ngày, đủ cho phép thử 14 ngày. Không có refresh token ở v0.
* Hết hạn thì trả 401 `TOKEN_INVALID`; client hiện nút "Đăng nhập lại bằng Discord".
* `api` kiểm tra người dùng còn tồn tại ở mỗi request, nên xóa tài khoản là mất quyền ngay.
* Rời server Discord không làm mất phiên đang dùng, nhưng không đăng nhập lại được.

## D-05. Ôn từ

* Mỗi thẻ hỏi nghĩa của một từ, có 4 lựa chọn. Ba lựa chọn sai lấy từ nghĩa của các từ khác trong gói, không trùng nghĩa với đáp án. Nghĩa hiện theo ngôn ngữ giao diện (D-16).
* Server tạo lựa chọn một lần và lưu trong `steps_json`, nên mở lại, đổi máy hay đổi ngôn ngữ vẫn cùng lựa chọn, cùng thứ tự.
* Client gửi lại `option_id` của lựa chọn. Server so với đáp án đã lưu.
* FSRS: đúng là `Good`, sai là `Again`.
* Từ mới: "Đã biết" tạo thẻ với `Easy`, còn lại là `Good`.

## D-06. Chấm nghe chép

* Chuẩn hóa hai câu bằng `tokenize` ở D-07, nên không xét hoa thường và dấu câu.
* Một câu **đúng** khi cả hai điều kiện đạt:
  1. Khoảng cách sửa theo từ không quá 1, hoặc không quá 2 nếu câu dài hơn 15 từ.
  2. Từ mục tiêu có trong câu gốc phải được chép đúng.
* Luôn hiện câu gốc và đánh dấu từ sai. Kết quả không ảnh hưởng streak.

## D-07. Đếm từ mục tiêu

Bản cũ bỏ sót cụm từ ("heat island"), từ trong ngoặc cong, từ dính gạch ngang và dấu ba chấm. Bản thay thế dưới đây đã qua `mypy --strict` và các ca thử trên.

```python
import re
from collections.abc import Iterable, Mapping


def tokenize(text: str) -> list[str]:
    """Chữ thường; mọi ký tự ngoài chữ, số và dấu nháy đơn đều là chỗ ngắt từ."""
    text = text.lower().replace("\u2019", "'")
    words = (t.strip("'") for t in re.findall(r"[^\W_]+(?:'[^\W_]+)*", text))
    return [w.removesuffix("'s") for w in words if w]


def words_hit(transcript: str, forms: Mapping[str, Iterable[str]]) -> set[str]:
    """Đếm từ mục tiêu bằng code, không hỏi LLM. Nhận cả cụm nhiều từ."""
    tokens = tokenize(transcript)

    def said(form: str) -> bool:
        want = tokenize(form)
        n = len(want)
        return n > 0 and any(tokens[i:i + n] == want for i in range(len(tokens) - n + 1))

    return {word for word, accepted in forms.items() if any(said(f) for f in accepted)}
```

## D-08. Xóa dữ liệu cá nhân

* Dữ liệu trong database đang chạy bị xóa trong 24 giờ.
* Bản sao trong backup tự hết hạn sau tối đa 7 ngày, không được khôi phục riêng lẻ. Thông báo quyền riêng tư phải ghi rõ điều này.
* `pg_dump` chạy **mỗi 6 giờ**, được mã hóa rồi đẩy lên Cloudflare R2, ngoài VPS, chỉ chủ dự án đọc được, và cũng chỉ giữ 7 ngày. Database và app chung một máy, nên đây là bản sao duy nhất khi VPS hỏng.
* Danh sách yêu cầu xóa (chỉ gồm ID và thời điểm) lưu **ngoài database**, cạnh backup, giữ 14 ngày rồi tự xóa. Khi khôi phục, phải xóa lại theo danh sách này trước khi mở app.

## D-09. Production

* Một VPS CloudFly tại Việt Nam chạy Docker Compose: Caddy, `web`, `api`, `scheduler`, `db`. Caddy lo HTTPS, chuyển `/api` tới `api` và phần còn lại tới `web`, nên chung một tên miền và không cần CORS.
* **Xóa VPS là xóa luôn database.** CloudFly trả theo giờ, nhưng theo [một bài cũ của họ](https://cloudfly.vn/blog/bang-gia-thue-vps-theo-gio-cuc-re) thì chỉ khi xóa máy mới ngừng tính tiền; cần hỏi lại trước khi dựa vào việc tắt máy. Trước khi xóa phải có backup mới và đã khôi phục thử.
* **Mạng quốc tế:** Gemini và Discord ở nước ngoài, nên phải đo S-03 lúc 20:00–22:00. Nếu hay quá hạn, chuyển nguyên bộ compose và database sang VPS ở Singapore.
* GitHub Actions chạy test với Postgres thật rồi build image. Máy dev không phải build image production.
* Staging chạy chung VPS, có tên miền phụ và database riêng, có HTTPS nên dùng để thử ghi âm trên điện thoại (T-02).
* Máy dev dùng kiri (`kiri compose ...`); server dùng Docker. Cùng một image chạy được ở cả hai nơi.

## D-10. Thứ tự mở cho người dùng thật

1. **Thử kín:** 3–5 người, 14 ngày, qua cổng G0 và G1.
2. **Beta:** 20–30 người, vẫn bằng link mời Discord, chỉ khi G1 đạt. Mục đích là thử tải, lời nhắc và chi phí AI với người lạ.
3. **Công khai:** mở đăng ký ở v1.

Lý do: chất lượng chấm Speaking với giọng người Việt chưa được đo.

## D-11. Audio bài nghe

* **v0 và bản miễn phí:** dùng [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M). Model và giọng theo Apache 2.0, chạy trên máy của người soạn nên không tốn phí theo lượt. Có giọng Anh và Mỹ, không có giọng Úc.
* **Nhiều giọng:** mỗi bài nghe trong gói dùng một giọng khác nhau. Giọng chọn lúc soạn gói, app không cần tính năng chọn giọng.
* **Chỉ tạo file sẵn:** Kokoro chạy lúc soạn gói, không đóng vào image. Nhờ vậy `espeak-ng` (GPL 3.0), thư viện mà Kokoro cần, không đi kèm app.
* **Bản trả phí (v1):** dùng giọng Gemini, đa dạng hơn: nhiều độ tuổi, có giọng Úc. Việc còn phải làm rõ trước khi xây nằm ở Q-09 của [01, mục 12](01_product_spec.md).
* **Không dùng `edge-tts`:** chưa tìm thấy điều khoản nào của Microsoft cho phép phát lại thương mại.

## D-12. Không giao nhiệm vụ rỗng

* Người đăng ký rồi lỡ ngay hai ngày đầu chưa học từ nào, nên Nhiệm vụ Tái đồng bộ không có gì để ôn. Khi đó giao nhiệm vụ bình thường đang chờ trong chu kỳ. `choose_slot` nhận thêm `has_cards` để biết điều này.
* Ngày Tái đồng bộ và ngày chỉ ôn từ luôn lấy đủ 3 thẻ: thẻ đến hạn trước, thiếu thì lấy thẻ sắp đến hạn nhất. Ít hơn 3 thẻ thì lấy hết. Các ngày khác chỉ lấy thẻ đến hạn.

## D-13. Giao bài trễ

* Scheduler ngừng rồi chạy lại muộn hơn `send_time` quá 3 giờ thì **không giao** bài của ngày đó nữa. Ngày không có nhiệm vụ thì không trừ Lá chắn.
* Người học tự mở app trong ngày đó vẫn nhận nhiệm vụ như thường.

## D-14. Nghe chép từng câu

* Audio dài 60–90 giây nhưng chỉ chép 3 câu, nên mỗi bài ghi rõ ba câu đó nằm ở giây nào (`sentence_at`).
* Người học nghe cả bài một lần, rồi bấm nghe lại từng câu để chép. Không giới hạn số lần nghe lại.
* **Phương án dự phòng:** nếu T-03 đo trên điện thoại mà ngày Listening quá 10 phút, đổi sang điền khuyết: hiện sẵn câu, chỉ để trống từ mục tiêu và vài từ quanh nó.

## D-15. Điểm kỹ năng

`pick_extra` cần biết người học yếu Listening hay Speaking. Cộng vào `skill_results` như sau, mỗi bài chỉ tính lần nộp đầu:

| Kỹ năng | Tổng số | Số đúng |
| --- | --- | --- |
| `listening` | Mỗi câu nghe chép, mỗi câu Kiểm tra có audio | Câu đúng |
| `speaking` | Mỗi lượt AI chấm được | Lượt đạt |
| `vocab` | Mỗi thẻ ôn từ | Thẻ đúng |

Câu Kiểm tra không có audio không cộng vào đâu. Lượt AI không chấm được cũng không tính.

## D-16. Ngôn ngữ

**Nguyên tắc:** mọi thứ trên app là tiếng Anh. Người học bật được chế độ tiếng Việt cho dễ tiếp cận.

| Phần | Chế độ tiếng Anh (mặc định) | Chế độ tiếng Việt |
| --- | --- | --- |
| Bài đọc, audio, đề Speaking, từ mục tiêu, câu gốc | Tiếng Anh | **Vẫn là tiếng Anh** |
| Lời đáp của nhân vật | Tiếng Anh | Tiếng Anh, kèm bản dịch |
| Nút, lời thoại, thông báo lỗi | Tiếng Anh | Tiếng Việt |
| Nghĩa của từ, gợi ý, lời giải thích | Tiếng Anh đơn giản | Tiếng Việt |
| Góp ý của AI, lời nhắc trên Discord | Tiếng Anh | Tiếng Việt |

* `users.ui_lang` là `en` (mặc định) hoặc `vi`. Nó độc lập với giọng *Hệ thống* / *Tối giản* (`ui_mode`), nên có 4 bộ lời thoại.
* Nút đổi ngôn ngữ có ở màn hình đăng nhập, cài đặt ban đầu và phần cài đặt. Đổi lúc nào cũng được, không mất bài đang làm.
* Trước khi đăng nhập, client nhớ lựa chọn trên máy và gửi qua header `Accept-Language`.
* **Học liệu** có đủ hai bản cho mọi trường đổi theo ngôn ngữ (`..._en` và `..._vi`). Thiếu một bản thì không được duyệt.
* **API** trả sẵn nội dung theo `ui_lang`, tên trường không có đuôi ngôn ngữ (`meaning`, `hint`, `explanation`).
* **Góp ý của AI** viết theo `ui_lang` lúc nộp. Đổi ngôn ngữ sau đó không dịch lại góp ý cũ.
* **Màn hình xin đồng ý ghi âm, quyền riêng tư và xóa tài khoản** phải có nút đổi ngôn ngữ ngay trên đầu, vì đồng ý chỉ có giá trị khi người học hiểu mình đồng ý điều gì.

## D-17. Từ ôn đến hạn tính theo ngày

* **Vấn đề:** `fsrs` đặt hạn theo giờ. Học lúc 20:20 thì hai ngày sau thẻ mới đến hạn lúc 20:20, trong khi nhiệm vụ được tạo lúc 20:00. So theo giờ thì thẻ bị bỏ sót và trễ thêm một ngày.
* **Quy tắc:** thẻ đến hạn khi ngày của `due_at`, đổi sang `tz` của người học, không muộn hơn `local_date` của nhiệm vụ. Lấy thẻ có `due_at` sớm nhất trước, bằng nhau thì theo `lemma`.
* Tạo `Scheduler` với `enable_fuzzing=False`. Mặc định của thư viện là bật, làm khoảng ôn lệch ngẫu nhiên và test không ổn định.

## D-18. Khung repo và công cụ

* **Công cụ:** Python 3.12, SQLAlchemy 2.0 (không dùng SQLModel), `uv` để quản lý thư viện, `ruff` để lint và định dạng.
* **Truy cập database:** SQLAlchemy chạy đồng bộ, endpoint viết bằng `def` thường. Đơn giản hơn bản async và đủ cho quy mô v0; đo lại trước Beta.
* **Thư mục:**

| Thư mục | Nội dung |
| --- | --- |
| `backend/` | Một gói Python gồm lõi nghiệp vụ, `api`, `scheduler` và CLI `packs`; migration Alembic; test |
| `web/` | Next.js. File dịch ở `web/messages/` |
| `packs/<pack_id>/` | `pack.json`, audio của gói đó, và `audio.json` ghi lời đọc cùng giọng đã dùng |
| `packs/make_audio.py` | Tạo audio từ `audio.json` bằng Kokoro, chạy trên máy người soạn (D-11) |
| `packs/make_trial.py`, `packs/trial/` | Dựng trang làm thử gói trước khi duyệt (03, mục 6). Không thuộc app |
| `deploy/` | File compose, `Caddyfile`, script backup |

## D-19. "Bắt đầu" và event

* **`started_at`** là lần đầu `GET /daily/today` trả nhiệm vụ đó cho người học. `scheduler` tạo nhiệm vụ thì chưa tính là bắt đầu.
* **M3** của một nhiệm vụ là `done_at` trừ `started_at`, chỉ tính nhiệm vụ đã xong. Người học bỏ dở rồi quay lại thì khoảng nghỉ vẫn nằm trong số này; dùng trung vị nên vài ca như vậy ít làm lệch kết quả.
* **Nhắc lần hai** xét việc **chưa nộp bước nào**, không xét `started_at`. Nếu không, người chỉ mở app rồi thoát sẽ mất lời nhắc.
* **M4** chỉ so các ngày có `slot` là `speaking` và `listening`, không tính ngày bổ sung.
* Danh sách event ở [02, mục 3.3](02_system_architecture.md). Muốn thêm loại mới thì sửa danh sách đó trước.

## D-20. Audio bài nghe

* **Vấn đề:** thẻ `<audio>` không gửi được header `Authorization`, trong khi mọi endpoint ở `/api/v1` cần JWT.
* `api` phát audio ở `GET /api/audio/{pack_id}/{file}`, nằm ngoài `/api/v1` và không cần JWT. Ai có link thì nghe được; chấp nhận được vì đó là học liệu, không phải dữ liệu cá nhân.
* Phải trả được từng đoạn của file (HTTP Range), để nghe lại từng câu và để chạy trên Safari.
* Chỉ phát file thuộc gói đã duyệt. Tên file tra từ database, không ghép thẳng đường dẫn từ URL.
* Audio nằm trong Git cạnh `pack.json` và được đóng vào image của `api`, nên luôn khớp với gói và không phải chép tay lên VPS. Khi số gói làm image quá lớn thì chuyển sang R2 (v1).

## D-21. Câu trả lời gõ

* Chấm như câu trả lời nói, chỉ bỏ phần audio. Bản chép lời là **đúng chữ người học gõ**, không lấy lại từ LLM.
* Chữ gõ cũng được gửi tới Google Gemini, kể cả khi người học đã từ chối ghi âm. Vì vậy ngay dưới ô gõ phải có một dòng nói rõ điều này, và thông báo quyền riêng tư cũng phải ghi.
* `voice_consent_at` chỉ áp dụng cho giọng nói. Có cần xin đồng ý riêng cho chữ gõ hay không thì hỏi người có chuyên môn trước khi mở công khai.

## D-22. Báo chủ dự án

* Dùng webhook của một kênh Discord **chỉ chủ dự án thấy**, tách khỏi ba kênh chung. Địa chỉ nằm trong biến `OWNER_ALERT_WEBHOOK_URL`.
* Báo hai việc: không nhắn được cho một người học (`reminder_failed`), và có người học hết gói (`packs_exhausted`).
* Nội dung chỉ gồm tên hiển thị và lý do. Không có streak, ngày lỡ hay kết quả.
* Gửi ngoài transaction. Gửi lỗi thì ghi log, không làm hỏng việc đang chạy; event trong database vẫn còn để tra.
* Cảnh báo khi hệ thống ngừng (NFR-11) vẫn đi qua dịch vụ bên ngoài, không qua webhook này.

## D-23. Bài bổ sung

* Hai bài bổ sung ghi `kind` là `listening` và `speaking` như bài thường, với `cycle_pos` bằng 6. Không có `kind` là `extra`.
* `slot` của nhiệm vụ vẫn là `extra`. Bài do `pick_extra` chọn được lưu trong `steps_json` lúc tạo nhiệm vụ, nên mở lại không đổi bài.

## D-24. Một backend chung cho web và mobile

* Web và mobile dùng chung `api`, database và các endpoint ở `/api/v1`. Không tạo endpoint riêng cho một loại thiết bị, kiểu `/mobile/...`.
* **Lý do:** nhiệm vụ, streak, Lá chắn, lịch ôn và chấm điểm không phụ thuộc thiết bị. Tách ra thì một luật phải sửa ở hai nơi. Người học đổi từ điện thoại sang máy tính cũng phải thấy cùng một trạng thái. Hiện mới có một client là PWA.
* **Khác biệt giữa thiết bị** (bố cục, ghi âm, lưu tạm khi mất mạng) do frontend xử lý. API trả dữ liệu, không trả thứ gắn với giao diện web.
* **Khi làm app gốc** thì thêm vào backend này, không dựng backend mới:
  * Đăng nhập Discord quay lại app bằng deep link, vì luồng ở D-03 dựa vào cookie `state` của trình duyệt.
  * Push qua FCM và APNs, bên cạnh tin nhắn Discord.
  * CORS cho origin của app, nếu dùng Capacitor.
  * Giữ `/api/v1` tương thích lâu hơn, vì người dùng có thể chưa cập nhật app.
* **Xét lại khi** một màn hình phải gọi quá nhiều API, hoặc nhận quá nhiều dữ liệu thừa, vì web và mobile cần khác nhau. Khi đó thêm một lớp mỏng cho từng client (Backend for Frontend) chỉ để gom và định dạng dữ liệu. Lõi nghiệp vụ và database vẫn dùng chung.

## D-25. Không tách service Rust

* Giữ một codebase Python chạy thành nhiều tiến trình (D-02). Không quay lại cách của app cũ, trong đó Rust đứng trước nhận request còn Python giữ phần AI.
* **Lý do:**
  * Phần chậm nhất khi chấm Speaking là chờ Gemini, và Rust không rút ngắn được phần này.
  * Server không chạy model nào. `ffmpeg` đã là tiến trình riêng, còn Kokoro chạy trên máy người soạn (D-11).
  * Ước tính với 2.000 người học dồn vào một giờ: trung bình khoảng 8 lượt chấm cùng lúc, nếu mỗi lượt mất 8 giây. Chưa đo tải thật.
  * Nộp bài, chuyển bước và cộng streak phải nằm trong một transaction. Hai service cùng ghi database thì khó giữ điều này.
  * Lõi nghiệp vụ, `fsrs` và test đều đang ở Python.
* **Xét lại khi** số đo cho thấy Speaking vượt NFR-03, hoặc `ffmpeg` làm chậm các API khác. Bước đầu là thêm tiến trình `ai-worker` bằng Python, dùng chung image. Chỉ tính tới Rust khi chính Python là chỗ nghẽn.

---

## Nhật ký

* **Jan 1, 2027:** tạo file, tách các quyết định chung khỏi 01–04.
* **Jan 1, 2027:** đổi Telegram sang Discord (D-02, D-03, D-04); bỏ link đăng nhập dùng một lần. Thêm nơi lưu backup và danh sách xóa (D-08).
* **Jan 1, 2027:** thêm D-12 đến D-15 sau khi kiểm tra chéo 01–04. `NOT_A_MEMBER` không trả link mời nữa (D-03); danh sách xóa giữ 14 ngày (D-08).
* **Jan 1, 2027:** chốt CloudFly, PostgreSQL tự chạy trên VPS và backup lên R2, thay cho Supabase (D-01, D-08, D-09). Thêm chặng Beta (D-10) và phương án điền khuyết (D-14).
* **Jan 1, 2027:** thêm D-16 (app mặc định tiếng Anh, có chế độ tiếng Việt). Ôn từ gửi `option_id` thay cho chuỗi (D-05).
* **Jan 1, 2027:** chủ dự án duyệt D-02 đến D-16 như đề xuất. Thêm D-17 đến D-23 để vá các chỗ tài liệu chưa nói rõ; D-17 và phần công cụ của D-18 đã chốt, còn lại là Đề xuất.
* **Jan 1, 2027:** chủ dự án duyệt nốt D-18 đến D-23. Không còn mục D nào là Đề xuất.
* **Jan 1, 2027:** chủ dự án chốt Kokoro cho audio bài nghe, bản trả phí dùng giọng Gemini (D-11). Thêm `audio.json`, `packs/make_audio.py` và trang làm thử vào khung repo (D-18).
* **Jan 2, 2027:** thêm D-24 (một backend chung cho web và mobile) và D-25 (không tách service Rust). Chủ dự án đã duyệt cả hai. Không còn mục D nào là Đề xuất.
