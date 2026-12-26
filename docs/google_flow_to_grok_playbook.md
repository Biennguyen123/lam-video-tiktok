# Playbook Chuẩn: Google Flow → Cắt 9:16 Sạch Logo → Grok Telegram (`@GrokKian_bot`)

Tài liệu này đúc kết toàn bộ **kinh nghiệm thực chiến** để bất kỳ AI hay người vận hành nào cũng tạo ra ảnh chuẩn **1 khung hình `9:16` (`1080×1920`)**, không dính ảnh ghép nhiều ô, không dính logo ngôi sao Google Flow và không bị Google Flow chặn vì thao tác giống bot.

---

## 1. Hiểu đúng: Khi nào dùng App `khunghinh_storyboard_v4` vs Google Flow Native?

- **Khi bạn tự thao tác trên Chrome:** Dùng thẳng app **`khunghinh_storyboard_v4`** (`2 SOLO + 4 ACT + 5 MOD = 11 ảnh`), vì app đã khóa sẵn prompt 1 khung đơn, bỏ dải sàn 20% và có nút `✨ AI Tự điền từ ảnh sản phẩm`.
- **Khi để AI trình duyệt tự chạy trên Antigravity:** Giao diện `/tool/...` nằm trong khung nhúng chéo nguồn (`*.scf.usercontent.goog`) mà trình duyệt tự động bị chặn thao tác bên trong. Vì vậy AI sẽ chạy trực tiếp trên **trang project gốc `flow.google.com/project/<id>`** (chế độ `Hình ảnh`, `9:16`, `Nano Banana 3`, `2K`, `x3`, `0 tín dụng`).
- **Quy tắc sống còn khi dùng Flow Native:**
  - Chỉ **tải ảnh vào `Thư viện`** trước 1 lần (do trình duyệt tự động bị chặn `setInputFiles` trên `*.google.com`).
  - Trong mỗi prompt, **tuyệt đối KHÔNG liệt kê nhiều bối cảnh cùng lúc** (ví dụ: cấm viết *"studio shot, close-up, and open interior"* hay *"campus, coffee shop, and bedroom"* trong 1 prompt — nếu viết vậy Nano Banana 3 sẽ tự ghép thành **ảnh chia 3 ô dọc/ngang**!).

---

## 2. Quy tắc "Khóa 1 Khung Hình Đơn" (Chống Dính Collage / Split-Screen)

Mọi prompt gửi lên Google Flow **BẮT BUỘC** mở đầu và kết thúc bằng ràng buộc 1 khung duy nhất:

```text
ONE single full-frame vertical 9:16 photograph (NOT a collage, NOT a split-screen, NOT a grid, NOT multi-panel, NO borders, NO frames). Describe ONLY ONE single camera shot and ONE single setting.
...
Ignore all phone UI, price banners, badges, and marketing text from the screenshot. Keep the exact physical product 100% consistent. Photorealistic smartphone photo, natural daylight, subject centered in the safe middle zone (away from bottom 35% and right edge). ZERO text, ZERO watermarks, ZERO logos.
```

- **Đúng (1 cảnh / 1 prompt):** *"ONE single full-frame 9:16 photograph of the young Vietnamese woman from be nho- v4.png standing in a sunny modern cafe wearing the exact black PU handbag..."*
- **Sai (dễ bị chia 3 ô):** *"Show studio tabletop, close-up stitching, and open interior..."* → **Hỏng khi nạp vào Grok Telegram!**

---

## 3. Quy tắc Nhịp Nghỉ Chống Chặn Bot trên Google Flow (Anti-Bot Pacing)

Để bảo vệ tài khoản Google Flow PRO khỏi bị nghi là bot hoặc giới hạn tốc độ:

1. **Giữa 2 lần bấm `Bắt đầu tạo`:** Đợi lượt trước hoàn tất hẳn, sau đó **nghỉ ngẫu nhiên `15 – 25 giây`** trước khi gửi prompt kế tiếp.
2. **Giữa 2 sản phẩm khác nhau:** **Nghỉ `45 – 60 giây`**.
3. **Giới hạn mỗi lô (batch):** Chạy tối đa **`3 sản phẩm / lô`**, sau đó **DỪNG** xuất contact sheet kiểm tra chất lượng bằng mắt trước khi chạy lô tiếp theo.
4. **Không mở nhiều tab chạy song song** trên cùng 1 tài khoản Flow.
5. Nếu xuất hiện cảnh báo tốc độ / lỗi 429 / CAPTCHA: **Dừng ngay**, không spam retry liên tiếp.

---

## 4. Quy tắc Hậu Kỳ Ảnh Trước Khi Đưa Vào Grok Telegram (`@GrokKian_bot`)

Mọi ảnh tải về từ Google Flow (kể cả bản `2K`) đều có **biểu tượng ngôi sao nhỏ ở góc dưới phải**. Nếu đưa thẳng vào Grok, video có nguy cơ giữ lại vệt logo hoặc sai tỉ lệ.

**Checklist bắt buộc trước khi gửi sang `@GrokKian_bot`:**
1. **Cắt bỏ `14%` cạnh đáy** (xóa sạch ngôi sao góc dưới phải của Flow) rồi **center-crop / resize chuẩn `1080×1920` (tỉ lệ `9:16`)**. Có thể dùng `scripts/smart_crop_and_review.py` hoặc script Pillow chuẩn hóa về `1080×1920`.
2. **Kiểm tra bằng Contact Sheet:**
   - Đủ **1 khung hình duy nhất** (0 ảnh chia 2/3/4 ô, 0 viền trắng giữa ảnh).
   - Giữ đúng **100% phom dáng sản phẩm** (màu sắc, dây, nắp, vòi, logo gốc).
   - Giữ đúng **100% gương mặt `be nho- v4.png`** trên các ảnh người mẫu (`BeNho_01..`).
   - Không còn chữ rác, không còn giá đỏ TikTok Shop, không còn ngôi sao góc dưới phải.
3. **Kịch bản ghép cặp:** Chạy QA (`qa_check_lines()`) đạt **`0 cảnh báo`** (mỗi clip `55–72` từ thuần chữ tiếng Việt, không số `0-9`, không emoji).

---

## 5. Quy tắc Đưa Lên Grok Telegram (`@GrokKian_bot`)

- Mỗi clip 15s gửi đúng **4 ảnh đơn `1080×1920`** (`3 ảnh SP/hành động` + `1 ảnh Bé Nhỏ v4 Last Frame`).
- Không bao giờ dùng chung 1 prompt có nhiều khung ảnh; mỗi clip `X-1` / `X-2` phải có đường dẫn ảnh sạch riêng đã xác nhận tồn tại trên ổ đĩa.
- Dùng `video-bot-tele/scripts/export_excel_jobs.ps1` (luồng `V2-OK`) hoặc `scripts/storyboard_job_exporter.py` (luồng `Storyboard-Auto`) để tự tính `max_pair + 1`, tuyệt đối không ghi đè video cũ.
