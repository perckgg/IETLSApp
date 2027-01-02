# 01. Product Spec — Trợ lý ôn IELTS "Nhiệm vụ Hệ thống"

Dec 31, 2026 · @Khang Hoang · Cập nhật Jan 1, 2027 (bản 3)

Bộ tài liệu: [00 Quyết định](00_decisions.md) · **01 Product** (file này) · [02 Architecture](02_system_architecture.md) · [03 Content](03_content_pedagogy_spec.md) · [04 API & UX](04_api_contract_ux_flows.md) · [Triển khai](../../DEPLOYMENT_PLAN.md)

## 1. Tóm tắt sản phẩm

Đây là **Web App (Mobile-first / PWA)** luyện thi IELTS theo cơ chế **hai tốc độ (Giữ nhịp + Luyện sâu)**, khoác lớp vỏ **"Nhiệm vụ Hệ thống"**, với **Game Speaking ghi âm theo lượt, AI góp ý** làm mũi nhọn khác biệt.

* **Giữ nhịp (ưu tiên Mobile, 5–10 phút/ngày):** mỗi ngày giao đúng một `[NHIỆM VỤ HẰNG NGÀY]` để giữ streak, không dồn nợ.
* **Luyện sâu (ưu tiên Desktop, 15–45 phút):** người học tự mở `[PHÓ BẢN TỰ DO]` xoay quanh chủ đề và từ vựng đang học.

Sản phẩm đi theo hai giai đoạn:

* **v0** chỉ có phần Giữ nhịp, dùng để trả lời một câu hỏi: người từng bỏ dở có giữ được nhịp 14 ngày không?
* **v1** thêm Luyện sâu, Rank và gói trả phí, **chỉ làm khi v0 đạt** (mục 9).

### Bảng quyết định

Mã D-xx trỏ tới [00 Quyết định](00_decisions.md). Hai file nói khác nhau thì file 00 đúng. D-01 đến D-25 đều Đã chốt.

| Quyết định | Nội dung | Giai đoạn | Trạng thái |
| --- | --- | --- | --- |
| Nền tảng | Web App (Mobile-first / PWA), một codebase cho Mobile và Desktop | v0 | Đã chốt |
| Cấu trúc học | **Lõi + Tự do**: v0 làm Lõi, v1 thêm Tự do | v0 / v1 | Đã chốt |
| Lớp vỏ Hệ thống | v0: lời thoại, Lá chắn Bảo hộ, Tái đồng bộ. v1: Bảng trạng thái, Rank E–S | v0 / v1 | Đã chốt |
| Mũi nhọn Speaking | Ghi âm theo lượt, AI góp ý, không dùng Realtime Voice | v0 | Đã chốt |
| Kỳ thi | Chỉ IELTS | v0 | Đã chốt |
| Điều kiện giữ streak | **Nộp hợp lệ** là giữ streak. **Đạt** chỉ để qua ải | v0 | Đã chốt |
| Database | PostgreSQL ngay từ v0, không dùng SQLite (D-01) | v0 | Đã chốt |
| Nơi chạy thật | Một VPS CloudFly chạy Docker Compose, gồm cả PostgreSQL; backup lên Cloudflare R2 (D-09) | v0 | Đã chốt |
| Đăng nhập | Vào server Discord bằng link mời, rồi đăng nhập app bằng Discord. Chỉ thành viên server đăng nhập được (D-03) | v0 | Đã chốt |
| Kênh nhắc học | Bot Discord nhắn riêng, kèm link mở thẳng nhiệm vụ (D-03). Web Push để v1 | v0 | Đã chốt |
| Ngôn ngữ | App mặc định tiếng Anh, có chế độ tiếng Việt. Bài đọc, audio và đề Speaking luôn là tiếng Anh (D-16) | v0 | Đã chốt |
| Gợi ý khi nói | Bấm mới hiện, theo ngôn ngữ đang chọn | v0 | Đã chốt |
| Thứ tự mở | Thử kín 3–5 người, đạt cổng G0 và G1; rồi Beta 20–30 người; rồi mới mở đăng ký công khai (D-10) | v0 / v1 | Đã chốt |
| Mô hình kiếm tiền | Hybrid Freemium | v1 | **Giả thuyết** |

---

## 2. Đối tượng mục tiêu & Stakeholders

### 2.1. Người dùng mục tiêu

* **Nhóm mũi nhọn (ưu tiên số 1):** sinh viên năm 3–4 và người mới đi làm (**18–27 tuổi**), quen văn hóa game/truyện hệ thống. Họ cần IELTS để ra trường, xin học bổng hoặc chuyển việc; hay bỏ dở vì bận và ngại tự luyện nói một mình.
* **Nhóm mở rộng:** người đi làm (**28–35 tuổi**) tự ôn nghiêm túc, dùng chế độ **Tối giản**.
* **Ngoài phạm vi:** trẻ em, người lớn tuổi học giao tiếp cơ bản, người chỉ cần viết email, người cày đề cấp tốc 1–2 tuần trước ngày thi.

### 2.2. Bản đồ Stakeholders

| Nhóm | Cụ thể | Mối quan tâm chính | Giai đoạn |
| --- | --- | --- | --- |
| **Chủ sản phẩm & Kỹ thuật** | Product Owner / Dev | Hệ thống gọn, trần chi phí AI, tỷ lệ giữ chân (M1, M2) | v0 |
| **Người thử** | Chủ dự án và 3–5 người thuộc nhóm mục tiêu | Học nhanh, không áp lực | v0 |
| **Biên soạn & duyệt nội dung** | Chủ dự án (v0) → CTV / giáo viên IELTS (v1) | Đáp án đúng, sạch bản quyền | v0 |
| **Nhà cung cấp công nghệ** | Gemini API, CloudFly, Cloudflare R2, Discord | Độ trễ audio, đường truyền quốc tế buổi tối, biến phí mỗi người dùng | v0 |
| **Người dùng Free / Pro** | Người học trả phí hoặc không | Phản hồi sát lỗi thật, giá xứng đáng | v1 |
| **Đối tác phân phối** | Giáo viên tự do, trung tâm nhỏ, admin cộng đồng | Giao bài 10 phút/ngày cho học viên | Sau v1 |

---

## 3. Nguyên tắc thiết kế cốt lõi

Tính năng vi phạm một nguyên tắc dưới đây thì không làm.

1. **Không dồn nợ.** Không bao giờ hiện tổng số từ hay bài quá hạn. Mỗi phiên lấy tối đa 3 từ ôn.
2. **Nhân văn thay vì trừng phạt.** Lỡ nhịp không bị trừ hạng. Mỗi tuần có 2 `[Lá chắn Bảo hộ]`; bỏ từ 2 ngày liên tiếp thì nhận `[Nhiệm vụ Tái đồng bộ]` dài 2 phút. Hệ thống không bao giờ đăng streak, ngày lỡ hay kết quả của ai lên kênh chung.
3. **Nộp là giữ nhịp, đạt mới qua ải.** AI chấm sai không bao giờ làm mất streak.
4. **Paywall không bao giờ chặn nhiệm vụ hằng ngày**, kể cả khi nhiệm vụ đó là Speaking.
5. **Dạy trước, đòi sau.** Chỉ yêu cầu dùng những từ đã giới thiệu trong gói tính đến hôm đó.
6. **Luật quyết định, LLM góp ý.** Code đếm từ, đo thời lượng, chọn nhiệm vụ. LLM chép lời, xét đủ ý và nêu một lỗi.
7. **Thưởng theo năng lực thật.** Rank (v1) không tính theo điểm danh.
8. **Nói thật về tác dụng.** Không dự đoán band, không hứa tăng band. 10 phút/ngày chỉ xây thói quen; muốn tăng band cần thêm phần Luyện sâu.
9. **Kiểm soát biến phí AI.** Mọi lệnh gọi AI đều ghi vào ledger và có trần theo ngày.

---

## 4. Phạm vi

### 4.1. Trong v0

* `[NHIỆM VỤ HẰNG NGÀY]` với Listening, Speaking, Kiểm tra và bài bổ sung.
* Bài đọc chia nhỏ theo ngày để giới thiệu từ mới; ôn từ bằng FSRS.
* Speaking Quest theo kịch bản đã duyệt, AI góp ý một lỗi mỗi lượt.
* Lá chắn Bảo hộ, Nhiệm vụ Tái đồng bộ, tạm dừng.
* Server Discord để mời, đăng nhập, nhắc học bằng tin nhắn riêng, thông báo và hỗ trợ.
* Hai gói chủ đề, một mức độ khó.
* Chạy thật cho người thử: HTTPS, PostgreSQL, backup đã khôi phục thử, cảnh báo khi hệ thống dừng.
* Giao diện tiếng Anh và chế độ tiếng Việt.

**Chấp nhận thiếu:** v0 không có Writing và Reading dài. Điều này chấp nhận được vì v0 kiểm chứng thói quen, không kiểm chứng việc tăng điểm.

### 4.2. Trong v1, chỉ khi v0 đạt

* `[PHÓ BẢN TỰ DO]`: Reading 250–400 từ, Writing, Full Listening.
* Bảng Trạng Thái, Rank E–S, `[NHIỆM VỤ ẨN]`, Thẻ Trạng Thái để chia sẻ.
* Bài xếp mức và nhiều độ khó. v0 chỉ có một mức nên xếp mức chưa có tác dụng.
* Gói Pro, Web Push, đăng ký công khai.

### 4.3. Không làm

* Chấm band Speaking/Writing, Realtime Voice API, nhận xét phát âm từng âm khi chưa đo độ tin cậy.
* TOEIC, TOEFL, SAT.

---

## 5. Cơ chế "Nhiệm vụ Hệ thống"

### 5.1. `[NHIỆM VỤ HẰNG NGÀY]` (v0)

| Phần | Nội dung | Thời lượng |
| --- | --- | --- |
| Ôn từ | Tối đa 3 từ đến hạn theo FSRS, mỗi từ chọn nghĩa đúng trong 4 lựa chọn | ~1 phút |
| Từ mới | Đọc một đoạn ngắn của bài báo trong gói, học 2–3 từ. Có nút "Đã biết" | ~2 phút |
| Thử thách | Listening, Speaking, Kiểm tra hoặc bài bổ sung | ~5–6 phút |

Mỗi gói là một chu kỳ 7 nhiệm vụ: **Listening → Speaking → Listening → Speaking → Speaking → Kiểm tra → Bổ sung**. Lỡ ngày nào thì hôm sau làm tiếp đúng nhiệm vụ đang chờ. Phần từ mới có ở 5 nhiệm vụ đầu.

Nộp xong bước cuối thì hiện `[HOÀN THÀNH]`, cộng streak và đóng khung. Hệ thống không mời học thêm.

### 5.2. `[ẢI SPEAKING]` (v0)

Thuật ngữ dùng thống nhất trong cả bộ tài liệu:

* **Lượt (turn):** một lần trả lời một câu hỏi, ghi âm **30–90 giây**.
* **Màn (quest):** 2 lượt trong cùng một tình huống.
* Mỗi gói có 3 màn lõi và 1 màn bổ sung.

Điều kiện đạt một lượt:

1. **Phá giáp:** dùng đủ số từ mục tiêu yêu cầu. Code đếm trên bản chép lời.
2. **Qua lượt:** trả lời đủ ý yêu cầu. LLM xét và phải trích câu làm bằng chứng.

Tốc độ nói (từ/phút) chỉ hiển thị tham khảo, chưa phải điều kiện đạt. Chưa đạt thì chỉ ra **1 lỗi quan trọng nhất**. Người học có thể thử lại tối đa 2 lần hoặc đi tiếp ngay.

### 5.3. Rank, nhiệm vụ ẩn và Bảng Trạng Thái (v1)

* Chỉ số tính Rank: *Từ vựng thực chiến, Độ trôi chảy, Độ chính xác*. *Độ bền* hiển thị riêng dưới dạng streak, không cộng vào Rank.
* Rank khởi điểm lấy từ bài xếp mức, không mặc định là E.
* Công thức và ngưỡng E → S chốt sau khi có dữ liệu v0 (câu hỏi mở Q-04).
* Giao diện phải ghi rõ Rank không tương đương band IELTS.

### 5.4. Chế độ giao diện

Mặc định dùng giọng *Hệ thống*; có nút chuyển sang *Tối giản*. Hai chế độ chỉ khác lời thoại, không khác tính năng.

### 5.5. Ngôn ngữ (D-16)

App mặc định tiếng Anh. Chế độ tiếng Việt đổi lời thoại, nghĩa của từ, gợi ý, lời giải thích, góp ý và lời nhắc; phần luyện tập vẫn là tiếng Anh. Ngôn ngữ và giọng *Hệ thống* / *Tối giản* chọn riêng.

Bộ tài liệu này viết bằng tiếng Việt. Tên hiện trên app ở chế độ tiếng Anh (đề xuất):

| Trong tài liệu, và ở chế độ tiếng Việt | Ở chế độ tiếng Anh |
| --- | --- |
| `[NHIỆM VỤ HẰNG NGÀY]` | `[DAILY QUEST]` |
| `[HOÀN THÀNH]` | `[QUEST COMPLETE]` |
| `[ẢI SPEAKING]` | `[SPEAKING GATE]` |
| `[Lá chắn Bảo hộ]` | `[Shield]` |
| `[Nhiệm vụ Tái đồng bộ]` | `[Resync Quest]` |
| `[PHÓ BẢN TỰ DO]` (v1) | `[FREE DUNGEON]` |
| `[NHIỆM VỤ ẨN]` (v1) | `[HIDDEN QUEST]` |
| Bảng Trạng Thái (v1) | Status Window |
| Hệ thống / Tối giản | System / Minimal |
| Phá giáp | Armor Break |
| Màn / Lượt | Stage / Turn |
| Đi tiếp / Thử lại | Continue / Try again |
| Gõ thay vì nói | Type instead |
| Đã biết | I know this |

---

## 6. Giả thuyết Freemium (v1)

Chưa có bằng chứng người dùng sẽ trả tiền khi đã có chatbot miễn phí. Bảng dưới là giả thuyết để kiểm chứng, không phải cam kết.

| Hạng mục | Free | Pro |
| --- | --- | --- |
| Nhiệm vụ hằng ngày, **gồm cả Speaking trong đó** | Không giới hạn | Không giới hạn |
| Phó bản chấm tự động (Reading, Listening) | Không giới hạn | Không giới hạn |
| Speaking ngoài nhiệm vụ hằng ngày | 3 màn/tuần | Mở toàn bộ, trần 20 lượt/ngày |
| Writing AI | 1 lượt góp ý/tuần | Sửa câu, góp ý lập luận và cấu trúc |
| Lá chắn Bảo hộ | 2/tuần | 2/tuần |
| Giọng đọc bài nghe (D-11) | Kokoro: giọng Anh, Mỹ | Gemini: thêm nhiều độ tuổi và giọng Úc |

* **Hệ quả chi phí:** mỗi người dùng Free tốn khoảng $0,11/tháng tiền AI (cách tính ở [02, mục 6](02_system_architecture.md)). Khoản này phải nằm trong ngân sách, không chỉ biến phí Pro.
* **Cách kiểm chứng:** đếm số người **thật sự thanh toán** ở một mức giá cụ thể. Lượt bấm xem trang giá chỉ là tín hiệu phụ.

---

## 7. User Stories & Acceptance Criteria

### US-01. Khởi tạo nhanh (v0)

* **Given** đã vào server Discord bằng link mời, **when** bấm "Đăng nhập bằng Discord" trong app, **then** vào được app; lần đầu thì mở màn hình cài đặt ban đầu.
* **Given** chưa vào server hoặc đã rời server, **when** đăng nhập, **then** app báo cần được mời vào server và bảo liên hệ người đã mời. App không hiện link mời.
* **Given** mở app lần đầu, **then** giao diện là tiếng Anh, và thấy ngay nút đổi sang tiếng Việt từ màn hình đăng nhập.
* **Given** đang làm dở nhiệm vụ, **when** đổi ngôn ngữ, **then** tiếp tục đúng bước đang dở, đề và thứ tự lựa chọn không đổi.
* **Given** đang ở cài đặt ban đầu, **when** chọn giờ nhắc, thói quen để gắn việc học và giao diện, **then** nhận ngay `[NHIỆM VỤ HẰNG NGÀY]` đầu tiên.
* **Given** ngày đăng ký (ngày xong cài đặt ban đầu), **when** chưa làm xong, **then** ngày đó không tính là lỡ và không trừ Lá chắn.
* **Given** đang ở cài đặt ban đầu, **when** bấm "Gửi thử lời nhắc", **then** bot nhắn riêng ngay. Không gửi được thì app chỉ cách bật lại, và vẫn cho vào học.
* **Given** phiên đăng nhập hết hạn, **when** mở app, **then** thấy nút "Đăng nhập lại bằng Discord"; đăng nhập xong thì học tiếp từ chỗ đang dở.

### US-02. Nhiệm vụ hằng ngày không dồn nợ (v0)

* **Given** hôm nay đã có nhiệm vụ, **when** mở app nhiều lần hoặc trên máy khác, **then** luôn thấy đúng nhiệm vụ đó, tiếp tục từ bước đang dở.
* **Given** có 80 từ đến hạn, **when** mở nhiệm vụ, **then** chỉ thấy tối đa 3 từ và không thấy con số 80.
* **Given** một từ đến hạn, **when** ôn, **then** chọn nghĩa đúng trong 4 lựa chọn, hiện theo ngôn ngữ đang chọn; mở lại hay đổi máy vẫn thấy đúng 4 lựa chọn đó.
* **Given** bài nghe chép, **when** câu lệch không quá 1 từ (2 từ nếu câu dài hơn 15 từ) và từ mục tiêu chép đúng, **then** câu được tính là đúng. Người học luôn thấy câu gốc và từ sai.
* **Given** nộp xong bước cuối, **then** hiện `[HOÀN THÀNH]`, cộng streak và không gợi ý học thêm.

### US-03. Vượt ải Speaking (v0)

* **Given** đang ở một lượt, **when** ghi âm 30–90 giây và gửi, **then** nhận kết quả từng điều kiện và tối đa 1 gợi ý sửa.
* **Given** đã nộp hợp lệ nhưng **chưa đạt**, **then** lượt vẫn tính là đã làm, streak không bị ảnh hưởng, và có thể thử lại hoặc đi tiếp.
* **Given** AI lỗi hoặc quá 15 giây, **then** báo "chưa chấm được" và vẫn tính là đã nộp.
* **Given** mất mạng khi gửi, **when** bấm "Gửi lại", **then** không phải ghi âm lại và không bị tính hai lần.
* **Given** không tiện nói, **when** chọn "Gõ thay vì nói", **then** trả lời bằng chữ và vẫn tính là đã nộp.

### US-04. Đồng bộ Mobile – Web (v1)

* **Given** đã xong nhiệm vụ trên điện thoại, **when** mở web trên máy tính, **then** streak đã cập nhật và `[PHÓ BẢN TỰ DO]` hiện đúng chủ đề, từ vựng vừa học.

### US-05. Lá chắn Bảo hộ & Tái đồng bộ (v0)

* **Given** lỡ 1 ngày đã được giao và còn Lá chắn, **then** trừ 1 Lá chắn, giữ streak.
* **Given** bỏ từ 2 ngày liên tiếp, **then** nhiệm vụ kế tiếp là `[Nhiệm vụ Tái đồng bộ]` (3 từ, khoảng 2 phút). Xong thì hôm sau trở lại chu kỳ.
* **Given** bỏ từ 2 ngày liên tiếp nhưng chưa học từ nào, **then** nhận nhiệm vụ bình thường đang chờ, vì chưa có gì để ôn (D-12).
* **Given** đang tạm dừng, **then** không trừ Lá chắn và không tính là lỡ.

### US-06. Hạn mức Free/Pro (v1)

* **Given** Free đã hết 3 màn Speaking ngoài nhiệm vụ, **when** mở màn thứ 4, **then** thấy rõ hạn mức và lựa chọn nâng cấp.
* **Given** Free đã hết hạn mức, **when** nhiệm vụ hằng ngày là Speaking, **then** vẫn làm và được chấm bình thường.

### US-07. Được nhắc đúng lúc (v0)

* **Given** đến giờ đã chọn, **then** bot Discord nhắn riêng lời nhắc kèm link mở thẳng nhiệm vụ.
* **Given** sau 3 giờ chưa nộp bước nào (D-19), **then** nhắc thêm đúng 1 lần, kèm thói quen đã chọn.
* **Given** người học đã tắt tin nhắn riêng hoặc rời server, **when** bot không gửi được, **then** app hiện hướng dẫn bật lại và chủ dự án được báo. Nhiệm vụ hôm đó vẫn mở được trong app.
* **Given** server có kênh chung, **then** không tin nào của hệ thống ở đó nêu streak, ngày lỡ hay kết quả của một người học.

### US-08. Kiểm soát dữ liệu cá nhân (v0)

* **Given** lần đầu ghi âm, **then** phải đồng ý với thông báo rằng giọng nói được gửi tới Google Gemini để phân tích và không lưu file.
* **Given** màn hình xin đồng ý, quyền riêng tư hoặc xóa tài khoản, **then** có nút đổi ngôn ngữ ngay trên đầu.
* **Given** không đồng ý, **then** vẫn học được bằng cách gõ.
* **Given** chọn gõ, **then** thấy ngay dưới ô gõ rằng câu trả lời cũng được gửi tới Google Gemini để chấm (D-21).
* **Given** yêu cầu xóa, **then** dữ liệu cá nhân trong database đang chạy bị xóa trong 24 giờ. Bản sao trong backup không xóa riêng được, mà tự hết hạn trong tối đa 7 ngày tiếp theo.
* **Given** đang đọc thông báo quyền riêng tư hoặc màn hình xóa, **then** thấy rõ cả hai mốc trên, và biết rằng việc xóa không gồm dữ liệu đã gửi cho Google và các lời nhắc cũ trong Discord.

### US-09. Kiểm soát chất lượng học liệu (v0)

* **Given** gói chưa duyệt, **then** không bao giờ được giao cho người học.
* **Given** gói thiếu nguồn, license, đáp án, hoặc đòi từ chưa dạy, **when** chạy lệnh kiểm tra, **then** bị từ chối kèm vị trí lỗi.

---

## 8. Yêu cầu

### 8.1. Yêu cầu chức năng v0

| ID | Yêu cầu | Story | Ưu tiên |
| --- | --- | --- | --- |
| FR-01 | Đăng nhập bằng Discord, chỉ nhận thành viên server (D-03, D-04); lưu giờ nhắc, múi giờ, thói quen neo, giao diện; gửi thử lời nhắc | US-01 | Must |
| FR-02 | Mỗi người dùng có tối đa một nhiệm vụ cho mỗi ngày theo múi giờ của họ | US-02 | Must |
| FR-03 | Nhiệm vụ gồm tối đa 3 từ ôn, 2–3 từ mới (nếu có) và một thử thách | US-02 | Must |
| FR-04 | Chọn nhiệm vụ theo thuật toán ở 02, mục 4 | US-02 | Must |
| FR-05 | Speaking chỉ yêu cầu từ đã giới thiệu trong gói tính đến nhiệm vụ đó | US-03 | Must |
| FR-06 | Listening, Kiểm tra và từ vựng được chấm tự động, kèm giải thích đã duyệt. Ôn từ là trắc nghiệm 4 lựa chọn (D-05); nghe chép cho phép sai nhỏ (D-06) | US-02 | Must |
| FR-07 | Nộp hợp lệ là hoàn thành bước; kết quả đạt/chưa đạt không ảnh hưởng streak | US-03 | Must |
| FR-08 | Mỗi lượt Speaking trả về kết quả từng điều kiện và tối đa một gợi ý | US-03 | Must |
| FR-09 | AI lỗi hoặc quá thời gian thì vẫn ghi nhận đã nộp | US-03 | Must |
| FR-10 | Gửi lại cùng một lần nộp không tạo bản ghi, chi phí hay hạn mức thứ hai | US-03 | Must |
| FR-11 | Cho phép gõ thay vì nói | US-03, US-08 | Must |
| FR-12 | Mỗi tuần 2 Lá chắn, không cộng dồn, tự trừ khi lỡ một ngày đã giao | US-05 | Must |
| FR-13 | Bỏ từ 2 ngày liên tiếp thì giao Nhiệm vụ Tái đồng bộ | US-05 | Must |
| FR-14 | Không trả về hoặc hiển thị tổng số từ quá hạn | US-02 | Must |
| FR-15 | Nhắc bằng tin nhắn riêng trên Discord đúng giờ, nhắc lại tối đa một lần; không gửi được thì hướng dẫn trong app và báo chủ dự án (D-03) | US-07 | Must |
| FR-16 | Xin đồng ý trước lần ghi âm đầu tiên | US-08 | Must |
| FR-17 | Xuất và xóa dữ liệu cá nhân; nói rõ với người học mốc xóa và mốc backup hết hạn (D-08) | US-08 | Must |
| FR-18 | Chỉ giao gói đã duyệt; có lệnh kiểm tra và duyệt gói | US-09 | Must |
| FR-19 | Ghi event log và AI ledger đủ để tính M1–M4 và chi phí | Tất cả | Must |
| FR-20 | Tạm dừng và tiếp tục | US-05 | Should |
| FR-21 | Chuyển giao diện Hệ thống / Tối giản | US-01 | Should |
| FR-22 | Giao diện mặc định tiếng Anh, đổi được sang tiếng Việt bất kỳ lúc nào; lời nhắc và góp ý theo ngôn ngữ đã chọn (D-16) | US-01, US-08 | Must |

### 8.2. Yêu cầu chức năng v1

| ID | Yêu cầu | Story |
| --- | --- | --- |
| FR-30 | Phó bản tự do: Reading, Writing, Full Listening theo chủ đề | US-04 |
| FR-31 | Bảng Trạng Thái và Rank theo mục 5.3 | US-04 |
| FR-32 | Nhiệm vụ ẩn, kiểm tra bằng code trên bản chép lời | US-03 |
| FR-33 | Bài xếp mức tối đa 12 câu, dùng để chọn độ khó và Rank khởi điểm | US-01 |
| FR-34 | Hạn mức Free/Pro, không áp dụng cho nhiệm vụ hằng ngày | US-06 |
| FR-35 | Web Push, kèm hướng dẫn cài ra màn hình chính trên iPhone | US-07 |
| FR-36 | AI góp ý Writing | US-06 |

### 8.3. Yêu cầu phi chức năng

| ID | Yêu cầu | Cách kiểm tra |
| --- | --- | --- |
| NFR-01 | Lõi nghiệp vụ là hàm thuần, không phụ thuộc HTTP hay database | Unit test không cần mạng |
| NFR-02 | Khởi động lại hoặc gọi trùng không tạo nhiệm vụ thứ hai | Ràng buộc UNIQUE và test gọi song song trên PostgreSQL thật, không dùng SQLite hay mock |
| NFR-03 | Chấm Speaking có p95 ≤ 8 giây với file 90 giây; ngắt ở 15 giây | Đo thật ở task T-02, chưa xác minh |
| NFR-04 | Lời nhắc lệch giờ hẹn không quá 5 phút | Đối chiếu event log |
| NFR-05 | Không ghi file ghi âm của người học xuống đĩa hay object storage | Review code và test |
| NFR-06 | Giọng nói người dùng chỉ xử lý qua Gemini **paid tier** | Kiểm tra cấu hình khi khởi động |
| NFR-07 | Dữ liệu cá nhân bị xóa khỏi database đang chạy trong 24 giờ, backup hết hạn sau tối đa 7 ngày, và khôi phục backup không làm dữ liệu đã xóa quay lại (D-08) | Test sau khi xóa; kiểm tra không còn bản backup nào quá 7 ngày; khôi phục thử một bản còn chứa tài khoản đã xóa, xóa lại theo danh sách yêu cầu xóa, rồi kiểm tra tài khoản đó không còn |
| NFR-08 | Mỗi FR mức Must có ít nhất một test mang ID của nó | Kiểm tra trong CI |
| NFR-09 | Có type hints đầy đủ | `mypy --strict` trong CI |
| NFR-10 | Database được backup mỗi 6 giờ, mã hóa, lưu trên R2 ngoài VPS, và khôi phục được (D-08). Lần nào backup lỗi thì chủ dự án nhận cảnh báo | Khôi phục bản mới nhất vào một database trống, đăng nhập và mở được nhiệm vụ; ghi lại thời gian khôi phục. Cho backup lỗi một lần để thử cảnh báo |
| NFR-11 | `api` hoặc `scheduler` ngừng, hay không vào được database, thì chủ dự án nhận cảnh báo trong 10 phút (mức đề xuất), kể cả khi cả VPS ngừng | Trước khi mời người thử: tắt từng tiến trình, ngắt database, rồi tắt cả VPS; đo thời gian tới lúc nhận cảnh báo |
| NFR-12 | Mọi chuỗi giao diện và học liệu có đủ bản tiếng Anh và tiếng Việt (D-16) | CI báo lỗi khi thiếu khóa ở một ngôn ngữ; `packs validate` kiểm tra học liệu |

---

## 9. Kiểm chứng

### 9.1. Cổng G0: chất lượng chấm Speaking, trước khi mời người thử

Dùng ít nhất 40 lượt ghi âm của ít nhất 5 người Việt, gắn nhãn tay (cách làm ở [03, mục 7](03_content_pedagogy_spec.md)).

| Phép đo | Ngưỡng đề xuất | Nếu trượt |
| --- | --- | --- |
| Từ hệ thống báo "đã dùng" là đúng | ≥ 95% | Bỏ điều kiện Phá giáp khỏi v0 |
| Từ người học thật sự dùng được hệ thống nhận ra | ≥ 90% | Bỏ điều kiện Phá giáp khỏi v0 |
| Kết luận "đủ ý" khớp người chấm | ≥ 85% | Chỉ hiển thị gợi ý, không kết luận đạt/chưa đạt |

### 9.2. Phép thử 14 ngày (cổng G1)

Chủ dự án và 3–5 người thử, bắt đầu vào một ngày thứ Hai. Kết quả của chủ dự án báo cáo riêng vì đã biết đáp án.

| Chỉ số | Cách tính | Ngưỡng |
| --- | --- | --- |
| **M1. Giữ nhịp** | Số ngày hoàn thành nhiệm vụ trong 14 ngày | ≥ 10 ngày |
| **M2. Quay lại** | Số lần lỡ có hoàn thành nhiệm vụ trong 2 ngày kế tiếp / tổng số lần lỡ | ≥ 60% |
| **M3. Thời lượng** | Trung vị thời gian hoàn thành nhiệm vụ | ≤ 10 phút |
| **M4. Rào cản Speaking** | Tỷ lệ hoàn thành ngày Speaking trừ tỷ lệ hoàn thành ngày Listening | Theo dõi |

* Một chuỗi bỏ liên tiếp tính là một lần lỡ. Lần lỡ không còn đủ 2 ngày để quan sát thì loại khỏi M2.
* Không ai lỡ ngày nào thì M2 coi như đạt.
* M4 âm nhiều nghĩa là Speaking đang làm người học bỏ, cần xem lại trước khi coi đây là mũi nhọn.

### 9.3. Quyết định sau phép thử

| Kết quả nhóm người thử | Quyết định |
| --- | --- |
| Ít nhất một nửa đạt M1, và M2 đạt | **Đi tiếp** sang v1 |
| Chỉ một trong hai đạt | **Sửa** đúng điểm gãy, thử lại một lần |
| Không cái nào đạt | **Dừng**, không xây v1 |

Ngưỡng phải chốt trước khi chạy và không đổi sau khi thấy kết quả. Nhóm thử nhỏ, quen biết và không có đối chứng, nên kết quả chỉ là tín hiệu, không chứng minh app hiệu quả.

---

## 10. Kế hoạch task

Làm theo thứ tự trong danh sách; riêng T-05 được làm song song với Pha 0, vì nó không phụ thuộc kết quả ở đó. Mã task giữ nguyên qua các bản, nên task mới mang số lớn dù đứng trước.

### Pha 0. Gỡ rủi ro, chưa xây app

- [ ] **T-01.** Duyệt các mục còn Đề xuất ở mục 1 và ở [00](00_decisions.md), cùng câu hỏi mở ở mục 12. Ngày 1/1/2027 đã duyệt toàn bộ mục 1 và D-02 đến D-23. Còn lại: câu hỏi mở ở mục 12.
- [ ] **T-19.** Tạo VPS CloudFly, mua tên miền, dựng staging có HTTPS ở tên miền phụ (D-09). Tạo server Discord, ứng dụng Discord, bot, và khai báo redirect OAuth cho staging (D-03). Làm trước T-02, vì trình duyệt trên điện thoại chỉ cho ghi âm ở trang HTTPS. Xong khi một trang thử mở được bằng HTTPS trên iPhone và Android thật.
- [ ] **T-02.** Thử kỹ thuật S-01 đến S-04 (02, mục 8) trên staging. Xong khi có số đo độ trễ thật, và trên cả iPhone lẫn Android đã thử đủ ba bước: mở link từ app Discord, đăng nhập, ghi âm. (NFR-03, NFR-06)
- [ ] **T-03.** Soạn gói chủ đề 1 và tự làm hết 7 nhiệm vụ bằng tay. Bấm giờ trên điện thoại, với ít nhất một người chưa biết đáp án. Xong khi không nhiệm vụ nào quá 10 phút; ngày Listening vượt thì đổi sang điền khuyết (D-14). Ngày 1/1/2027: đã có bản nháp ở `packs/urban-heat-01/`, kèm audio; còn chờ duyệt theo 03, mục 6 và bấm giờ. (FR-03, FR-05)
- [ ] **T-04.** Thu và gắn nhãn bộ mẫu Speaking, chạy cổng G0. (FR-08)

### Pha 1. Lõi nghiệp vụ

- [x] **T-20.** Gắn tag `legacy-reading-coach` cho bản cũ, đẩy tag lên remote, rồi xóa code app cũ (Rust gateway, FastAPI, Next.js, schema Supabase) khỏi nhánh chính. Chỉ xóa code; dữ liệu cũ chờ Q-07. Xong khi lấy lại được bản cũ từ tag.
- [x] **T-05.** Khung repo mới, PostgreSQL, schema, migration bằng Alembic, event log, ledger, CI chạy test trên PostgreSQL thật. Theo D-18 và D-19. Xong khi CI dựng được database trống từ migration. Xong ngày 1/1/2027: CI trên GitHub đạt ngay lần chạy đầu. (FR-19, NFR-02, NFR-08, NFR-09)
- [x] **T-06.** Chọn nhiệm vụ, hoàn thành, chốt ngày, Lá chắn, Tái đồng bộ. (FR-02, FR-04, FR-12, FR-13, NFR-01, NFR-02)
- [x] **T-07.** FSRS, hạn ôn theo ngày (D-17) và giới hạn 3 từ. (FR-03, FR-14)
- [ ] **T-08.** Chấm Listening có dung sai (D-06), Kiểm tra, ôn từ 4 lựa chọn (D-05). Ngày 1/1/2027: xong ôn từ và Kiểm tra; nghe chép chờ T-03, vì có thể đổi sang điền khuyết (D-14). (FR-06)
- [x] **T-09.** Lệnh kiểm tra và duyệt gói. Xong ngày 1/1/2027: `packs validate` và `packs approve` (03, mục 4). Chưa duyệt gói nào. (FR-05, FR-18)

### Pha 2. App

- [ ] **T-10.** Đăng nhập bằng Discord (OAuth), chặn người ngoài server, đăng nhập lại khi phiên hết hạn, cài đặt ban đầu, tạm dừng, đổi giọng giao diện, đổi ngôn ngữ. (FR-01, FR-20, FR-21, FR-22, NFR-12)
- [ ] **T-11.** Màn hình nhiệm vụ hằng ngày trên mobile, gồm phát audio bài nghe (D-20). (FR-02, FR-03, FR-07, FR-14)
- [ ] **T-12.** Ghi âm, gửi lại, gõ thay vì nói (D-21), xin đồng ý. (FR-08, FR-09, FR-10, FR-11, FR-16, NFR-03, NFR-05)
- [ ] **T-13.** Tiến trình `scheduler` (mỗi vòng gọi `run_schedule` của T-06 cho từng người học) và bot Discord nhắn riêng: gửi thử lúc cài đặt, nhắc đúng giờ, nhắc lại một lần, xử lý khi không gửi được và báo chủ dự án (D-22), theo ngôn ngữ người học. (FR-01, FR-15, FR-22, NFR-04)
- [ ] **T-14.** Xuất và xóa dữ liệu, thông báo quyền riêng tư ghi rõ mốc 24 giờ và 7 ngày. (FR-17, NFR-07)
- [ ] **T-15.** Giả lập 14 ngày từ đầu đến cuối bằng đồng hồ giả, tính được M1–M4 từ event log. (FR-19)

### Pha 3. Phép thử

- [ ] **T-21.** Sẵn sàng cho người thật: dựng production có tên miền và database riêng với staging, khai báo redirect OAuth của Discord cho tên miền production, thử khôi phục backup, thử cảnh báo, và đi hết luồng vào server → đăng nhập → nhận lời nhắc → học → xóa tài khoản trên một iPhone và một Android. Xong khi mỗi lần thử có ngày và kết quả ghi lại; chưa xong thì chưa mời ai. (NFR-07, NFR-10, NFR-11)
- [ ] **T-16.** Soạn gói chủ đề 2, mời 3–5 người bằng link mời Discord có giới hạn số lượt và thời hạn.
- [ ] **T-17.** Chạy 14 ngày, không thêm tính năng giữa chừng.
- [ ] **T-18.** Tính chỉ số, phỏng vấn, quyết định theo mục 9.3.

---

## 11. Rủi ro

| Rủi ro | Hậu quả | Cách giảm |
| --- | --- | --- |
| Nhiệm vụ Speaking cần chỗ yên tĩnh | Bỏ ngày Speaking, M1 giảm | Cho gõ thay vì nói (FR-11), theo dõi M4 |
| LLM chép lời sai giọng người Việt | Báo đạt/chưa đạt sai | Cổng G0; kết quả chấm không ảnh hưởng streak |
| Chatbot miễn phí có thêm nhắc lịch và bộ nhớ | Khác biệt hẹp dần | Kiểm chứng nhanh bằng v0 nhỏ |
| Soạn học liệu tốn công hơn viết code | Thiếu bài giữa phép thử | Soạn gói 1 ở Pha 0, chỉ một mức độ khó |
| Học liệu phải có hai ngôn ngữ (D-16) | Soạn và duyệt lâu hơn, dễ lệch nghĩa giữa hai bản | v0 chỉ 2 gói; LLM dịch nháp, người duyệt đọc cả hai bản; `packs validate` chặn gói thiếu |
| Người thử quen biết nên cố gắng hơn thường lệ | Kết quả đẹp hơn thực tế | Ghi rõ giới hạn, thử lại với người lạ trước khi mở rộng |
| Xử lý giọng nói người khác qua bên thứ ba | Nghĩa vụ pháp lý | Xin đồng ý, không lưu file, hỏi người có chuyên môn trước khi mở công khai |
| App và database chung một VPS | VPS hỏng hoặc bị xóa nhầm thì app dừng và mất database trên máy; M1 và M2 bị lệch | Backup mỗi 6 giờ lên R2, khôi phục thử trước khi mời người (NFR-10, T-21), cảnh báo (NFR-11), dựng lại từ image có sẵn. Vẫn có thể mất tới 6 giờ dữ liệu. Ngày chưa giao được bài thì không trừ Lá chắn |
| VPS ở Việt Nam, Gemini và Discord ở nước ngoài | Buổi tối hoặc khi cáp quang biển lỗi, chấm Speaking chậm hay quá hạn, lời nhắc gửi trễ | Đo S-03 lúc 20:00–22:00. Chậm thì rút còn 60 giây hoặc chuyển sang job và polling; hay quá hạn thì chuyển cả bộ sang Singapore (D-09). AI lỗi không ảnh hưởng streak |
| Tự quản trị PostgreSQL | Đầy đĩa, thiếu RAM hoặc quên vá lỗi làm app dừng | Theo dõi đĩa và RAM, giới hạn bộ nhớ từng container, cập nhật image mỗi tháng |
| Người học không nhận được tin nhắn riêng, vì đã tắt hoặc đã rời server | Mất lời nhắc; M1 và M2 bị lệch | Gửi thử lúc cài đặt ban đầu, ghi lại mỗi lần gửi lỗi, hướng dẫn bật lại (FR-15). Khi báo cáo M1 và M2, nêu rõ ai không nhận được lời nhắc |
| Bot mở quá nhiều cuộc trò chuyện riêng thì [Discord có thể giới hạn hoặc chặn](https://docs.discord.com/developers/resources/user#create-dm) | Lời nhắc ngừng với mọi người. Ít đáng lo với 3–5 người, đáng lo khi mở công khai | Mỗi người chỉ mở cuộc trò chuyện một lần rồi dùng lại; có thêm Web Push (FR-35) hoặc email trước khi mở công khai (D-03) |

---

## 12. Câu hỏi mở

- [ ] **Q-01.** Ai là 3–5 người thử, và họ dùng iPhone hay Android?
- [ ] **Q-02.** Người thử có dùng Discord không? Nếu không, thay bằng email ở cả bước mời, bước đăng nhập và bước nhắc (D-03). Khi đó phải sửa US-01, US-07, FR-01, FR-15, T-19, T-02, T-10, T-13 và phần tương ứng ở 02, 04, nên cần trả lời trước T-19.
- [ ] **Q-03.** Ngưỡng ở mục 9 có được duyệt không?
- [ ] **Q-04.** Công thức Rank và ngưỡng E → S (chốt sau v0).
- [ ] **Q-05.** Mức giá Pro để kiểm chứng ở v1.
- [ ] **Q-06.** Dùng tên miền nào? VPS đã chốt CloudFly (D-09). T-19 chờ câu này, và T-02 chờ T-19.
- [ ] **Q-07.** Dữ liệu trong database Supabase cũ cần giữ, xuất ra hay xóa? App cũ không còn ai dùng (chủ dự án xác nhận ngày 1/1/2027).
- [x] **Q-08.** Dùng nhà cung cấp TTS nào cho audio bài nghe (D-11)? Trả lời ngày 1/1/2027: Kokoro cho v0 và bản miễn phí, giọng Gemini cho bản trả phí ở v1.
- [ ] **Q-09.** Trước khi làm giọng Gemini cho bản trả phí (v1): áp dụng cho nhiệm vụ hằng ngày, Phó bản hay cả hai? Lưu file ở đâu, vì audio hiện nằm trong repo công khai và ai có link cũng nghe được (D-20)? Điều khoản Gemini chưa nói rõ về việc phân phối file audio. Mỗi giọng là một file riêng nên cần `sentence_at` riêng.
- [ ] **Q-10.** Người dùng dưới 18 tuổi: [điều khoản Gemini API](https://aistudio.google.com/docs/terms) không cho dùng trong app hướng tới, hoặc có khả năng được dùng bởi, người dưới 18 tuổi. Nhiều người học IELTS là học sinh. Cần quyết định trước khi mời người thử (T-16), vì Speaking dùng Gemini.

---

## 13. Nhật ký thay đổi

**Bản 3 (Jan 1, 2027)**

* Theo [00 Quyết định](00_decisions.md): thêm database, nơi chạy thật, đăng nhập và thứ tự mở vào bảng ở mục 1, kèm trạng thái thật. Đã chốt: PostgreSQL (D-01) và kênh Discord (D-03).
* Mời, đăng nhập và nhắc học chuyển từ Telegram sang Discord (D-03): vào server bằng link mời, đăng nhập bằng Discord, nhắc bằng tin nhắn riêng. Thêm trường hợp phiên hết hạn, chưa vào server và không nhận được tin nhắn riêng (US-01, US-07, FR-01, FR-15).
* Hệ thống không đăng streak, ngày lỡ hay kết quả của ai lên kênh chung (mục 3, US-07).
* Ôn từ là trắc nghiệm 4 lựa chọn; nghe chép cho phép sai nhỏ (US-02, FR-06).
* Xóa dữ liệu ghi rõ hai mốc: 24 giờ với database đang chạy, tối đa 7 ngày với backup (US-08, FR-17, NFR-07).
* Test gọi song song chạy trên PostgreSQL thật (NFR-02). Thêm NFR-10 (backup khôi phục được) và NFR-11 (cảnh báo khi hệ thống dừng).
* Thêm T-19 (VPS, tên miền, staging, ứng dụng Discord), T-20 (bỏ code cũ), T-21 (sẵn sàng cho người thật); sửa T-01, T-02, T-05, T-08, T-10, T-13, T-14, T-16.
* Thêm rủi ro về VPS, đường truyền quốc tế, tự quản trị database và Discord; làm rõ Q-02; thêm Q-06, Q-07.
* Sau khi kiểm tra chéo: app không hiện link mời cho người ngoài server (US-01); người chưa học từ nào không nhận Nhiệm vụ Tái đồng bộ (US-05, D-12).
* Theo tài liệu 05 (CloudFly): chốt VPS CloudFly, PostgreSQL trên VPS và backup lên R2; thêm chặng Beta (D-10) và phương án điền khuyết ở T-03.
* App mặc định tiếng Anh, có chế độ tiếng Việt (D-16): thêm mục 5.5, FR-22, NFR-12.
* Gỡ code app cũ khỏi nhánh chính (T-20).
* Chủ dự án duyệt D-02 đến D-16. Thêm D-17 đến D-23 vào các task liên quan; lời nhắc lần hai xét việc chưa nộp bước nào (US-07); nói rõ câu trả lời gõ cũng gửi tới Gemini (US-08); thêm Q-08.
* Chủ dự án duyệt nốt mục 1 (gồm điều kiện giữ streak và gợi ý khi nói) và D-18 đến D-23; cho làm T-05 song song Pha 0. T-05, T-06 và T-07 đã xong; T-13 ghi rõ gồm cả vòng lặp của `scheduler`. T-11 thêm FR-14, để màn hình và API cũng được kiểm tra là không lộ tổng số từ quá hạn.
* T-08 làm trước phần ôn từ và Kiểm tra; phần nghe chép chờ kết quả T-03.
* Chủ dự án trả lời Q-08 (Kokoro, bản trả phí dùng Gemini) và thêm dòng giọng đọc vào mục 6. Thêm Q-09, Q-10. T-03 có bản nháp gói 1, chưa duyệt.
* T-09 đã xong.
* Ngưỡng ở mục 9 không đổi.
* Jan 2, 2027: chủ dự án duyệt D-24 và D-25, thêm ở 00; phạm vi và task không đổi.

**Bản 2 (Jan 1, 2027)**

* Tách v0/v1; thêm FR, NFR, task, rủi ro và bảng đi tiếp/dừng.
* Freemium chuyển từ Đã chốt sang Giả thuyết; Speaking trong nhiệm vụ hằng ngày không tính vào hạn mức.
* Nộp hợp lệ là giữ streak; đạt chỉ để qua ải.
* Thêm phần từ mới vào nhiệm vụ hằng ngày.
* Chu kỳ thành 7 nhiệm vụ, không còn phụ thuộc ngày thứ Hai.
* Thời lượng ghi âm thống nhất 30–90 giây; thuật ngữ thống nhất là lượt và màn.
* Độ bền không còn cộng vào Rank.
