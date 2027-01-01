# 04. API Contract & UX Flows

Dec 31, 2026 · @Khang Hoang · Cập nhật Jan 1, 2027 (bản 3)

Bộ tài liệu: [00 Quyết định](00_decisions.md) · [01 Product](01_product_spec.md) · [02 Architecture](02_system_architecture.md) · [03 Content](03_content_pedagogy_spec.md) · **04 API & UX** (file này) · [Triển khai](../../DEPLOYMENT_PLAN.md)

Phần tiến trình, đăng nhập, ôn từ và nghe chép theo D-02 đến D-06 ở [00 Quyết định](00_decisions.md), đều **Đã chốt**. D-19 đến D-22 cũng vậy.

## 1. Quy ước chung

* Tiền tố `/api/v1`. Mọi endpoint trừ `/auth/discord/start` và `/auth/exchange` cần `Authorization: Bearer <JWT>`.
* `GET /api/health` nằm ngoài `/api/v1`, không cần JWT, dùng cho việc theo dõi. Trả 200 với `{"data": {"status": "ok", "version": "<mã commit>"}, "error": null}` khi đọc được database; khi không đọc được, hoặc chưa chạy migration, thì trả 503 với mã `DATABASE_UNAVAILABLE`. Không gọi Gemini hay Discord.
* `GET /api/audio/{pack_id}/{file}` cũng nằm ngoài `/api/v1` và không cần JWT, vì thẻ `<audio>` không gửi được header (D-20). Hỗ trợ HTTP Range. File không thuộc gói đã duyệt thì trả 404.
* Thành công: `{"data": {...}, "error": null}`. Lỗi: `{"data": null, "error": {"code": "...", "message": "..."}}`. `message` theo ngôn ngữ của người học.
* **Ngôn ngữ (D-16):** server trả sẵn nội dung theo `ui_lang`, tên trường không có đuôi `_en` hay `_vi`. Trước khi đăng nhập thì theo header `Accept-Language`, mặc định tiếng Anh. Ví dụ trong file này là chế độ tiếng Anh. `prompt_en`, `reply_en`, bài đọc và audio luôn là tiếng Anh.
* JWT sống **30 ngày**, không có refresh token ở v0. Mỗi lần đăng nhập thì nhận JWT mới; JWT trên máy khác vẫn dùng được tới khi hết hạn.
* JWT hết hạn, sai, hoặc tài khoản đã xóa thì trả 401 `TOKEN_INVALID`. Client hiện nút "Đăng nhập lại bằng Discord". Server kiểm tra tài khoản còn tồn tại ở mỗi request.
* Thời gian dùng ISO 8601 kèm múi giờ. `local_date` là ngày theo múi giờ của người học.
* Mọi lần nộp bài đều gửi `client_attempt_id` (UUID do client tạo). Gửi lại cùng ID thì nhận lại kết quả cũ.
* Client không gửi từ mục tiêu, điều kiện đạt hay thời lượng. Server tự tra và tự đo.

---

## 2. Endpoint v0

| Endpoint | Việc | FR |
| --- | --- | --- |
| `GET /auth/discord/start` | Bắt đầu đăng nhập, chuyển sang Discord | FR-01 |
| `POST /auth/exchange` | Đổi `code` của Discord lấy JWT | FR-01 |
| `PUT /me/onboarding` | Lưu giờ nhắc, múi giờ, thói quen neo, giao diện, ngôn ngữ | FR-01, FR-22 |
| `POST /me/reminder-test` | Gửi thử một lời nhắc qua tin nhắn riêng Discord | FR-01, FR-15 |
| `GET /me/status` | Streak, Lá chắn còn lại, trạng thái hôm nay, có nhận được lời nhắc không | FR-12, FR-14, FR-15 |
| `PATCH /me/settings` | Đổi giờ nhắc, múi giờ, giao diện, ngôn ngữ, tạm dừng | FR-20, FR-21, FR-22 |
| `PUT /me/voice-consent` | Đồng ý hoặc rút lại đồng ý ghi âm | FR-16 |
| `GET /daily/today` | Lấy hoặc tạo nhiệm vụ hôm nay | FR-02, FR-03, FR-04, FR-13 |
| `POST /daily/{assignment_id}/steps/{step_index}` | Nộp bước ôn từ, từ mới, Listening, Kiểm tra | FR-06, FR-07, FR-10 |
| `POST /speaking/evaluate` | Nộp một lượt Speaking, bằng giọng nói hoặc chữ | FR-05, FR-07 – FR-11 |
| `GET /me/export` | Xuất dữ liệu cá nhân | FR-17 |
| `DELETE /me` | Xóa toàn bộ dữ liệu cá nhân trong 24 giờ; backup tự hết hạn sau tối đa 7 ngày (D-08) | FR-17 |

Các phần sau chạy phía server, không có endpoint công khai:

* Link mời của FR-01: chủ dự án tạo link mời vào server Discord, app không tạo (mục 4.4).
* Gửi lời nhắc hằng ngày qua Discord (FR-15) và chốt ngày, trừ Lá chắn (FR-12), do `scheduler` chạy.
* Lệnh kiểm tra và duyệt gói (FR-18), chạy bằng CLI.
* Event log và AI ledger (FR-19), ghi bên trong các endpoint trên và trong `scheduler`.

### 2.1. `GET /daily/today`

```json
{
  "data": {
    "assignment_id": "asg_01",
    "local_date": "2027-01-05",
    "slot": "speaking",
    "status": "open",
    "topic": "Urban Heat Islands",
    "step_index": 1,
    "steps": [
      {
        "index": 0,
        "kind": "review",
        "cards": [
          {"lemma": "absorb", "options": [
            {"option_id": 1, "text": "how closely packed things are in a place"},
            {"option_id": 2, "text": "to take in heat, light or liquid"},
            {"option_id": 3, "text": "the movement of fresh air through a place"},
            {"option_id": 4, "text": "a city area that is hotter than the land around it"}
          ]}
        ]
      },
      {
        "index": 1,
        "kind": "intro",
        "passage": "...",
        "words": [
          {"lemma": "density", "meaning": "how closely packed things are in a place"},
          {"lemma": "ventilation", "meaning": "the movement of fresh air through a place"}
        ]
      },
      {
        "index": 2,
        "kind": "speaking",
        "item_id": "uh-sq-1",
        "title": "Stage 1: The neighbourhood meeting",
        "suggested_words": ["absorb", "heat island", "density"],
        "next_turn_index": 1,
        "turns": [
          {"turn_index": 1, "prompt_en": "...", "hint": "...", "min_target_words": 1},
          {"turn_index": 2, "prompt_en": "...", "hint": "...", "min_target_words": 1}
        ]
      }
    ]
  },
  "error": null
}
```

Hai loại bước còn lại có dạng:

```json
[
  {
    "index": 2,
    "kind": "listening",
    "item_id": "uh-ls-1",
    "audio_url": "/api/audio/urban-heat-01/uh-ls-1.mp3",
    "duration_sec": 72,
    "sentence_count": 3,
    "sentence_at": [[6.0, 9.5], [27.0, 32.0], [58.5, 65.0]]
  },
  {
    "index": 1,
    "kind": "check",
    "questions": [
      {
        "item_id": "uh-ck-1",
        "type": "true_false_not_given",
        "passage": "Dark roofs absorb sunlight all day and release the heat at night.",
        "audio_url": null,
        "question": "Dark roofs cost less than light roofs.",
        "options": ["True", "False", "Not Given"]
      }
    ]
  }
]
```

* Mỗi thẻ `review` có `options` gồm đúng 4 lựa chọn khác nhau. Server tạo một lần cùng với nhiệm vụ rồi lưu lại, nên tải lại trang, đổi máy hay đổi ngôn ngữ vẫn thấy cùng lựa chọn, cùng thứ tự. Client không tự xáo trộn. Cách chọn ở [03, mục 8.1](03_content_pedagogy_spec.md).
* `steps` chỉ chứa phần có thật trong ngày. Không có từ đến hạn thì không có bước `review`.
* `slot` là `comeback` khi bỏ từ 2 ngày liên tiếp; khi đó chỉ có một bước `review`. Người chưa học từ nào thì nhận nhiệm vụ bình thường, nên `steps` không bao giờ rỗng, trừ khi tạm dừng (D-12).
* `next_turn_index` là lượt Speaking kế tiếp phải nộp, để tải lại trang giữa màn vẫn vào đúng lượt.
* `sentence_at` là giây bắt đầu và kết thúc của từng câu phải chép, dùng cho nút nghe lại từng câu (D-14).
* Lần đầu trả một nhiệm vụ cho người học thì server ghi `started_at` (D-19). Các lần sau không đổi.
* Không trả về đáp án, không đánh dấu lựa chọn nào là đúng, và không trả về tổng số từ đến hạn.
* Khi tạm dừng, `data.status` là `paused` và `steps` rỗng.

### 2.2. `POST /daily/{assignment_id}/steps/{step_index}`

```json
{
  "client_attempt_id": "3f1c0c1e-6f0e-4f57-9a55-0f6d0f1f2a11",
  "response": {
    "sentences": [
      "city surface absorb more heat than grass",
      "Trees cool the street by giving shade and releasing water into the air.",
      "At night the roads slowly release this heat so a hot island stays warm long after sunset"
    ]
  }
}
```

`response` theo loại bước:

| `kind` | `response` |
| --- | --- |
| `review` | `{"cards": [{"lemma": "absorb", "option_id": 2}]}` |
| `intro` | `{"words": [{"lemma": "density", "known": false}]}` |
| `listening` | `{"sentences": ["...", "...", "..."]}` |
| `check` | `{"answers": [{"item_id": "uh-ck-1", "value": "Not Given"}]}` |

* Mỗi lần nộp gồm đủ mọi thẻ, mọi từ, mọi câu của bước đó.
* `option_id` của `review` lấy đúng từ `options`; `value` của `check` là **đúng chuỗi** trong `options`. Client không sửa, không dịch `value`.
* `sentences` có đúng `sentence_count` phần tử. Câu bỏ trống gửi `""`, vẫn là nộp hợp lệ và bị chấm sai.

Trả về, ví dụ với bước `listening` ở trên:

```json
{
  "data": {
    "results": [
      {
        "ok": true,
        "correct": "City surfaces absorb more heat than grass.",
        "wrong_at": [1],
        "extra": []
      },
      {
        "ok": true,
        "correct": "Trees cool the street by giving shade and releasing water into the air.",
        "wrong_at": [],
        "extra": []
      },
      {
        "ok": false,
        "correct": "At night, the roads slowly release this heat, so a heat island stays warm long after sunset.",
        "wrong_at": [10],
        "extra": []
      }
    ],
    "explanation": "Listen for the /b/ in absorb. It is often very soft.",
    "next": {"type": "daily_done"},
    "daily": {"status": "done", "streak": 5, "reserve_left": 2}
  },
  "error": null
}
```

`next` là một trong ba dạng: `{"type": "step", "step_index": 2}`, `{"type": "turn", "turn_index": 2}` hoặc `{"type": "daily_done"}`. Khi nộp bước cuối, server đổi trạng thái sang `done` và cộng streak ngay trong cùng transaction.

`results` có một phần tử cho mỗi thẻ, từ, câu chép hoặc câu hỏi, theo đúng thứ tự trong `GET /daily/today`. Quy tắc chấm ở [03, mục 8](03_content_pedagogy_spec.md).

| `kind` | Mỗi phần tử của `results` | `data.explanation` |
| --- | --- | --- |
| `review` | `lemma`, `ok`, `correct_option_id`, `correct`, `explanation` (câu gốc trong bài) | `null` |
| `intro` | `lemma`, `known`, `ok` luôn là `null` vì không chấm | `null` |
| `listening` | `ok`, `correct` (câu gốc), `wrong_at`, `extra` | Lời giải thích chung của bài nghe |
| `check` | `item_id`, `ok`, `correct`, `explanation` | `null` |

* `wrong_at`: vị trí các từ chép sai hoặc thiếu, đếm từ 0 khi tách `correct` theo khoảng trắng. Ở ví dụ trên, `[1]` là *surfaces* và `[10]` là *heat* trong *heat island*. Client tô các từ này trên câu gốc.
* `extra`: các từ người học viết thừa.
* `ok: true` vẫn có thể kèm `wrong_at` khác rỗng, vì chấm có dung sai. Câu thứ ba sai dù chỉ lệch một từ, vì từ đó thuộc cụm mục tiêu.

`results` của `review`, khi người học chọn `option_id` 1 cho *absorb*:

```json
[
  {
    "lemma": "absorb",
    "ok": false,
    "correct_option_id": 2,
    "correct": "to take in heat, light or liquid",
    "explanation": "Dark roofs and roads absorb sunlight all day and release the heat at night."
  }
]
```

`results` của `intro`:

```json
[
  {"lemma": "density", "known": false, "ok": null},
  {"lemma": "ventilation", "known": true, "ok": null}
]
```

`results` của `check`, khi người học chọn "False":

```json
[
  {
    "item_id": "uh-ck-1",
    "ok": false,
    "correct": "Not Given",
    "explanation": "The passage only talks about taking in and releasing heat. It says nothing about cost."
  }
]
```

**Nộp hai lần và câu trả lời không hợp lệ:**

| Tình huống | Server làm gì |
| --- | --- |
| Gửi lại với cùng `client_attempt_id` | Trả lại kết quả cũ. Không chấm lại, không cập nhật FSRS lần hai |
| Bước ôn từ đã nộp, gửi lại với `client_attempt_id` mới | 409 `STEP_OUT_OF_ORDER`. Giữ kết quả lần đầu, kể cả khi lần đầu sai |
| Hai máy nộp cùng một bước cùng lúc | Một lần nộp được chấm, lần kia nhận 409 `STEP_OUT_OF_ORDER` |
| `option_id` không có trong `options` của thẻ đó | 422 `ANSWER_INVALID` |
| Trong một lần nộp, một thẻ xuất hiện hai lần, thiếu thẻ, hoặc có thẻ không thuộc bước | 422 `ANSWER_INVALID` |

Hai dòng cuối áp dụng tương tự cho `intro`, `listening` và `check`. Khi trả 422, server không lưu gì và không cập nhật FSRS; bước vẫn mở để nộp lại. Ví dụ:

```json
{
  "data": null,
  "error": {
    "code": "ANSWER_INVALID",
    "message": "That answer does not match the question. Please reload and choose again."
  }
}
```

### 2.3. `POST /speaking/evaluate`

`multipart/form-data`:

| Trường | Bắt buộc | Ghi chú |
| --- | --- | --- |
| `client_attempt_id` | Có | Giữ nguyên khi "Gửi lại". "Thử lại lượt này" thì tạo ID mới |
| `assignment_id` | Có | Ở v1, để trống nếu làm ngoài nhiệm vụ hằng ngày |
| `item_id`, `turn_index` | Có | |
| `audio` | Một trong hai | `webm` hoặc `mp4`, 30–90 giây, tối đa 5 MB |
| `text` | Một trong hai | Khi chọn "Gõ thay vì nói", ít nhất 30 từ |

Trả về khi chấm được:

```json
{
  "data": {
    "attempt_id": "att_01",
    "submitted": true,
    "graded": true,
    "passed": false,
    "checks": {
      "target_words": {"ok": true, "hit": ["absorb"], "required": 1},
      "ideas": {"ok": false, "missing": ["reason"]}
    },
    "pace_wpm": 96,
    "one_key_feedback": "You chose planting trees but did not say why. Try adding a sentence that starts with 'because'.",
    "reply_en": "That is a clear position. We will note it.",
    "reply_translation": null,
    "retries_left": 2,
    "next": {"type": "daily_done"},
    "daily": {"status": "done", "streak": 5, "reserve_left": 2}
  },
  "error": null
}
```

* `passed: false` vẫn đi kèm `next` và streak đã cộng. Đây là chủ đích của FR-07.
* `reply_en` và `reply_translation` lấy từ kịch bản đã duyệt, không do AI sinh. `reply_translation` là bản tiếng Việt, và là `null` ở chế độ tiếng Anh.
* `one_key_feedback` viết theo `ui_lang` lúc nộp; đổi ngôn ngữ sau đó không dịch lại.
* `pace_wpm` chỉ để tham khảo, là `null` khi gõ.
* Câu trả lời gõ được chấm như câu trả lời nói và cũng gửi tới Gemini, nhưng không cần đồng ý ghi âm (D-21).
* AI lỗi hoặc quá 15 giây: `graded: false`, `passed: null`, `checks: null`; `submitted`, `next` và `daily` vẫn như bình thường.
* Mỗi lượt có tối đa 3 lần gửi: 1 lần đầu và 2 lần thử lại. Quá số lần thì trả 409 `NO_RETRIES_LEFT`. Thử lại không làm thay đổi streak, và vẫn được khi nhiệm vụ đã `done`, miễn là ngày chưa chốt.
* Điểm kỹ năng chỉ tính lần nộp đầu của mỗi lượt (D-15).
* Client không gửi `step_index`; server tự tra từ `item_id`. Nộp lượt 2 khi chưa nộp lượt 1 thì nhận 409 `STEP_OUT_OF_ORDER`.

### 2.4. Mã lỗi

| HTTP | `code` | Khi nào | Client làm gì |
| --- | --- | --- | --- |
| 400 | `LOGIN_STATE_INVALID` | Khi đăng nhập: `state` không khớp cookie, cookie đã hết hạn hoặc không có; `code` sai, hết hạn hoặc đã dùng | Báo lần đăng nhập này không còn hiệu lực, cho bấm "Đăng nhập bằng Discord" lại từ đầu |
| 401 | `TOKEN_INVALID` | JWT hết hạn hoặc sai; tài khoản đã xóa | Hiện nút "Đăng nhập lại bằng Discord" |
| 403 | `NOT_A_MEMBER` | Đăng nhập khi chưa vào server Discord | Bảo liên hệ người đã mời. Không hiện link mời |
| 403 | `CONSENT_REQUIRED` | Gửi audio khi chưa đồng ý | Mở màn hình xin đồng ý |
| 404 | `NOT_FOUND` | Không tồn tại hoặc thuộc người khác | Về màn hình hôm nay |
| 409 | `ONBOARDING_REQUIRED` | Gọi `GET /daily/today` khi chưa xong cài đặt ban đầu | Mở màn hình cài đặt ban đầu |
| 409 | `STEP_OUT_OF_ORDER` | Nộp sai thứ tự bước, hoặc nộp lại bước đã xong với `client_attempt_id` mới | Gọi lại `GET /daily/today` |
| 409 | `DM_BLOCKED` | Gửi thử lời nhắc không tới, vì người học tắt tin nhắn riêng hoặc đã rời server | Hướng dẫn bật lại, rồi cho gửi thử lần nữa |
| 409 | `DAY_CLOSED` | Nộp sau khi đã chốt ngày | Hiện nhiệm vụ mới |
| 409 | `NO_RETRIES_LEFT` | Một lượt Speaking đã đủ 3 lần gửi | Ẩn nút Thử lại, cho đi tiếp |
| 413 | `AUDIO_TOO_LARGE` | Quá 5 MB | Mời ghi lại ngắn hơn |
| 422 | `ANSWER_INVALID` | Câu trả lời không thuộc các lựa chọn, hoặc thiếu, thừa, trùng câu (mục 2.2) | Gọi lại `GET /daily/today` rồi cho chọn lại |
| 422 | `AUDIO_TOO_SHORT`, `AUDIO_TOO_LONG`, `TEXT_TOO_SHORT` | Ngoài giới hạn | Nói rõ cần thêm hoặc bớt bao nhiêu |
| 422 | `AUDIO_UNREADABLE` | Không giải mã được | Mời ghi lại hoặc gõ |
| 429 | `RATE_LIMITED` | Dưới 15 giây giữa hai lượt, hoặc quá 20 lượt/ngày | Đếm ngược theo `Retry-After` |
| 502 | `DISCORD_UNAVAILABLE` | Discord lỗi hoặc không trả lời khi đăng nhập, khi gửi thử lời nhắc | Mời thử lại sau ít phút |

Trần 20 lượt/ngày không bao giờ chặn nhiệm vụ hằng ngày, vì một nhiệm vụ chỉ có tối đa 6 lần gửi. Lỗi 429 và lỗi mạng không làm mất bản ghi âm trên máy.

### 2.5. Đăng nhập, cài đặt ban đầu và gửi thử lời nhắc

`GET /auth/discord/start` tạo `state`, lưu vào cookie HttpOnly rồi trả 302 sang Discord, với scope `identify guilds.members.read`. Discord đưa người học về trang `/auth/callback` của web app kèm `code` và `state`.

Web gửi tới `POST /auth/exchange`:

```json
{"code": "...", "state": "..."}
```

Trả về:

```json
{
  "data": {
    "jwt": "...",
    "expires_at": "2027-02-04T20:00:00+07:00",
    "onboarded": false
  },
  "error": null
}
```

* Server đối chiếu `state` với cookie, đổi `code` lấy token Discord, đọc ID người dùng và kiểm tra họ có trong server không. Token Discord bỏ ngay sau đó, không lưu, không trả cho client.
* `state` dùng một lần, cookie sống 10 phút (số đề xuất). Không khớp, hết hạn, hoặc `code` không đổi được thì trả 400 `LOGIN_STATE_INVALID`, không tạo tài khoản.
* Là thành viên thì tạo hoặc tìm `users` theo `discord_user_id`.
* `onboarded: false` thì client mở màn hình cài đặt ban đầu; `true` thì vào thẳng nhiệm vụ hôm nay.

Chưa vào server thì trả 403:

```json
{
  "data": null,
  "error": {
    "code": "NOT_A_MEMBER",
    "message": "This account is not in the programme's Discord server. Please contact the person who invited you."
  }
}
```

Gửi tới `PUT /me/onboarding`:

```json
{
  "send_time": "20:00",
  "tz": "Asia/Ho_Chi_Minh",
  "anchor_habit": "Sau khi đánh răng buổi tối",
  "ui_mode": "system",
  "ui_lang": "en"
}
```

Trả về `{"data": {"onboarded": true}, "error": null}`. Sau đó client gọi `GET /daily/today` và nhận nhiệm vụ đầu tiên ngay, không chờ tới giờ nhắc.

`POST /me/reminder-test` không có body, được gọi khi người học bấm "Gửi thử lời nhắc" ở màn hình cài đặt ban đầu:

* `api` gọi Discord ngay trong request để báo được kết quả. Lần đầu thì mở cuộc trò chuyện riêng và lưu `discord_dm_channel_id`; lần sau gửi vào đúng cuộc trò chuyện đó.
* Gửi được thì trả `{"data": {"sent": true}, "error": null}` và xóa `dm_failed_at` nếu có.
* Discord báo lỗi 50007 hoặc 50278 thì ghi `dm_failed_at`, ghi event `reminder_failed`, báo cho chủ dự án (D-22) và trả 409 `DM_BLOCKED`.
* Gửi thử không thành công vẫn học được bình thường.

`GET /me/status` có trường `reminder_ready`. Trường này là `true` khi đã có `discord_dm_channel_id` và `dm_failed_at` trống. Khi là `false`, người học không nhận được lời nhắc, nên client hiện hướng dẫn bật tin nhắn riêng kèm nút "Gửi thử lời nhắc".

---

## 3. Endpoint v1

| Endpoint | Việc | FR |
| --- | --- | --- |
| `POST /auth/signup`, `POST /auth/login` | Đăng ký công khai | |
| `GET /placement`, `POST /placement/submit` | Bài xếp mức | FR-33 |
| `GET /dungeons?pack_id={id}` | Danh sách Phó bản theo chủ đề | FR-30 |
| `POST /dungeons/{item_id}/submit` | Nộp Reading, Listening (chấm ngay) hoặc Writing | FR-30, FR-36 |
| `GET /me/stats` | Bảng Trạng Thái, Rank, hạn mức AI còn lại | FR-31, FR-34 |
| `POST /push/subscriptions`, `DELETE /push/subscriptions/{id}` | Web Push | FR-35 |
| `POST /billing/checkout`, `POST /billing/webhook` | Nâng cấp Pro | FR-34 |

Hết hạn mức trả về 402 `QUOTA_EXCEEDED`. Mã này **không bao giờ** xuất hiện khi có `assignment_id` hợp lệ.

---

## 4. Luồng cốt lõi v0

### 4.1. Từ lời nhắc đến hoàn thành

```mermaid
sequenceDiagram
    participant S as Scheduler
    participant DB as Postgres
    participant D as Discord
    participant W as Web App
    participant API as Backend API

    S->>DB: Tạo nhiệm vụ lúc send_time
    S->>DB: Ghi sent_at để giành quyền gửi
    S->>D: Nhắn riêng lời nhắc + link nhiệm vụ
    D->>W: Người học bấm link
    opt Chưa đăng nhập hoặc JWT hết hạn
        W->>API: Đăng nhập bằng Discord, mục 4.4
        API-->>W: JWT
    end
    W->>API: GET /daily/today
    API->>DB: Đọc nhiệm vụ, chưa có thì tạo
    API-->>W: Ôn từ + từ mới + 1 thử thách
    loop Từng bước
        W->>API: Nộp bước
        API->>DB: Lưu kết quả
        API-->>W: Kết quả + bước kế tiếp
    end
    API-->>W: HOÀN THÀNH, streak + 1
    Note over S,D: Sau 3 giờ chưa nộp bước nào thì nhắc thêm 1 lần, ghi reminded_at
```

`scheduler` làm việc thẳng với database và REST API của Discord, không gọi `api`. Chốt ngày lúc 00:30 do `scheduler` chạy; nếu nó chưa kịp chốt thì `api` chốt các ngày đã quá hạn trước khi tạo nhiệm vụ mới ([02, mục 4.2](02_system_architecture.md)).

Link trong lời nhắc là link thường, **không chứa token**. Ai mở link cũng phải đăng nhập bằng tài khoản Discord của mình.

### 4.2. Một lượt Speaking

```mermaid
flowchart TD
    A[Đọc đề tiếng Anh] --> B{Nói được lúc này?}
    B -->|Không| T[Gõ câu trả lời]
    B -->|Có| C[Ghi âm 30-90 giây]
    C --> D[Lưu vào IndexedDB kèm client_attempt_id]
    D --> E[POST /speaking/evaluate]
    T --> E
    E -->|Mất mạng| F[Giữ bản ghi, hiện nút Gửi lại]
    F -->|Cùng client_attempt_id| E
    E -->|Server đã nhận| G[Tính là đã nộp]
    G --> H{AI chấm được?}
    H -->|Không| I[Báo chưa chấm được]
    H -->|Đạt| J[Phá giáp, qua lượt]
    H -->|Chưa đạt| K[Hiện đúng 1 lỗi quan trọng nhất]
    K -->|Thử lại, tối đa 2 lần| C
    I --> L[Lượt kế tiếp hoặc HOÀN THÀNH]
    J --> L
    K -->|Đi tiếp| L
```

### 4.3. Lỡ nhịp và quay lại

```mermaid
flowchart TD
    A[Chốt ngày lúc 00:30 giờ địa phương] --> B{Đã giao và chưa xong?}
    B -->|Không| Z[Không đổi gì]
    B -->|Có| C{Ngày đăng ký hoặc đang tạm dừng?}
    C -->|Có| Z
    C -->|Không| D{Còn Lá chắn?}
    D -->|Có| E[Trừ 1 Lá chắn, giữ streak]
    D -->|Không| F[Streak về 0]
    E --> G{Đã bỏ từ 2 ngày liên tiếp?}
    F --> G
    G -->|Không| H[Hôm sau: nhiệm vụ đang chờ]
    G -->|Có| I[Hôm sau: Tái đồng bộ, 3 từ, 2 phút]
    I -->|Làm xong| H
```

### 4.4. Link mời, đăng nhập và gửi thử lời nhắc

```mermaid
sequenceDiagram
    participant U as Người học
    participant D as Discord
    participant W as Web App
    participant API as Backend API
    participant DB as Postgres

    Note over U,D: Chủ dự án gửi link mời vào server Discord
    U->>D: Bấm link mời, vào server
    U->>W: Mở app, bấm Đăng nhập bằng Discord
    W->>API: GET /auth/discord/start
    API-->>W: Lưu state vào cookie, chuyển sang Discord
    W->>D: Mở trang xin quyền
    U->>D: Đồng ý
    D-->>W: Về /auth/callback kèm code và state
    W->>API: POST /auth/exchange
    API->>API: Đối chiếu state với cookie
    API->>D: Đổi code, đọc ID, kiểm tra thành viên
    alt Chưa vào server
        API-->>W: 403 NOT_A_MEMBER
    else Là thành viên
        API->>DB: Tạo hoặc tìm người dùng
        API-->>W: JWT 30 ngày
    end

    Note over U,DB: Lần đầu đăng nhập
    W->>API: PUT /me/onboarding
    API->>DB: Lưu cài đặt
    U->>W: Bấm Gửi thử lời nhắc
    W->>API: POST /me/reminder-test
    API->>D: Mở trò chuyện riêng, gửi tin thử
    API->>DB: Lưu discord_dm_channel_id
    W->>API: GET /daily/today
    API-->>W: Nhiệm vụ đầu tiên
```

| Tình huống | App làm gì |
| --- | --- |
| JWT hết hạn hoặc đổi máy | Nhận 401 `TOKEN_INVALID`, hiện "Đăng nhập lại bằng Discord". Đăng nhập xong thì học tiếp bước đang dở |
| Bấm Hủy ở trang xin quyền | Discord trả về `error` thay cho `code`. Web quay lại màn hình đăng nhập, không gọi `/auth/exchange` |
| Để trang xin quyền quá lâu, hoặc mở lại link callback cũ | Nhận 400 `LOGIN_STATE_INVALID`, bấm đăng nhập lại từ đầu |
| Chưa vào server | Nhận 403 `NOT_A_MEMBER`, bảo liên hệ người đã mời |
| Rời server khi đang học | Phiên đang dùng vẫn chạy tới khi JWT hết hạn, nhưng không đăng nhập lại được và không nhận được lời nhắc |
| Lời nhắc hằng ngày không gửi được | `scheduler` ghi `dm_failed_at` và event `reminder_failed`, báo cho chủ dự án. Lần mở app sau, `reminder_ready` là `false` nên app hiện hướng dẫn |

---

## 5. Luồng đồng bộ hai tốc độ (v1)

```mermaid
sequenceDiagram
    participant M as Mobile Browser (PWA)
    participant API as Backend API + DB
    participant W as Desktop Web

    M->>API: GET /daily/today
    API-->>M: Ôn từ + từ mới + 1 thử thách
    M->>API: Nộp bước cuối
    API-->>M: Chốt streak ngày
    Note over M,W: Tối cùng ngày, người học mở laptop
    W->>API: GET /me/stats và GET /dungeons
    API-->>W: Streak đã chốt + Phó bản cùng chủ đề
    W->>API: POST /dungeons/{item_id}/submit
    API-->>W: Cập nhật chỉ số kỹ năng, không đổi nhiệm vụ ngày
```

---

## 6. Quy tắc hiển thị

* Mỗi bước ghi rõ đang ở bước mấy trên tổng số.
* Không hiện số từ quá hạn, số bài còn nợ hay lộ trình nhiều tuần.
* Chưa đạt thì dùng lời trung tính, không dùng "thất bại". Nút **Đi tiếp** nổi bật ngang nút **Thử lại**.
* Streak về 0 thì không hiện màn hình riêng; chỉ hiện nhiệm vụ kế tiếp.
* Hai giọng Hệ thống và Tối giản dùng chung bố cục, chỉ đổi file lời thoại. Mỗi giọng có bản tiếng Anh và tiếng Việt, tổng cộng 4 bộ.
* Nút đổi ngôn ngữ có ở màn hình đăng nhập, cài đặt ban đầu và phần cài đặt; ở màn hình xin đồng ý ghi âm, quyền riêng tư và xóa tài khoản thì nằm ngay trên đầu.
* Bố cục phải chịu được chữ dài ngắn khác nhau giữa hai ngôn ngữ trên màn hình điện thoại.
* Tên nút trong file này viết bằng tiếng Việt; bản tiếng Anh ở [01, mục 5.5](01_product_spec.md).
* Ôn từ hiện 4 lựa chọn theo đúng thứ tự server trả về. Chấm xong thì hiện đáp án và câu gốc.
* Nghe chép luôn hiện câu gốc sau khi chấm, tô các từ ở `wrong_at` và ghi các từ ở `extra`, kể cả khi câu được tính là đúng.
* Lời nhắc chỉ gửi riêng cho từng người. Không nhắc tên ai bị lỡ ngày, không đăng streak hay kết quả của ai lên kênh chung.
* Thông báo quyền riêng tư và màn hình xóa tài khoản ghi rõ hai mốc ở D-08: 24 giờ với dữ liệu đang chạy, tối đa 7 ngày với backup. Ghi thêm rằng việc xóa không gồm dữ liệu đã gửi cho Google và các lời nhắc cũ trong Discord.
* Ngay dưới ô "Gõ thay vì nói" có một dòng nói rằng câu trả lời được gửi tới Google Gemini để chấm (D-21). Thông báo quyền riêng tư cũng ghi điều này.

---

## 7. Nhật ký thay đổi

**Bản 3 (Jan 1, 2027)**

* Theo [00 Quyết định](00_decisions.md): D-02 đến D-06 và D-08. Kênh Discord đã chốt; phần còn lại đang là Đề xuất.
* Discord thay Telegram: đăng nhập bằng Discord thay cho link dùng một lần, lời nhắc là tin nhắn riêng kèm link không chứa token.
* JWT sống 30 ngày; `TOKEN_INVALID` hiện nút đăng nhập lại bằng Discord (mục 1, 2.4).
* `GET /daily/today`: thẻ ôn từ có `options` cố định 4 lựa chọn; thêm dạng của bước `listening` và `check` (mục 2.1).
* Nộp bước: ghi rõ dạng kết quả cho từng loại bước, nghe chép có `wrong_at` và `extra` (mục 2.2).
* Lời giải thích của bài nghe chuyển từ từng câu lên `data.explanation`, vì mỗi bài chỉ có một lời giải thích.
* Thêm cách xử lý khi nộp hai lần và khi câu trả lời không hợp lệ; thêm mã `ANSWER_INVALID`, `ONBOARDING_REQUIRED`, `LOGIN_STATE_INVALID`, `NOT_A_MEMBER`, `DM_BLOCKED` và `DISCORD_UNAVAILABLE`.
* Thêm `GET /auth/discord/start`, `POST /me/reminder-test` và trường `reminder_ready`; mục 2.5 mô tả đăng nhập, cài đặt ban đầu và gửi thử lời nhắc.
* Sơ đồ 4.1: `scheduler` làm việc thẳng với database và Discord. Thêm sơ đồ 4.4 cho link mời, đăng nhập và gửi thử lời nhắc.
* Sau khi kiểm tra chéo: thêm `GET /api/health`, `next_turn_index`, `sentence_at` (D-14); `NOT_A_MEMBER` không trả link mời nữa (D-03).
* Theo tài liệu 05: ghi rõ quy tắc thử lại và thứ tự lượt Speaking, thêm mã `NO_RETRIES_LEFT`.
* Ngôn ngữ (D-16): nội dung trả theo `ui_lang`, bỏ đuôi `_vi`; `message` thay `message_vi`; ôn từ gửi `option_id`; thêm `reply_translation`.
* Chủ dự án duyệt D-02 đến D-06 và D-08. Thêm đường dẫn audio không cần JWT (D-20), lúc ghi `started_at` (D-19), và cách xử lý câu trả lời gõ (D-21).
* T-05: `GET /api/health` trả mã `DATABASE_UNAVAILABLE` khi lỗi.
