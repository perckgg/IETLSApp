# 03. Content & Pedagogy Spec — Học liệu & Kịch bản Speaking Quest

Dec 31, 2026 · @Khang Hoang · Cập nhật Jan 1, 2027 (bản 3)

Bộ tài liệu: [00 Quyết định](00_decisions.md) · [01 Product](01_product_spec.md) · [02 Architecture](02_system_architecture.md) · **03 Content** (file này) · [04 API & UX](04_api_contract_ux_flows.md) · [Triển khai](../../DEPLOYMENT_PLAN.md)

## 1. Cấu trúc một Gói chủ đề (Topic Pack)

Mỗi gói xoay quanh một bài báo và **12 từ mục tiêu**. Người học đọc dần bài báo trong 5 ngày đầu, rồi gặp lại chính những từ đó khi nghe, nói và kiểm tra.

v0 cần **2 gói**, một mức độ khó. Hai gói đủ cho 14 ngày trong mọi trường hợp xong/lỡ.

### 1.1. Chu kỳ 7 nhiệm vụ

| Vị trí | Thử thách | Từ mới | Từ đã học (cộng dồn) | Yêu cầu Speaking mỗi lượt |
| --- | --- | --- | --- | --- |
| 0 | Listening 1 | 3 | 3 | |
| 1 | Speaking, màn 1 | 2 | 5 | 1 từ |
| 2 | Listening 2 | 3 | 8 | |
| 3 | Speaking, màn 2 | 2 | 10 | 2 từ |
| 4 | Speaking, màn 3 | 2 | 12 | 2 từ |
| 5 | Kiểm tra | 0 | 12 | |
| 6 | Bổ sung (Listening hoặc Speaking) | 0 | 12 | 2 từ |

Từ mới luôn được dạy **trước** thử thách trong cùng nhiệm vụ. Vì vậy màn 1 được dùng cả 5 từ đầu tiên.

Từ mục tiêu có thể là một từ (*absorb*) hoặc một cụm từ (*heat island*). Cụm nhiều từ vẫn tính là **một** từ mục tiêu trong mọi con số ở bảng trên.

### 1.2. Học liệu cần soạn cho mỗi gói (v0)

| Loại | Số lượng | Yêu cầu |
| --- | --- | --- |
| Đoạn đọc giới thiệu từ | 5 | 40–60 từ mỗi đoạn, nối lại thành một bài báo 200–300 từ |
| Từ mục tiêu | 12 | Từ đơn hoặc cụm từ. Có nghĩa tiếng Anh đơn giản và tiếng Việt, câu gốc trong bài, các dạng được chấp nhận |
| Listening | 2 lõi + 1 bổ sung | Audio 60–90 giây, chép 3 câu |
| Speaking | 3 màn lõi + 1 bổ sung | Mỗi màn 2 lượt |
| Kiểm tra | 8 câu | Từ vựng, nghe, đọc. Không dùng lại câu đã làm |

**Hai ngôn ngữ (D-16):** nghĩa của từ, tên màn, vai, gợi ý, lời đáp và lời giải thích phải có cả bản `_en` và `_vi`. Bài đọc, audio, đề Speaking và câu hỏi Kiểm tra chỉ có tiếng Anh. Nghĩa tiếng Anh viết ngắn, dùng từ dễ hơn từ đang dạy và không chứa chính từ đó.

### 1.3. Học liệu thêm ở v1 (Phó bản tự do)

* 2 bài Reading 250–400 từ, 4–5 câu mỗi bài (T/F/NG, Matching, Multiple Choice).
* 1 bài Full Listening.
* 2 đề Writing: một đoạn 100 từ và một đề Task 2 hoàn chỉnh. Writing Task 1 cần biểu đồ riêng, để sau.
* Nhiệm vụ ẩn cho từng màn Speaking, ví dụ không dùng "very", "good", "thing".

---

## 2. Quy tắc soạn Speaking Quest

1. **Đề bằng tiếng Anh**, vì giám khảo IELTS hỏi bằng tiếng Anh. Gợi ý (`hint_en`, `hint_vi`) chỉ hiện khi người học bấm, theo ngôn ngữ đang chọn.
2. **Lời đáp của nhân vật soạn sẵn** (`reply_vi`, `reply_en`), không do AI tự sinh. Nhờ vậy câu hỏi lượt 2 luôn là câu đã duyệt và khớp điều kiện đạt.
3. Lượt 2 phải trả lời được **mà không phụ thuộc** người học đã nói gì ở lượt 1.
4. Mỗi lượt yêu cầu 1–2 ý. Mỗi ý viết sao cho hai người chấm độc lập ra cùng kết luận.
5. Không cấm từ cốt lõi của chủ đề, ví dụ cấm "hot" trong gói về nắng nóng đô thị.
6. Tình huống nhập vai được phép, nhưng dạng câu hỏi phải gần với IELTS Speaking Part 2 hoặc Part 3.

---

## 3. Định dạng JSON

Ví dụ rút gọn, mỗi loại một mục. Gói thật phải đủ số lượng ở mục 1.2.

```json
{
  "schema_version": 4,
  "pack_id": "urban-heat-01",
  "topic": "Urban Heat Islands",
  "status": "draft",
  "source": {
    "url": "https://example.com/article",
    "license": "public-domain",
    "credit": "VOA Learning English"
  },
  "target_words": [
    {
      "lemma": "absorb",
      "meaning_en": "to take in heat, light or liquid",
      "meaning_vi": "hấp thụ",
      "accepted_forms": ["absorb", "absorbs", "absorbed", "absorbing"],
      "source_sentence": "Dark roofs and roads absorb sunlight all day and release the heat at night.",
      "introduced_at": 0
    },
    {
      "lemma": "heat island",
      "meaning_en": "a city area that is hotter than the land around it",
      "meaning_vi": "đảo nhiệt",
      "accepted_forms": ["heat island", "heat islands"],
      "source_sentence": "This turns the whole city into a heat island.",
      "introduced_at": 0
    },
    {
      "lemma": "density",
      "meaning_en": "how closely packed things are in a place",
      "meaning_vi": "mật độ",
      "accepted_forms": ["density", "densities"],
      "source_sentence": "High building density traps warm air between the walls.",
      "introduced_at": 1
    },
    {
      "lemma": "ventilation",
      "meaning_en": "the movement of fresh air through a place",
      "meaning_vi": "sự thông gió",
      "accepted_forms": ["ventilation"],
      "source_sentence": "Wide streets improve ventilation and let the heat escape.",
      "introduced_at": 1
    }
  ],
  "items": [
    {
      "item_id": "uh-intro-0",
      "kind": "intro",
      "cycle_pos": 0,
      "payload": {
        "passage": "Dark roofs and roads absorb sunlight all day and release the heat at night. This turns the whole city into a heat island.",
        "words": ["absorb", "heat island"]
      }
    },
    {
      "item_id": "uh-ls-1",
      "kind": "listening",
      "cycle_pos": 0,
      "payload": {
        "audio": "uh-ls-1.mp3",
        "duration_sec": 72,
        "sentence_count": 3,
        "sentence_at": [[6.0, 9.5], [27.0, 32.0], [58.5, 65.0]]
      },
      "answer": {
        "sentences": [
          "City surfaces absorb more heat than grass.",
          "Trees cool the street by giving shade and releasing water into the air.",
          "At night, the roads slowly release this heat, so a heat island stays warm long after sunset."
        ]
      },
      "explanation_en": "Listen for the /b/ in absorb. It is often very soft.",
      "explanation_vi": "Chú ý âm /b/ trong absorb thường nghe rất nhẹ."
    },
    {
      "item_id": "uh-sq-1",
      "kind": "speaking",
      "cycle_pos": 1,
      "payload": {
        "title_en": "Stage 1: The neighbourhood meeting",
        "title_vi": "Màn 1: Cuộc họp khu dân cư",
        "role_en": "Head of city planning",
        "role_vi": "Trưởng ban quy hoạch đô thị",
        "turns": [
          {
            "turn_index": 1,
            "prompt_en": "Your neighbourhood has been unusually hot this summer. What do you think is causing it?",
            "hint_en": "Think about buildings, roads and trees.",
            "hint_vi": "Nghĩ tới nhà cửa, đường nhựa, cây xanh.",
            "win": {
              "min_target_words": 1,
              "ideas": [
                {"id": "cause", "rule": "Nêu ít nhất một nguyên nhân từ cách xây dựng hoặc bề mặt đô thị"}
              ]
            },
            "reply_en": "Thank you. Let us talk about solutions.",
            "reply_vi": "Cảm ơn bạn. Giờ ta bàn về giải pháp."
          },
          {
            "turn_index": 2,
            "prompt_en": "Which should the city do first: plant more trees or change roof materials? Why?",
            "hint_en": "Choose one, then give one reason.",
            "hint_vi": "Chọn một, rồi nêu một lý do.",
            "win": {
              "min_target_words": 1,
              "ideas": [
                {"id": "choice", "rule": "Chọn rõ một trong hai phương án"},
                {"id": "reason", "rule": "Nêu ít nhất một lý do cho lựa chọn"}
              ]
            },
            "reply_en": "That is a clear position. We will note it.",
            "reply_vi": "Quan điểm rõ ràng. Chúng tôi sẽ ghi nhận."
          }
        ]
      }
    },
    {
      "item_id": "uh-ck-1",
      "kind": "check",
      "cycle_pos": 5,
      "payload": {
        "type": "true_false_not_given",
        "passage": "Dark roofs absorb sunlight all day and release the heat at night.",
        "question": "Dark roofs cost less than light roofs.",
        "options": ["True", "False", "Not Given"]
      },
      "answer": {"value": "Not Given"},
      "explanation_en": "The passage only talks about taking in and releasing heat. It says nothing about cost.",
      "explanation_vi": "Đoạn văn chỉ nói về việc hấp thụ và tỏa nhiệt, không nói gì về giá."
    }
  ]
}
```

Ghi chú cho `target_words`:

* `accepted_forms` là danh sách đầy đủ các dạng được tính, gồm cả `lemma`. Dạng nào không ghi thì không được tính.
* Mọi phép so đều dùng `tokenize` ở [D-07](00_decisions.md), nên không cần ghi thêm dạng viết hoa, dạng có gạch ngang ("heat-island") hay dạng sở hữu ("heat island's").
* `source_sentence` là câu gốc trong bài, hiện làm lời giải thích sau khi ôn từ.

Ghi chú cho `listening`: `sentence_at` là giây bắt đầu và kết thúc của từng câu phải chép, theo thứ tự trong `answer.sentences` (D-14).

Ghi chú cho bài bổ sung (D-23): một bài `kind` là `listening` và một bài `kind` là `speaking`, đều có `cycle_pos` bằng 6. Định dạng giống bài thường.

Ghi chú cho `check`: `type` là `true_false_not_given` hoặc `multiple_choice`. Câu nghe có `payload.audio`; nhiều câu được dùng chung một file audio.

Mỗi gói nằm ở `packs/<pack_id>/`, gồm `pack.json` và các file audio (D-18, D-20).

**Lời đọc và giọng** nằm ở `audio.json` cùng thư mục, tách khỏi `pack.json` để không lộ lời bài nghe cho client. Chạy `packs/make_audio.py` để tạo file MP3; script tự ghi `duration_sec` và `sentence_at` vào `pack.json`, và dừng lại nếu câu phải chép khác `answer.sentences`. Mỗi đoạn được tạo riêng rồi ghép, nên biết chính xác mỗi câu nằm ở giây nào.

---

## 4. Quy tắc kiểm tra tự động (`packs validate`)

| ID | Quy tắc |
| --- | --- |
| V-01 | Có đủ `source.url`, `source.license`, `source.credit` |
| V-02 | Đủ số lượng học liệu ở mục 1.2 và đủ 7 vị trí trong chu kỳ |
| V-03 | `intro`, `listening`, `check` có đủ trường bắt buộc; `listening` và `check` có `answer` và lời giải thích |
| V-04 | Mỗi từ mục tiêu xuất hiện trong đoạn đọc ở đúng vị trí `introduced_at`, ở một dạng thuộc `accepted_forms`. So bằng `tokenize` (D-07), không so chuỗi thô |
| V-05 | Mỗi màn Speaking có đúng 2 lượt; mỗi lượt có `prompt_en`, ít nhất một ý, `reply_en`, `reply_vi` |
| V-06 | Số từ yêu cầu mỗi lượt không vượt số từ đã giới thiệu tính đến vị trí đó |
| V-07 | `item_id` không trùng, kể cả với gói khác đã duyệt; file audio tồn tại, là MP3 đọc được và dài 60–90 giây; `duration_sec` lệch dưới 1 giây so với file |
| V-08 | Không có câu Kiểm tra trùng với câu đã dùng trong gói |
| V-09 | `meaning_en` không trùng nhau trong gói, `meaning_vi` cũng vậy, không xét hoa thường và khoảng trắng thừa. Bốn lựa chọn khi ôn từ lấy từ đây |
| V-10 | `accepted_forms` có chứa `lemma`; mỗi dạng còn ít nhất một từ sau `tokenize` |
| V-11 | `lemma` không trùng trong gói và không trùng với gói khác đã duyệt, vì mỗi người học chỉ có một thẻ cho mỗi `lemma` |
| V-12 | Không dạng nào của một từ mục tiêu nằm trong dạng của từ mục tiêu khác, ví dụ *heat* và *heat island*. Nếu không, nói một cụm sẽ được tính hai từ |
| V-13 | `source_sentence` nằm nguyên văn trong đoạn đọc ở vị trí `introduced_at` và chứa từ đó (so bằng `tokenize`) |
| V-14 | `listening` có đúng `sentence_count` câu trong `answer.sentences`; mỗi câu có ít nhất 5 từ sau `tokenize` và không có chữ số. `sentence_at` có cùng số phần tử, tăng dần, không chồng nhau và nằm trong `duration_sec` |
| V-15 | `options` của câu Kiểm tra không trùng nhau, và `answer.value` là một trong số đó |
| V-16 | Mọi trường ở mục 1.2 cần hai ngôn ngữ đều có đủ `_en` và `_vi`, không để trống. `meaning_en` không chứa dạng nào của chính từ đó (so bằng `tokenize`) |
| V-17 | `cycle_pos` 6 có đúng một bài `listening` và một bài `speaking`. `kind` chỉ nhận `intro`, `listening`, `speaking`, `check` (D-23) |
| V-18 | JSON đúng cấu trúc ở mục 3: `schema_version` là 4, không có trường lạ hay sai kiểu, `id` của các ý trong một lượt không trùng. `pack_id` trùng tên thư mục. `pack_id`, `item_id` và tên file audio chỉ gồm chữ thường, số và dấu gạch ngang, vì chúng nằm trong URL (D-20) |

Gói không qua một quy tắc bất kỳ thì không đổi được sang `approved`.

**Hai lệnh** chạy trong `backend/`:

| Lệnh | Việc |
| --- | --- |
| `uv run packs validate ../packs/urban-heat-01` | Chỉ đọc file, không cần database. Nhận nhiều thư mục một lúc và so các gói đó với nhau (V-07, V-11) |
| `uv run packs approve ../packs/urban-heat-01 --by "Tên người duyệt"` | Kiểm tra lại, so với các gói đã duyệt trong database của `DATABASE_URL`, rồi ghi gói vào đó |

* Mỗi lỗi ghi mã quy tắc, vị trí và lý do. Có lỗi thì không ghi gì.
* Trạng thái thật nằm ở `packs.status` trong database của từng môi trường. Trường `status` trong `pack.json` không có tác dụng, nên staging duyệt rồi thì production vẫn phải duyệt riêng.
* Duyệt lại một gói thì nội dung mới thay nội dung cũ và giữ nguyên thứ tự. Khi đã có người học nhận nhiệm vụ của gói đó thì lệnh từ chối, vì bài đang làm trỏ tới nội dung cũ.

---

## 5. Nguồn nội dung & Quy tắc bản quyền

| Nguồn | Dùng cho | Điều kiện sử dụng | Lưu ý |
| --- | --- | --- | --- |
| [VOA Learning English](https://learningenglish.voanews.com/p/6861.html) | Bài đọc, audio gốc | Public domain, dùng thương mại được, ghi nguồn | Loại bài dẫn lại từ AP, Reuters, AFP. Văn phong đơn giản, có thể quá dễ với mục tiêu 6.5 |
| [NAWL 1.2](https://www.newgeneralservicelist.com/new-academic-word-list) | Chọn từ mục tiêu | CC BY-SA 4.0 | List đã chỉnh sửa khi phát hành phải giữ cùng license |
| **NGSL** | Chọn từ mục tiêu | Creative Commons | Kiểm tra đúng phiên bản license trước khi phát hành |
| **Tự soạn, LLM soạn nháp** | Bài đọc, câu hỏi, kịch bản, đề Writing | Người duyệt kiểm tra từng câu | Không chép đề từ sách bản quyền (Cambridge, Official Guide) |
| **Kokoro-82M** | Audio bài nghe tự soạn | Apache 2.0, dùng thương mại được | Chạy trên máy người soạn (D-11). Mỗi bài nghe một giọng |

**`edge-tts`** (D-11): code cũ có dùng, nhưng chưa tìm thấy điều khoản nào cho phép phát lại thương mại. Không tạo audio bài nghe bằng `edge-tts`, kể cả cho gói thử. Giọng Gemini chỉ dùng cho bản trả phí ở v1, sau khi trả lời Q-09 ở [01, mục 12](01_product_spec.md).

Trên giao diện gọi là **"từ học thuật phổ biến"**, không gọi là "từ tủ IELTS". Không nguồn nào ở trên là danh sách từ của đề thi IELTS.

---

## 6. Quy trình duyệt học liệu

1. **Soạn nháp:** CLI tạo JSON nháp từ bài gốc đã kiểm tra license.
2. **Tự làm bài:** người duyệt trả lời toàn bộ câu Listening và Kiểm tra trước khi xem đáp án. Mơ hồ hoặc có hơn một cách hiểu thì sửa hoặc bỏ. Đọc 12 nghĩa cạnh nhau, ở cả hai ngôn ngữ: bản Anh và bản Việt phải cùng nghĩa, và hai nghĩa khác chữ nhưng gần nghĩa thì phải sửa, vì V-09 chỉ bắt được chữ trùng nhau.
3. **Kiểm tra lời giải thích:** câu đọc phải chỉ ra câu chứng cứ; với *Not Given*, nêu rõ thông tin còn thiếu.
4. **Nói thử Speaking:** mỗi lượt nói thử một lần, phải đạt được trong 45–60 giây.
5. **Bấm giờ cả nhiệm vụ:** vượt 10 phút thì cắt bớt. Bước 2, 4 và 5 làm trên trang do `packs/make_trial.py` dựng ra: trang bấm giờ từng bước, chỉ hiện đáp án sau khi nộp, và cho chép kết quả kèm ghi chú. Trang không ghi âm và không gọi AI.
6. **Kiểm tra tự động:** chạy `packs validate`.
7. **Duyệt:** chạy `packs approve`, ghi người duyệt và thời điểm.

---

## 7. Bộ mẫu kiểm tra chất lượng chấm Speaking (cổng G0)

Mục đích là biết AI chép lời và xét ý đúng tới đâu với **giọng người Việt**, trước khi mời người thử.

* **Quy mô:** ít nhất 40 lượt ghi âm, từ ít nhất 5 người, dùng đề của gói 1.
* **Phải có cả ca khó:** nói sai từ mục tiêu, nói từ gần giống, trả lời thiếu ý, nói lạc đề, ghi âm nơi ồn. Ít nhất một phần ba số mẫu phải là ca **không đạt**.
* **Ca khó về cụm từ:** nói đúng cụm mục tiêu ("heat island"), nói đủ từ nhưng sai thứ tự ("an island of heat"), chỉ nói một nửa cụm ("the heat").
* **Ca khó về dấu câu:** từ mục tiêu nằm cạnh gạch ngang ("heat-island effect") hoặc trong ngoặc cong (“heat island”). AI tự chọn dấu câu khi chép lời, nên ghi âm không chắc tạo ra được các ca này. Vì vậy phải có thêm test bằng chữ cho `words_hit`, dùng bảng ở mục 8.5.
* **Gắn nhãn:** một người nghe và ghi từ mục tiêu thực sự được nói, ý nào đủ. Người thứ hai chấm lại ít nhất 10 mẫu; hai người lệch nhau nhiều thì sửa lại `rule` của ý trước.
* **Đồng ý riêng:** người thu âm đồng ý cho giữ file để kiểm thử. Bộ mẫu lưu tách khỏi hệ thống và không đưa lên repo công khai.
* **Chạy lại** mỗi khi đổi model hoặc sửa prompt.

40 mẫu chỉ đủ để loại phương án tệ, chưa đủ để khẳng định độ chính xác. Ngưỡng đạt nằm ở [01, mục 9.1](01_product_spec.md).

---

## 8. Quy tắc chấm tự động

Áp dụng cho ôn từ, nghe chép, Kiểm tra và từ mới (FR-06). Speaking chấm theo [02, mục 5](02_system_architecture.md).

* Các quy tắc này theo D-05, D-06 và D-07 ở [00 Quyết định](00_decisions.md), đều **Đã chốt**.
* Kết quả cộng vào điểm kỹ năng theo D-15, để chọn bài bổ sung.
* Chấm hoàn toàn bằng code, không gọi LLM. Kết quả đúng hay sai không ảnh hưởng streak (FR-07).
* Mọi ví dụ dùng gói ở mục 3. Dữ liệu gửi và nhận ở [04, mục 2.2](04_api_contract_ux_flows.md).
* Code ở `backend/src/quest/grading.py`. Đã có ôn từ (8.1) và Kiểm tra (8.3); nghe chép (8.2) chờ T-03.

### 8.1. Ôn từ

1. Khi tạo nhiệm vụ, server lấy nghĩa của từ cần ôn, thêm nghĩa của 3 từ khác chọn ngẫu nhiên **trong gói chứa từ đó**, rồi xáo trộn. Mỗi lựa chọn lưu cả bản Anh và bản Việt, nên đổi ngôn ngữ không đổi thứ tự. Từ cần ôn có thể thuộc gói trước, không phải gói đang học. Ngày Tái đồng bộ và ngày chỉ ôn từ lấy đủ 3 thẻ theo D-12.
2. Bốn lựa chọn, thứ tự và đáp án được lưu trong `steps_json`. Lần mở sau đọc lại, không tạo mới. Đáp án không bao giờ gửi cho client trước khi nộp.
3. Client gửi `option_id`, server so với đáp án đã lưu. Đúng thì gọi FSRS với `Good`, sai thì `Again`.
4. Chấm xong thì hiện đáp án và `source_sentence`.

Ví dụ, thẻ *absorb* ở chế độ tiếng Việt có bốn lựa chọn: mật độ · hấp thụ · sự thông gió · đảo nhiệt.

| Người học chọn | Kết quả | FSRS |
| --- | --- | --- |
| hấp thụ | Đúng | `Good` |
| mật độ | Sai | `Again` |

### 8.2. Nghe chép

Mỗi câu chấm riêng. Một câu **đúng** khi đạt cả hai điều kiện:

1. Số từ sai, thiếu và thừa cộng lại không quá 1, hoặc không quá 2 nếu câu gốc dài hơn 15 từ.
2. Từ mục tiêu nào của gói có trong câu gốc thì cũng phải có trong câu chép, **đúng dạng trong câu gốc**. Câu gốc là *absorb* mà chép *absorbs* thì không đạt, dù *absorbs* có trong `accepted_forms`.

`tokenize` và `words_hit` lấy nguyên từ D-07. `target_forms` là tất cả `accepted_forms` của 12 từ trong gói. Đoạn code dưới đã qua `mypy --strict` và chạy đúng với mọi ví dụ trong bảng.

```python
def align(want: list[str], got: list[str]) -> tuple[list[int], list[str]]:
    """Căn hai câu theo khoảng cách sửa nhỏ nhất.
    Trả về vị trí từ sai hoặc thiếu trong want, và các từ viết thừa trong got."""
    n, m = len(want), len(got)
    d = [[i + j for j in range(m + 1)] for i in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i][j] = min(
                d[i - 1][j] + 1,
                d[i][j - 1] + 1,
                d[i - 1][j - 1] + (want[i - 1] != got[j - 1]),
            )
    wrong: list[int] = []
    extra: list[str] = []
    i, j = n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and d[i][j] == d[i - 1][j - 1] + (want[i - 1] != got[j - 1]):
            i, j = i - 1, j - 1
            if want[i] != got[j]:
                wrong.append(i)
        elif i > 0 and d[i][j] == d[i - 1][j] + 1:
            i -= 1
            wrong.append(i)
        else:
            j -= 1
            extra.append(got[j])
    return wrong[::-1], extra[::-1]


def grade_sentence(
    source: str, answer: str, target_forms: Iterable[str]
) -> tuple[bool, list[int], list[str]]:
    """Trả về (đúng hay sai, wrong_at, extra)."""
    want = tokenize(source)
    wrong, extra = align(want, tokenize(answer))
    limit = 2 if len(want) > 15 else 1
    each_form = {form: [form] for form in target_forms}
    targets_ok = words_hit(source, each_form) <= words_hit(answer, each_form)
    # Đổi vị trí từ sau tokenize sang vị trí khi tách câu gốc theo khoảng trắng.
    place = [p for p, piece in enumerate(source.split()) for _ in tokenize(piece)]
    wrong_at = sorted({place[w] for w in wrong})
    return len(wrong) + len(extra) <= limit and targets_ok, wrong_at, extra
```

| Câu gốc | Người học chép | Lệch | Kết quả |
| --- | --- | --- | --- |
| City surfaces absorb more heat than grass. (7 từ) | city surface absorb more heat than grass | 1 từ: *surfaces* | **Đúng** |
| City surfaces absorb more heat than grass. | City surfaces observe more heat than grass. | 1 từ: *absorb* | **Sai**, vì *absorb* là từ mục tiêu |
| At night, the roads slowly release this heat, so a heat island stays warm long after sunset. (17 từ) | At night the roads slowly release the heat, so a heat island stays warm after sunset. | 2 từ: *this*, *long* | **Đúng**, câu dài hơn 15 từ |
| Cùng câu 17 từ | At night the roads slowly release this heat so a hot island stays warm long after sunset | 1 từ: *heat* trong *heat island* | **Sai**, vì cụm *heat island* không còn đủ |

Chấm xong luôn hiện câu gốc và đánh dấu từ sai, kể cả khi câu được tính là đúng. Câu bỏ trống gửi chuỗi rỗng và bị tính là sai.

Khi soạn câu để chép, tránh ba thứ mà `tokenize` không coi là giống nhau: chữ số ("30" và "thirty"), dạng rút gọn ("it's" và "it is"), từ có hai cách viết ("neighbourhood" và "neighborhood").

**Cách nghe** (D-14): người học nghe cả bài một lần, rồi bấm nghe lại từng câu theo `sentence_at` để chép. Không giới hạn số lần nghe lại. Nếu T-03 cho thấy ngày Listening quá 10 phút thì đổi sang điền khuyết (D-14), và phải viết lại mục này.

### 8.3. Câu Kiểm tra

1. Ở v0, mọi câu Kiểm tra đều là chọn một trong `options`. Câu đọc có `payload.passage`, câu nghe có `payload.audio`.
2. `value` người học chọn phải giống hệt `answer.value`.
3. Chấm xong thì hiện đáp án và lời giải thích theo ngôn ngữ đang chọn.

Ví dụ, câu `uh-ck-1` có đáp án `Not Given`.

| Người học chọn | Kết quả |
| --- | --- |
| Not Given | Đúng |
| False | Sai. Hiện đáp án và lời giải thích: đoạn văn không nói gì về giá |

### 8.4. Từ mới

Phần này không chấm đúng hay sai. Nộp bước thì mỗi từ được tạo một thẻ FSRS:

| Từ | Người học bấm | Thẻ tạo với |
| --- | --- | --- |
| *ventilation* | "Đã biết" | `Easy` |
| *density* | Không bấm | `Good` |

Từ bấm "Đã biết" vẫn tính là đã giới thiệu, nên các màn Speaking sau vẫn được yêu cầu dùng từ đó.

### 8.5. Nhận cụm từ mục tiêu

`words_hit` tìm đúng chuỗi từ liền nhau, đúng thứ tự. Bảng này dùng cụm *heat island* ở mục 3 và phải có trong test của `words_hit`.

| Bản chép lời | Tính là đã dùng? |
| --- | --- |
| Our city is a heat-island, really. | Có |
| “Heat islands” are getting hotter. | Có |
| The heat island’s centre is the hottest part. | Có |
| It is an island of heat. | Không, sai thứ tự |
| The heat on this island is terrible. | Không, hai từ không liền nhau |

---

## 9. Nhật ký thay đổi

**Bản 3 (Jan 1, 2027)**

* Theo [00 Quyết định](00_decisions.md): D-05, D-06, D-07 và D-11, đều đang là Đề xuất.
* Từ mục tiêu có thể là cụm nhiều từ; `accepted_forms` so bằng `tokenize` (mục 1.1, 3, V-04).
* `schema_version` lên 3: thêm `source_sentence` cho mỗi từ mục tiêu. Bản 2 yêu cầu câu gốc ở mục 1.2 nhưng JSON chưa có chỗ ghi.
* Thêm V-09 đến V-15. V-01 đến V-08 giữ nguyên, riêng V-04 ghi rõ cách so.
* Không dùng `edge-tts` cho audio bài nghe khi chưa đọc điều khoản (mục 5).
* Bộ mẫu G0 thêm ca cụm từ và ca dấu câu (mục 7).
* Thêm mục 8: quy tắc chấm ôn từ, nghe chép, Kiểm tra và từ mới, kèm ví dụ.
* Sau khi kiểm tra chéo: thêm `sentence_at` cho bài nghe (D-14, V-14), cách lấy đủ 3 thẻ (D-12) và cách cộng điểm kỹ năng (D-15).
* Theo tài liệu 05: thêm phương án điền khuyết nếu ngày Listening quá 10 phút (mục 8.2).
* Hai ngôn ngữ (D-16): `schema_version` lên 4, thêm bản `_en` cho nghĩa, tên màn, vai, gợi ý và lời giải thích; thêm V-16.
* Chủ dự án duyệt D-05, D-06, D-07, D-11 và D-14. Ghi rõ cách khai báo bài bổ sung (D-23, V-17) và nơi đặt gói. `schema_version` vẫn là 4, vì chưa có gói nào được soạn.
* T-08 (một phần): ôn từ và câu Kiểm tra đã có code. Khi tạo lựa chọn, code cũng tự bỏ từ trùng nghĩa với đáp án, như V-09.
* Audio bài nghe tạo bằng Kokoro (D-11, Q-08). Thêm `audio.json`, `packs/make_audio.py` và hai giá trị của `type` cho câu Kiểm tra (mục 3, 5). Thêm trang làm thử vào quy trình duyệt (mục 6).
* T-09: thêm V-18, nói rõ hơn V-07, và mô tả hai lệnh `packs` (mục 4).
