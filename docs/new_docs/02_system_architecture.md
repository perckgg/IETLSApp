# 02. System Architecture — Web/PWA, Lõi nghiệp vụ & AI theo lượt

Dec 31, 2026 · @Khang Hoang · Cập nhật Jan 1, 2027 (bản 3)

Bộ tài liệu: [00 Quyết định](00_decisions.md) · [01 Product](01_product_spec.md) · **02 Architecture** (file này) · [03 Content](03_content_pedagogy_spec.md) · [04 API & UX](04_api_contract_ux_flows.md) · [Triển khai](../../DEPLOYMENT_PLAN.md)

Mã D-xx trỏ tới [00 Quyết định](00_decisions.md). D-01 đến D-25 đều **Đã chốt**.

## 1. Tổng quan kiến trúc

**Một Backend API duy nhất** phục vụ Web App (Mobile-first / PWA). Sau này có thể thêm app gốc (Capacitor / React Native) mà không viết lại lõi nghiệp vụ: app gốc dùng chung backend và bộ API này (D-24). Backend chỉ dùng Python, không tách service Rust (D-25).

```text
[Trình duyệt mobile / desktop]
      | HTTPS
      v
   [Caddy] --- /api/* ---> [api: FastAPI] -------> [Gemini API, paid tier]
      |                       |      |
      |                       |      +--> [Discord: đăng nhập, gửi thử lời nhắc]
      |                       |      +--> [Audio bài nghe: có sẵn trong image]
      |                       v
      |              [db: PostgreSQL] -- pg_dump mã hóa --> [Cloudflare R2]
      |                       ^
      |                       |
      |              [scheduler: Python] --------> [Discord: nhắn riêng lời nhắc]
      |
      +--- còn lại ---> [web: Next.js]

Trên VPS CloudFly, chạy bằng Docker Compose: Caddy, web, api, scheduler, db
Dịch vụ bên ngoài: Gemini, Discord, Cloudflare R2 (backup)

v1 thêm: Object Storage (R2/S3) · Web Push · Cổng thanh toán
```

| Tiến trình (D-02) | Việc | Số lượng |
| --- | --- | --- |
| `caddy` | HTTPS; chuyển `/api` tới `api`, phần còn lại tới `web` | 1 |
| `web` | Giao diện Next.js. Không nối database | 1 |
| `api` | HTTP API, đăng nhập bằng Discord, chấm Speaking, xuất và xóa dữ liệu | Nhiều worker được |
| `scheduler` | Giao bài, nhắc qua Discord, chốt ngày | **Đúng một** |
| `db` | PostgreSQL 17, dữ liệu nằm trong volume riêng. Không mở cổng ra ngoài | 1 |

`api` và `scheduler` dùng chung một image và chung lõi nghiệp vụ. Hai bên không gọi nhau, chỉ gặp nhau ở database. Cả hai chỉ gọi REST API của Discord, không giữ kết nối Gateway, nên bot không đọc tin nhắn của ai.

### Nguyên tắc kiến trúc

* **Lõi nghiệp vụ thuần:** chọn nhiệm vụ, Lá chắn, đếm từ và lịch FSRS là hàm thuần Python, tách khỏi HTTP và database, test bằng đồng hồ giả.
* **Luật quyết định, LLM góp ý:** LLM không chọn nhiệm vụ, không quyết định streak, không đếm từ mục tiêu.
* **Không lưu file ghi âm:** backend xử lý trong bộ nhớ rồi bỏ. Chỉ lưu thời lượng, bản chép lời và kết quả.
* **Server là nguồn sự thật:** client chỉ gửi ID và câu trả lời. Từ mục tiêu, điều kiện đạt và thời lượng do server tự tra hoặc tự đo.
* **Database phân xử khi tranh chấp:** khi nhiều worker hoặc hai tiến trình cùng làm một việc, ràng buộc và khóa của PostgreSQL chọn ra một bên. Không dựa vào biến trong bộ nhớ.

---

## 2. Tech Stack

| Thành phần | v0 | v1 | Lý do |
| --- | --- | --- | --- |
| **Frontend** | React / Next.js + Tailwind CSS + PWA | Giữ nguyên | Một codebase, cài được ra màn hình chính |
| **Backend** | Python 3.12 với FastAPI; `uv`, `ruff` (D-18) | Giữ nguyên | Dùng trực tiếp lõi Python và thư viện `fsrs` |
| **Database** | PostgreSQL 17 tự chạy trên VPS, qua SQLAlchemy 2.0 (D-18). Đổi schema bằng Alembic | Giữ nguyên | Không phải chuyển database khi đã có dữ liệu thật (D-01) |
| **Lịch ôn từ** | `fsrs` 6.3.5 (`learning_steps=()`, `relearning_steps=()`, `enable_fuzzing=False`) | Giữ nguyên | Khoảng ôn ngắn nhất là một ngày, khớp nhịp hằng ngày. Hạn ôn so theo ngày (D-17) |
| **AI Gateway** | Gemini Flash-Lite, nhận audio trực tiếp | Chọn lại theo kết quả G0 | Không cần STT riêng, giá thấp |
| **Xử lý audio** | `ffmpeg`, chạy trong bộ nhớ | Giữ nguyên | Đưa mọi định dạng trình duyệt về FLAC mono 16 kHz |
| **Audio bài nghe** | File trong image của `api` (D-20) | Cloudflare R2 hoặc S3 | Vài người thử chưa cần object storage |
| **Đăng nhập** | Discord OAuth2, app tự cấp JWT | Thêm đăng ký công khai | Người thử đã ở trong server Discord (D-03) |
| **Nhắc học** | Bot Discord nhắn riêng | Thêm Web Push, email | Xem ghi chú dưới |
| **Nơi chạy** | Một VPS CloudFly, Docker Compose, Caddy | Giữ nguyên | Chung một tên miền nên không cần CORS (D-09) |

**Máy dev và test:** database là container `postgres:17-alpine`, chạy bằng kiri (`kiri compose ...`). Kiri dùng chung image và file compose với Docker trên server. Test không thay PostgreSQL bằng database khác hay mock, vì khóa và `ON CONFLICT` chỉ kiểm được trên bản thật.

**Vì sao v0 không dùng Web Push:** trên iPhone, push chỉ chạy khi web app đã được thêm vào màn hình chính, không chạy trong Safari ([Apple Developer Forums](https://developer.apple.com/forums/thread/732594)). Người chưa cài sẽ không nhận lời nhắc nào, làm sai lệch M1 và M2. Tin nhắn riêng trên Discord không cần cài web app. Nhưng người học có thể tắt tin nhắn riêng, nên lúc cài đặt ban đầu phải gửi thử một lời nhắc (D-03).

---

## 3. Data Model

### 3.1. v0

| Bảng | Trường chính | Ghi chú |
| --- | --- | --- |
| `users` | `id`, `display_name`, `discord_user_id`, `discord_dm_channel_id`, `dm_failed_at`, `tz`, `send_time`, `anchor_habit`, `ui_mode`, `ui_lang`, `registered_on`, `voice_consent_at`, `paused_from`, `paused_until` | `ui_mode`: `system` / `minimal`. `ui_lang`: `en` (mặc định) / `vi` (D-16). `discord_user_id` UNIQUE. `discord_dm_channel_id` trống cho tới lần gửi thử lời nhắc đầu tiên. `dm_failed_at`: lần gần nhất không nhắn được. `registered_on` là ngày xong cài đặt ban đầu |
| `learner_states` | `user_id`, `pack_index`, `cycle_pos`, `missed_in_a_row`, `streak`, `reserve_left`, `last_closed_date` | Khớp 1–1 với `State` ở mục 4. `last_closed_date` chống chốt trùng. Dòng này cũng là chỗ khóa của từng người học (mục 4.4) |
| `skill_results` | `user_id`, `skill` (`listening`/`speaking`/`vocab`), `correct`, `total` | Đầu vào của `pick_extra`, cộng theo D-15. UNIQUE (`user_id`, `skill`) |
| `packs` | `id`, `order`, `topic`, `title`, `source_url`, `license`, `credit`, `status`, `approved_by`, `approved_at` | `status`: `draft` / `approved`. Người duyệt và thời điểm do `packs approve` ghi (03, mục 6). Gói nháp không có trong bảng này. `order` là số tiếp theo lúc duyệt lần đầu, vì `pack_index` đếm theo thứ tự gói. `title` tạm lấy từ `topic`, vì `pack.json` không có tên riêng |
| `pack_words` | `pack_id`, `lemma`, `meaning_en`, `meaning_vi`, `accepted_forms_json`, `source_sentence`, `introduced_at` | 12 từ mục tiêu của mỗi gói, nạp khi duyệt gói. UNIQUE (`pack_id`, `lemma`) |
| `items` | `id`, `pack_id`, `cycle_pos`, `kind`, `payload_json`, `answer_json`, `explanation_en`, `explanation_vi` | `kind`: `intro`, `listening`, `speaking`, `check`. Bài bổ sung là `listening` hoặc `speaking` có `cycle_pos` bằng 6 (D-23). `api` chọn bản theo `ui_lang` trước khi trả về |
| `daily_assignments` | `id`, `user_id`, `local_date`, `slot`, `pack_id`, `steps_json`, `step_index`, `status`, `sent_at`, `reminded_at`, `started_at`, `closes_at`, `done_at` | **UNIQUE (`user_id`, `local_date`)**. `status`: `open` / `done` / `missed`. `sent_at`: nhắc lần đầu; `reminded_at`: nhắc lại. `started_at`: lần đầu người học mở nhiệm vụ (D-19). `closes_at`: giờ chốt của nhiệm vụ, tính theo `tz` lúc tạo, nên đổi múi giờ chỉ ảnh hưởng nhiệm vụ sau. `steps_json` có cả đáp án ôn từ, phải bỏ ra trước khi trả cho client |
| `attempts` | `id`, `user_id`, `assignment_id`, `item_id`, `step_index`, `turn_index`, `mode`, `client_attempt_id`, `response_json`, `transcript`, `duration_sec`, `graded`, `passed`, `feedback_json`, `created_at` | **UNIQUE (`user_id`, `client_attempt_id`)** chống tính trùng. `mode`: `voice` / `text`. `graded`: trống khi đang chấm, `true` khi chấm được, `false` khi không chấm được |
| `word_cards` | `user_id`, `lemma`, `fsrs_state`, `due_at` | UNIQUE (`user_id`, `lemma`) |
| `ai_usage_ledger` | `id`, `user_id`, `attempt_id`, `feature`, `model`, `tokens_in`, `tokens_out`, `audio_sec`, `cost_usd`, `status`, `created_at` | Ghi cả lần gọi lỗi |
| `events` | `id`, `user_id`, `type`, `at`, `data_json` | Chỉ ghi thêm; nguồn tính M1–M4. Danh sách `type` ở mục 3.3 |

**Kiểu dữ liệu:**

* `timestamptz` cho mọi thời điểm: các trường `*_at`, và `events.at`.
* `date` cho ngày theo giờ của người học: `local_date`, `registered_on`, `last_closed_date`, `paused_from`, `paused_until`.
* `time` cho `send_time`, hiểu theo `tz` của người học. `tz` lưu tên IANA, ví dụ `Asia/Ho_Chi_Minh`.
* `jsonb` cho các trường `*_json` và `fsrs_state`.
* `text` cho ID của Discord, vì [API trả ID dạng chuỗi](https://docs.discord.com/developers/reference).
* `uuid` cho `id` của `users`, `daily_assignments`, `attempts`, `ai_usage_ledger` và cho `client_attempt_id`. `packs.id` và `items.id` là `text`, lấy từ `pack_id` và `item_id` trong gói. `events.id` là số tăng dần.
* Cột chỉ nhận một số giá trị cố định (`status`, `slot`, `kind`...) là chữ kèm ràng buộc `CHECK`, không dùng kiểu enum của PostgreSQL, để migration sau này dễ thêm giá trị. Riêng `events.type` do code kiểm tra.
* `ai_usage_ledger.status`: `ok`, `invalid` (trả về sai schema), `timeout`, `error`.

**Xóa người học:** xóa dòng `users` thì mọi bảng có `user_id` bị xóa theo. Riêng `ai_usage_ledger` giữ lại số token và chi phí, nhưng `user_id` và `attempt_id` thành trống, nên không còn biết là của ai.

* Muốn biết "hôm nay" thì đổi thời điểm hiện tại sang `tz` của người học, không dùng múi giờ của server.

### 3.2. v1 thêm

| Bảng / trường | Dùng cho |
| --- | --- |
| `items.mode` (`daily` / `dungeon`), `packs.difficulty` | Phó bản tự do, nhiều độ khó |
| `user_stats` (`vocab_score`, `fluency_score`, `accuracy_score`), `users.rank` | Rank. Streak không nằm trong công thức |
| `users.email`, `users.plan`, `payments`, `push_subscriptions` | Đăng ký công khai, gói Pro, Web Push |

Làm bài trong Phó bản cập nhật `user_stats` và `word_cards`, nhưng không đụng tới `daily_assignments`.

### 3.3. Danh sách event (v0)

Theo D-19. Mọi event đều có `user_id` và `at`.

| `type` | Ghi khi | `data_json` |
| --- | --- | --- |
| `assignment_created` | Tạo được nhiệm vụ | `assignment_id`, `local_date`, `slot`, `by` (`scheduler` / `api`) |
| `quest_started` | Ghi `started_at` | `assignment_id` |
| `step_submitted` | Một bước hoặc một lượt được tính là đã nộp | `assignment_id`, `step_index`, `kind`, `turn_index`, `attempt_id` |
| `quest_completed` | Nhiệm vụ chuyển sang `done` | `assignment_id`, `local_date`, `slot` |
| `day_closed` | Chốt một ngày | `local_date`, `outcome` (`done` / `missed` / `not_assigned` / `paused` / `registration_day`), `reserve_used`, `streak` |
| `reminder_sent` | Discord nhận lời nhắc hằng ngày | `assignment_id`, `nth` (1 hoặc 2), `planned_at` |
| `reminder_failed` | Không nhắn được cho người học | `assignment_id` (trống khi gửi thử), `discord_code` |
| `evidence_mismatch` | Câu trích của LLM không có trong bản chép lời | `attempt_id`, `idea_id` |
| `paused`, `resumed` | Tạm dừng hoặc tiếp tục | `paused_from`, `paused_until` |
| `packs_exhausted` | Người học hết gói lần đầu | `pack_count` |

* Event ghi trong cùng transaction với thay đổi mà nó mô tả, để gọi trùng không ghi hai lần. Riêng `reminder_sent` và `reminder_failed` ghi sau khi Discord trả lời.
* Không ghi bản chép lời, câu trả lời hay token vào `data_json`.

| Cần tính | Lấy từ |
| --- | --- |
| M1 | Số `quest_completed` trong 14 ngày |
| M2 | Chuỗi `day_closed` có `outcome` là `missed`, và `quest_completed` trong 2 ngày kế tiếp |
| M3 | `quest_completed` trừ `quest_started` của cùng nhiệm vụ |
| M4 | `quest_completed` chia `assignment_created`, riêng cho `speaking` và `listening` |
| NFR-04 | `at` trừ `planned_at` của `reminder_sent` |

---

## 4. Lõi nghiệp vụ

### 4.1. Hợp đồng code

Đoạn dưới là hợp đồng cho FR-04, FR-08, FR-12 và FR-13. Code thật nằm ở `backend/src/quest/core.py`; `Slot` ở `enums.py`. Đã chạy lại trên đúng khối code này ngày 1/1/2027:

* `mypy --strict` (mypy 2.5.0, đích Python 3.11 và 3.12) không báo lỗi.
* Toàn bộ 16.384 kịch bản xong/lỡ của 14 ngày, thử với cả 7 thứ bắt đầu trong tuần, đều khớp một mô hình đối chiếu viết riêng. Không kịch bản nào hết gói khi có 2 gói, và không kịch bản nào giao Tái đồng bộ khi chưa có thẻ từ.
* `words_hit` qua 17 ca, gồm cụm từ, ngoặc cong, gạch ngang và dấu ba chấm (D-07).

Các phép thử trên đã thành test chính thức ở `backend/tests/test_core.py` (T-06), chạy trong CI bằng Python 3.12.

```python
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from enum import StrEnum


class Slot(StrEnum):
    LISTENING = "listening"
    SPEAKING = "speaking"
    CHECK = "check"
    EXTRA = "extra"          # bài bổ sung cho kỹ năng yếu hơn
    COMEBACK = "comeback"    # Nhiệm vụ Tái đồng bộ
    REVIEW = "review"        # hết gói: chỉ ôn từ


CYCLE = (
    Slot.LISTENING, Slot.SPEAKING, Slot.LISTENING, Slot.SPEAKING,
    Slot.SPEAKING, Slot.CHECK, Slot.EXTRA,
)
WEEKLY_RESERVE = 2


@dataclass(frozen=True)
class State:
    pack_index: int = 0
    cycle_pos: int = 0          # vị trí trong CYCLE, 0..6
    missed_in_a_row: int = 0
    streak: int = 0
    reserve_left: int = WEEKLY_RESERVE


def choose_slot(s: State, pack_count: int, has_cards: bool) -> Slot:
    """has_cards: người học đã có ít nhất một thẻ từ. Chưa có thì không
    giao Tái đồng bộ, vì không có gì để ôn (D-12)."""
    if s.missed_in_a_row >= 2 and has_cards:
        return Slot.COMEBACK
    if s.pack_index >= pack_count:
        return Slot.REVIEW
    return CYCLE[s.cycle_pos]


def complete(s: State, slot: Slot) -> State:
    """Gọi ngay khi nộp xong bước cuối."""
    s = replace(s, streak=s.streak + 1, missed_in_a_row=0)
    if slot in (Slot.COMEBACK, Slot.REVIEW):
        return s                # không đẩy chu kỳ
    if s.cycle_pos + 1 < len(CYCLE):
        return replace(s, cycle_pos=s.cycle_pos + 1)
    return replace(s, pack_index=s.pack_index + 1, cycle_pos=0)


def close_day(s: State, missed: bool, next_is_monday: bool) -> State:
    """Gọi khi chốt ngày. missed=False nếu đã xong, chưa được giao bài,
    đang tạm dừng, hoặc là ngày đăng ký."""
    if missed:
        s = replace(s, missed_in_a_row=s.missed_in_a_row + 1)
        if s.reserve_left > 0:
            s = replace(s, reserve_left=s.reserve_left - 1)
        else:
            s = replace(s, streak=0)
    return replace(s, reserve_left=WEEKLY_RESERVE) if next_is_monday else s


def pick_extra(results: Mapping[Slot, tuple[int, int]]) -> Slot:
    """results[kỹ năng] = (số đúng, tổng số). Hòa thì chọn Speaking."""
    def score(skill: Slot) -> float:
        correct, total = results.get(skill, (0, 0))
        return (correct + 2) / (total + 4)
    return min((Slot.SPEAKING, Slot.LISTENING), key=score)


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

`tokenize` cũng dùng để chấm nghe chép (D-06).

### 4.2. Quy tắc quanh lõi

1. **Một gói là 7 nhiệm vụ**, xong thì sang gói kế tiếp ngay hôm sau, không chờ thứ Hai. Với 14 ngày, hai gói luôn đủ, dù người học lỡ ngày nào.
2. **Bài bổ sung:** gọi `pick_extra` để chọn Listening hoặc Speaking. Mỗi gói có sẵn một bài cho mỗi loại.
3. **Hết gói:** giao nhiệm vụ chỉ ôn từ và báo cho chủ dự án (D-22). Ngày chỉ ôn từ và ngày Tái đồng bộ lấy đủ 3 thẻ, thiếu thẻ đến hạn thì lấy thẻ sắp đến hạn nhất (D-12).
   * Code ở `backend/src/quest/srs.py` (lịch FSRS, hàm thuần) và `vocab.py` (chọn từ, ghi kết quả). Câu truy vấn chỉ lấy tối đa 3 dòng và không bao giờ đếm số từ quá hạn, nên không có con số nào để lộ ra (FR-14).
   * Học lại một từ đã có thẻ thì giữ nguyên lịch cũ.
   * Bước ôn từ trong `steps_json` giữ cho mỗi thẻ: `lemma`, bốn `options` (mỗi cái có `option_id`, `en`, `vi`), `correct_option_id` và `source_sentence`. Bước Kiểm tra chỉ giữ `item_ids`; đáp án nằm ở `items`. Trước khi trả cho client, luôn đi qua `review_step_for_client` và `check_step_for_client` ở `backend/src/quest/steps.py`.
4. **Giao bài:** scheduler tạo nhiệm vụ lúc `send_time`, trễ quá 3 giờ thì không tạo nữa (D-13). Nếu người học mở app khi chưa có nhiệm vụ, `GET /daily/today` tạo luôn. Bên nào tạo cũng theo đúng ba bước:
   1. Chốt hết các ngày trước đã quá 00:30 mà chưa chốt, vì `choose_slot` cần trạng thái đã chốt.
   2. `INSERT ... ON CONFLICT (user_id, local_date) DO NOTHING`.
   3. Đọc lại dòng đã lưu rồi mới trả về. Không trả dữ liệu vừa tính, vì dòng được lưu có thể là của bên kia.
   * `scheduler` chỉ giao bài cho **ngày hôm nay** của người học. Sau nửa đêm không giao bù bài của hôm trước.
5. **Hoàn thành:** `complete` chạy ngay khi nộp bước cuối, trong cùng transaction với việc đổi `status` sang `done`. Transaction này khóa dòng `learner_states` trước, rồi mới đọc xem ngày đó đã chốt chưa.
6. **Chốt ngày:** `close_day` chạy lúc **00:30 theo giờ của từng người**. Ai đang làm dở lúc nửa đêm có thêm 30 phút; trong khoảng đó `GET /daily/today` vẫn trả nhiệm vụ của hôm trước. Việc chốt cũng khóa `learner_states`, và ghi `last_closed_date` trong cùng transaction.
   * Ngày **không có nhiệm vụ**, hoặc ngày đang tạm dừng, chốt được ngay khi sang ngày mới, vì không còn gì để làm dở. Nhờ vậy, người mở app lúc 00:10 mà hôm trước không được giao bài thì nhận luôn nhiệm vụ của hôm nay, không nhận một nhiệm vụ chỉ còn 20 phút rồi bị tính lỡ.
   * Giờ chốt của ngày có nhiệm vụ là `closes_at` đã lưu, không tính lại theo `tz` hiện tại.
   * Không bao giờ mở lại ngày đã chốt. Người học chuyển sang múi giờ phía tây mà ngày hôm đó đã chốt thì nhận nhiệm vụ của ngày kế tiếp.
7. **Ngày đã chốt hay chưa** xét bằng `last_closed_date`, không xét bằng `status`. Nhiệm vụ dở của ngày không bị tính là lỡ (ngày đăng ký, ngày tạm dừng) vẫn để `open`. Nộp vào ngày đã chốt thì nhận 409 `DAY_CLOSED`.
   * Đã quá 00:30 nhưng chưa bên nào chốt thì bài nộp vẫn được nhận và ngày tính là xong.
   * `paused_from` và `paused_until` tính cả hai đầu. `paused_until` trống nghĩa là tạm dừng tới khi người học tiếp tục. Tiếp tục trong cùng ngày thì xóa cả hai; tiếp tục vào ngày sau thì đặt `paused_until` là hôm trước.
8. **Nhắc học:** trước khi gửi, scheduler giành quyền bằng `UPDATE ... SET sent_at = now() WHERE ... AND sent_at IS NULL RETURNING id`. Không nhận được dòng nào thì không gửi.
   * Nhắc lại sau 3 giờ làm tương tự với `reminded_at`, chỉ khi người học chưa nộp bước nào (không có dòng `attempts` nào của nhiệm vụ đó, D-19) và ngày chưa chốt.
   * Người chưa có `discord_dm_channel_id` thì không gửi được; app hiện hướng dẫn gửi thử lời nhắc.
   * Discord trả lỗi tạm thời rõ ràng (429, 5xx) thì xóa dấu vừa ghi để vòng sau gửi lại. Với 429, chờ đủ thời gian [Discord yêu cầu](https://docs.discord.com/developers/topics/rate-limits).
   * Discord trả lỗi 50007 hoặc 50278 (người học tắt tin nhắn riêng hoặc đã rời server) thì không gửi lại: ghi `dm_failed_at` và event `reminder_failed`, báo cho chủ dự án (D-22).
   * Hết thời gian chờ, hoặc tiến trình chết giữa chừng, thì không biết tin đã đi chưa. Khi đó không gửi lại: thà mất một lời nhắc còn hơn nhắc trùng.

### 4.3. Các trường hợp biên phải có test

| Tình huống | Kết quả đúng |
| --- | --- |
| Đăng ký sau giờ giao bài, chưa có nhiệm vụ | Không trừ Lá chắn |
| Ngày đăng ký có nhiệm vụ nhưng chưa làm | Không trừ Lá chắn |
| Scheduler ngừng cả ngày, không ai được giao bài | Không trừ Lá chắn |
| Scheduler chạy lại muộn hơn `send_time` quá 3 giờ | Không giao, không nhắc, không trừ Lá chắn. Người học tự mở app thì vẫn nhận nhiệm vụ (D-13) |
| Đăng ký xong lỡ ngay hai ngày đầu, chưa có thẻ từ | Nhận nhiệm vụ bình thường, không phải Tái đồng bộ (D-12) |
| Ngày Tái đồng bộ mà không thẻ nào đến hạn | Lấy 3 thẻ sắp đến hạn nhất (D-12) |
| Thẻ đến hạn hôm nay lúc 20:20, nhiệm vụ tạo lúc 20:00 | Thẻ có trong nhiệm vụ hôm nay (D-17) |
| Mở nhiệm vụ rồi thoát, 3 giờ sau chưa nộp bước nào | Vẫn nhắc lần hai (D-19) |
| Chốt ngày chạy hai lần cho cùng một ngày | Lần hai không có tác dụng (`last_closed_date`) |
| Server ngừng nhiều ngày rồi chạy lại | Chốt lần lượt từng ngày còn thiếu |
| Đổi múi giờ giữa ngày | Có hiệu lực từ nhiệm vụ kế tiếp |
| Chuyển sang múi giờ phía tây khi hôm nay đã chốt | Không mở lại ngày cũ; nhận nhiệm vụ của ngày kế tiếp |
| Mở app lúc 00:10, hôm trước không được giao bài | Nhận nhiệm vụ của hôm nay, không trừ Lá chắn |
| Hai thiết bị cùng gọi `GET /daily/today` | Cùng nhận một nhiệm vụ |
| Tạm dừng rồi tiếp tục | Giữ `cycle_pos`, streak và Lá chắn |
| Tạm dừng khi nhiệm vụ hôm nay còn dở | Không nhắc nữa; chốt ngày không trừ Lá chắn. Tiếp tục trong cùng ngày thì làm tiếp từ bước đang dở; tiếp tục vào ngày sau thì nhận nhiệm vụ mới ở cùng `cycle_pos` |
| Nộp bước cuối đúng lúc đang chốt ngày | Bên khóa được `learner_states` trước thì thắng. Nộp trước: ngày tính là xong. Chốt trước: nộp nhận `DAY_CLOSED`. Không bao giờ vừa cộng streak vừa trừ Lá chắn |
| Lỡ chạy hai tiến trình scheduler | Vẫn một nhiệm vụ, một lời nhắc, chốt một lần, nhờ UNIQUE, `sent_at IS NULL` và `last_closed_date` |
| `send_time` từ 00:00 đến trước 00:30 | Hôm trước chưa chốt nên đợi tới 00:30: chốt trước, rồi mới giao và nhắc. NFR-04 tính từ 00:30 |

### 4.4. PostgreSQL

Ba mẫu dưới đây nằm trong `backend/src/quest/store.py`, đã có test gọi song song trên PostgreSQL thật (T-05). Phần ghép với `complete` và `close_day` nằm trong `backend/src/quest/daily.py`, test ở `test_daily.py` (T-06).

```sql
-- Hoàn thành và chốt ngày: cùng khóa một dòng nên phải chờ nhau
BEGIN;
SELECT * FROM learner_states WHERE user_id = :user_id FOR UPDATE;
-- đọc daily_assignments, tính bằng hàm ở mục 4.1, ghi cả hai bảng
COMMIT;

-- Giao bài: bên đến sau không ghi gì, rồi cả hai đọc cùng một dòng
INSERT INTO daily_assignments (user_id, local_date, slot, pack_id, steps_json, status)
VALUES (:user_id, :local_date, :slot, :pack_id, :steps_json, 'open')
ON CONFLICT (user_id, local_date) DO NOTHING;
SELECT * FROM daily_assignments WHERE user_id = :user_id AND local_date = :local_date;

-- Nhắc: chỉ bên nhận được dòng trả về mới gửi
UPDATE daily_assignments SET sent_at = now()
WHERE id = :id AND sent_at IS NULL AND status = 'open'
RETURNING id;
```

* **Khóa trước, đọc sau.** Dữ liệu đọc trước khi có khóa có thể đã cũ, kể cả object SQLAlchemy đã nạp sẵn trong session, nên câu khóa phải có `populate_existing`. Dùng mức cô lập mặc định `READ COMMITTED`.
* **Thứ tự khóa** luôn là `learner_states` trước, bảng khác sau, để hai transaction không chờ vòng quanh nhau.
* **Transaction ngắn:** không gọi Gemini hay Discord khi đang giữ transaction.
* **Kết nối** thẳng tới container `db` trong mạng nội bộ của Docker, không qua pooler. Tổng số kết nối của `api` và `scheduler` phải nhỏ hơn `max_connections`.
* **Migration** chạy bằng Alembic, một lần cho mỗi bản phát hành, không chạy lúc `api` khởi động.

---

## 5. Xử lý Speaking

Client gửi file rồi chờ kết quả trong cùng một request. Đây không phải realtime, cũng không phải hàng đợi chạy nền. Nếu số đo thực tế vượt NFR-03 thì mới chuyển sang job và polling.

### 5.1. Ghi âm phía client

* Chọn định dạng bằng `MediaRecorder.isTypeSupported()`: ưu tiên `audio/webm;codecs=opus`, không có thì dùng `audio/mp4`.
* Giới hạn **30–90 giây/lượt**. Dưới 30 giây thì nhắc nói thêm.
* Lưu blob vào **IndexedDB** cho tới khi server xác nhận, để đóng tab hoặc mất mạng vẫn gửi lại được.
* Tạo `client_attempt_id` (UUID) ngay khi ghi xong và giữ nguyên khi gửi lại.

### 5.2. Luồng phía server

1. Tra `client_attempt_id` trong bảng `attempts`. Đã chấm xong thì trả lại kết quả cũ, không gọi AI. Nếu lần gửi trước còn đang chấm (`graded` trống) thì chờ rồi trả cùng kết quả đó:
   * Lần gửi lại có thể rơi vào worker khác, nên chờ bằng cách đọc lại database mỗi 0,5 giây, không dùng `asyncio.Event` trong bộ nhớ. Không giữ transaction trong lúc chờ.
   * Quá 20 giây kể từ `created_at` mà `graded` vẫn trống thì coi như worker đang chấm đã chết: đặt `graded = false` và trả về "chưa chấm được".
2. Kiểm tra quyền với nhiệm vụ, đồng ý ghi âm, trần 20 lượt/ngày và tối thiểu 15 giây giữa hai lượt. Hai giới hạn này đếm từ bảng `attempts`, không đếm trong bộ nhớ.
   * **Bước và lượt:** server tự tìm `step_index` bằng cách tra `item_id` trong `steps_json`. Lượt 2 chỉ nhận khi lượt 1 đã nộp, sai thứ tự thì trả 409 `STEP_OUT_OF_ORDER`.
   * **Thử lại:** vẫn nhận khi nhiệm vụ đã `done`, miễn là ngày chưa chốt và lượt đó chưa đủ 3 lần gửi.
3. Giải mã bằng `ffmpeg` trong bộ nhớ sang FLAC mono 16 kHz. **Thời lượng đo từ dữ liệu đã giải mã**, vì file ghi trực tiếp từ trình duyệt có thể không có thời lượng trong header. Số `ffmpeg` chạy cùng lúc trên cả VPS không quá số vCPU (2 với máy 2 vCPU), để không làm nghẽn `db` và `web`.
   * **Câu trả lời gõ (D-21):** bỏ qua bước này và phần đồng ý ghi âm. Bản chép lời là đúng chữ người học gõ. Các bước còn lại như nhau; bước 5 gửi chữ thay cho audio, và không tính số từ mỗi phút.
4. Trong một transaction: khóa `learner_states`, ghi `attempts` với `graded` trống, chuyển sang bước kế tiếp hoặc gọi `complete` nếu là bước cuối. Commit trước khi gọi AI. Từ đây bước này đã được tính, dù AI có lỗi hay không.
   * Ghi bằng `INSERT ... ON CONFLICT (user_id, client_attempt_id) DO NOTHING`. Không ghi được nghĩa là request khác đang chấm đúng lần nộp này: quay lại chờ như bước 1.
   * "Thử lại lượt này" trên một lượt đã tính thì chỉ ghi thêm `attempts`, không chuyển bước và không gọi `complete` lần nữa.
5. Gọi Gemini với schema JSON cố định, ngắt ở 15 giây, tính cả lần thử lại ở mục 5.3.
6. Code đếm từ mục tiêu trên bản chép lời, kiểm tra câu trích dẫn, tính số từ mỗi phút.
7. Cập nhật `attempts`, `skill_results`, `ai_usage_ledger` rồi trả kết quả. Bỏ audio khỏi bộ nhớ.
   * Cập nhật `attempts` kèm điều kiện `graded IS NULL`. Nếu lần nộp đã bị đánh dấu quá hạn ở bước 1 thì giữ nguyên kết quả đó, chỉ ghi `ai_usage_ledger`.

Vì sao phải chuyển định dạng: [tài liệu audio của Gemini](https://ai.google.dev/gemini-api/docs/audio) liệt kê `audio/webm`, `audio/m4a`, `audio/flac`, nhưng không có `audio/mp4`. Đưa về một định dạng cũng giúp kết quả giữa iPhone và Android đồng nhất hơn.

### 5.3. Hợp đồng với LLM

LLM **không được biết danh sách từ mục tiêu**, vì nếu biết, nó có thể "nghe thấy" từ mà người học không nói.

```json
{
  "transcript": "bản chép nguyên văn, giữ lỗi ngữ pháp và từ đệm",
  "ideas": [
    {"id": "cause", "covered": true, "evidence": "câu trích nguyên văn từ transcript"}
  ],
  "one_issue": {
    "category": "idea | grammar | word_choice",
    "quote": "đoạn trích nguyên văn",
    "suggestion": "một câu gợi ý, viết bằng ngôn ngữ của người học"
  }
}
```

| Kiểm tra bằng code | Xử lý khi sai |
| --- | --- |
| JSON đúng schema | Thử lại một lần, vẫn sai thì trả `graded: false` |
| `evidence` và `quote` có thật trong `transcript`: so chuỗi từ liền nhau sau `tokenize`, để lệch hoa thường hay dấu câu không bị coi là bịa | Coi ý đó là chưa đủ, ghi event `evidence_mismatch` |
| `category` thuộc ba loại cho phép | Bỏ gợi ý, không hiện nhận xét phát âm |

Prompt ghi rõ ngôn ngữ của `suggestion` theo `ui_lang` lúc nộp; `transcript`, `evidence` và `quote` luôn giữ nguyên tiếng Anh (D-16).

Gợi ý hiển thị theo thứ tự: thiếu từ mục tiêu (câu mẫu do code tạo), thiếu ý, rồi mới đến `one_issue`.

**Vì sao v0 không nhận xét phát âm:** một [nghiên cứu trên PLOS ONE](https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0354603) với ChatGPT-4o và 60 học sinh Hàn Quốc cho thấy độ khớp với người chấm (ICC) chỉ 0,21 ở mức âm vị, và AI chấm cao hơn người ở mọi tiêu chí. Đây không phải Gemini và không phải người Việt, nên cần tự đo trước khi bật.

---

## 6. Dự toán chi phí

**Giả định:** Gemini 3.5 Flash-Lite, $0,30 / 1M token vào (audio và text), $2,50 / 1M token ra ([bảng giá](https://aistudio.google.com/docs/pricing), xem ngày 1/1/2027). Audio tính 32 token/giây. Mỗi lượt gồm 90 giây audio, 800 token prompt, 400 token ra, tức khoảng **$0,0021/lượt**.

Mỗi tuần có tối đa 4 ngày Speaking, 2 lượt/ngày, trung bình 1,5 lần gửi mỗi lượt. Như vậy mỗi người học tốn khoảng **$0,11/tháng**.

| Quy mô | VPS, gồm cả database / tháng | AI cho nhiệm vụ hằng ngày / tháng | Tổng / tháng | Ghi chú |
| --- | --- | --- | --- | --- |
| **v0** (4–6 người, 14 ngày) | ~$12 (2 vCPU, 2 GB) | < $1 cho cả đợt | ~$12–13 | |
| **Beta** (20–30 người) | ~$17 (2 vCPU, 4 GB) | ~$2–3 | ~$19–20 | |
| **v1** (500 người học đều) | từ ~$29 (4 vCPU, 8 GB) | ~$55 | từ ~$84 | Gồm cả người dùng Free |
| **v1** (2.000 người học đều) | từ ~$29 | ~$219 | từ ~$248 | AI vượt xa chi phí hạ tầng |
| **10.000 người học đều** | $60–120 | ~$1.094 | $1.154–1.214 | Cần nguồn thu trước khi tới mức này |

* **VPS:** giá Premium của [CloudFly](https://cloudfly.vn/en/pricing) khi trả từng tháng, xem ngày 1/1/2027: 320.000đ, 440.000đ và 760.000đ, chưa gồm VAT. Đổi sang USD với tỷ giá giả định 26.000đ. Trả trước dài hạn thì rẻ hơn. Cỡ máy là ước lượng, chưa đo tải; riêng mức $60–120 là ước lượng cũ.
* **Chưa gồm** tên miền. Backup trên R2 miễn phí dưới 10 GB.
* **Speaking ngoài nhiệm vụ hằng ngày (Pro):** khoảng $0,36/tháng với 40 lượt/tuần, tối đa $1,26/tháng nếu chạm trần 20 lượt/ngày.
* **Đổi model đổi hẳn bài toán:** Gemini 3.8 Flash là $1,50 vào và $7,50 ra từ 1/1/2027. Trang giá không ghi riêng giá audio; nếu tính bằng giá đầu vào chung thì tốn gấp khoảng 4 lần.
* **Chưa tính biên lợi nhuận**, vì chưa có giá Pro, phí thanh toán và tỷ lệ chuyển đổi.
* Số token ra là ước lượng. Thay bằng số thật từ `ai_usage_ledger` sau task T-02.

---

## 7. Bảo mật & quyền riêng tư

* **Chỉ dùng Gemini paid tier** cho giọng nói người dùng. Theo [bảng giá](https://aistudio.google.com/docs/pricing), dữ liệu ở free tier được dùng để cải thiện sản phẩm của Google, còn paid tier thì không.
* Xóa audio ở backend không kiểm soát được dữ liệu phía Google. Màn hình xin đồng ý phải nói rõ audio được gửi cho bên thứ ba.
* Câu trả lời gõ cũng gửi tới Gemini, nên cũng chỉ dùng paid tier, và phải nói rõ ngay dưới ô gõ (D-21).
* Bản chép lời là dữ liệu cá nhân: nằm trong `/me/export` và bị xóa cùng tài khoản.
* Link trong lời nhắc là link thường, không chứa token. Ai mở cũng phải đăng nhập bằng tài khoản Discord của mình.
* Không ghi token, `code` của Discord, audio hoặc bản chép lời vào log.

**Đăng nhập bằng Discord (D-03).**

* `state` lưu trong cookie HttpOnly, chỉ gửi qua HTTPS. Không khớp thì từ chối đăng nhập, để người khác không ép được trình duyệt đăng nhập vào tài khoản của họ.
* Server tự đổi `code` và tự kiểm tra thành viên. Client không gửi lên ID Discord hay kết quả kiểm tra.
* Token Discord của người học dùng xong thì bỏ, không lưu. Client secret và token của bot chỉ nằm ở backend.
* Ở v0, vào được server Discord là vào được app. Vì vậy link mời phải có giới hạn số lượt và thời hạn, thành viên thường không được tạo link mời, và app không hiện link mời cho người ngoài.

**Database (D-01).** `db` chỉ nghe trong mạng nội bộ của Docker, không khai báo `ports`. App dùng tài khoản riêng chỉ có quyền trên database của mình; staging và production dùng hai tài khoản khác nhau. Mật khẩu nằm trong biến môi trường, frontend không có khóa nào.

**JWT (D-04).**

* Sống 30 ngày, không có refresh token ở v0. Mỗi lần đăng nhập thì nhận JWT mới.
* Mỗi request, `api` kiểm tra chữ ký, hạn dùng và người dùng còn tồn tại. Xóa tài khoản là mất quyền ngay. Rời server Discord thì phiên đang dùng vẫn chạy, nhưng không đăng nhập lại được. Chỉ chấp nhận đúng một thuật toán ký đã cấu hình.
* Hết hạn hoặc sai thì trả 401 `TOKEN_INVALID`; client hiện nút "Đăng nhập lại bằng Discord".
* v0 chưa đăng xuất từ xa được một thiết bị. Nếu lộ `JWT_SECRET` thì đổi khóa; khi đó mọi người phải đăng nhập lại.

**Xóa dữ liệu và backup (D-08).**

* Dữ liệu trong database đang chạy bị xóa trong 24 giờ. Bản sao trong backup tự hết hạn sau tối đa 7 ngày và không xóa riêng lẻ được. Thông báo quyền riêng tư phải ghi rõ cả hai mốc.
* Backup được mã hóa trên VPS rồi đẩy lên Cloudflare R2, bucket riêng tư chỉ chủ dự án đọc được.
* Mỗi yêu cầu xóa được ghi vào một danh sách nằm **ngoài database**, cạnh backup, chỉ gồm `user_id` và thời điểm. Nếu chỉ lưu trong database, khôi phục bản cũ sẽ làm mất chính danh sách này.
* Ghi vào danh sách trước, xóa trong database sau, để không sót yêu cầu nào. Mỗi dòng giữ 14 ngày, dài hơn bản backup cũ nhất, rồi tự xóa.
* Khôi phục xong phải xóa lại theo danh sách này trước khi mở app cho người học.
* Xóa tài khoản không gồm lời nhắc cũ trong Discord và dữ liệu đã gửi cho Google.

---

## 8. Thử nghiệm kỹ thuật trước khi xây (task T-02)

Chạy trên staging (D-09), vì trình duyệt chỉ cho ghi âm ở trang HTTPS.

| ID | Câu hỏi | Cách thử | Nếu không đạt |
| --- | --- | --- | --- |
| S-01 | Ghi âm trên iPhone (Safari) và Android (Chrome) có giải mã được không? | Ghi 90 giây trên máy thật, gửi qua `ffmpeg` | Hiện "Gõ thay vì nói" làm mặc định trên máy lỗi |
| S-02 | Link mở từ app Discord có vào được trình duyệt, đăng nhập và ghi âm được không? | Bấm link nhắc trên cả hai hệ máy, làm đủ ba bước. Xem cookie `state` còn không nếu Discord mở trình duyệt khác lúc đăng nhập | Thêm nút "Mở bằng trình duyệt" và bắt đầu đăng nhập từ đó |
| S-03 | p95 chấm một file 90 giây là bao nhiêu? | 50 lượt gọi từ VPS CloudFly lúc 20:00–22:00, điện thoại dùng mạng di động. Ghi cả tỷ lệ quá 15 giây | Chậm nhưng ổn định: rút còn 60 giây, hoặc chuyển sang job và polling. Hay quá hạn: chuyển cả bộ sang VPS Singapore (D-09) |
| S-04 | LLM chép giọng người Việt đúng tới đâu? | Bộ mẫu ở 03, mục 7 | Áp dụng bảng G0 ở 01, mục 9.1 |

---

## 9. Triển khai

Production là một VPS CloudFly chạy Docker Compose với Caddy, `web`, `api`, `scheduler` và `db` (D-09). Cách chuẩn bị, biến môi trường, CI/CD, backup, theo dõi và checklist nằm ở [Kế hoạch triển khai](../../DEPLOYMENT_PLAN.md).

Ba ràng buộc từ file này mà bản triển khai phải giữ:

* `scheduler` chạy đúng một bản. Cần thêm sức thì tăng worker của `api`.
* Staging và production không dùng chung database hay `JWT_SECRET`. Dữ liệu staging không có người học thật, nên bot không nhắn nhầm ai.
* Migration chạy một lần, trước khi khởi động lại, và phải chạy được với bản code đang chạy.

---

## 10. Nhật ký thay đổi

**Bản 3 (Jan 1, 2027)**

* PostgreSQL ngay từ v0, thay SQLite (D-01). Mục 4.4 viết lại: bỏ WAL và PRAGMA, thay bằng khóa dòng và `ON CONFLICT`.
* Tách `web`, `api`, `scheduler` và Caddy thành tiến trình riêng; vẽ lại sơ đồ (D-02, D-09).
* Discord thay Telegram để đăng nhập và nhắc học (D-03): bỏ bảng `login_tokens` và `telegram_chat_id`, thêm `discord_user_id`, `discord_dm_channel_id`, `dm_failed_at`.
* Thêm `reminded_at` và kiểu dữ liệu cho thời gian; `graded` có thêm trạng thái đang chấm.
* `words_hit` nhận cụm từ và mọi loại dấu câu (D-07); chạy lại `mypy --strict` và toàn bộ kịch bản.
* Thêm 4 trường hợp biên: nộp lúc đang chốt ngày, hai scheduler, tạm dừng khi còn dở, `send_time` từ 00:00 đến trước 00:30.
* Chờ lần nộp đang chấm bằng trạng thái trong database, để đúng với nhiều worker.
* Chi phí tính lại theo giá CloudFly, thêm chặng Beta và cột tổng. Phần AI giữ nguyên.
* Thêm quy tắc database, đăng nhập Discord, JWT, xóa dữ liệu và backup (D-03, D-04, D-08); S-02 thử link mở từ app Discord.
* Thêm mục 9 (Triển khai) và mục 10 (Nhật ký).
* Sau khi kiểm tra chéo: `choose_slot` nhận `has_cards` (D-12), quy tắc giao bài trễ (D-13), cách cộng `skill_results` (D-15), bảng `pack_words`; 3 trường hợp biên mới.
* Theo tài liệu 05 (CloudFly): PostgreSQL tự chạy trên VPS, backup lên R2 (D-09); so trích dẫn bằng `tokenize`; quy tắc tìm `step_index`, thứ tự lượt và thử lại; giới hạn `ffmpeg`; S-03 đo giờ cao điểm.
* Ngôn ngữ (D-16): thêm `ui_lang`, `meaning_en`, `explanation_en` / `explanation_vi`; `suggestion` viết theo ngôn ngữ người học.
* Chủ dự án duyệt D-02 đến D-16. Thêm mục 3.3 (danh sách event), hạn ôn theo ngày, cách xử lý câu trả lời gõ, hai trường hợp biên mới (D-17 đến D-23); `packs` có người duyệt và thời điểm duyệt; bỏ `kind` là `extra`.
* T-05: ghi rõ kiểu ID, trạng thái của ledger và những gì còn lại khi xóa người học (mục 3.1); ba mẫu ở mục 4.4 đã có code và test.
* T-06: lõi nhiệm vụ đã có code và test. Thêm `closes_at`; ghi rõ cách chốt ngày không có nhiệm vụ, ngày tạm dừng và khi đổi múi giờ (mục 4.2, 4.3).
* T-07: lịch ôn FSRS và chọn tối đa 3 từ đã có code và test (mục 4.2).
* T-08 (một phần): ghi rõ bước ôn từ và bước Kiểm tra lưu gì trong `steps_json` (mục 4.2).

**Jan 2, 2027**

* Mục 1 ghi rõ web và mobile dùng chung một backend (D-24), và backend chỉ dùng Python (D-25). Chủ dự án đã duyệt cả hai.
