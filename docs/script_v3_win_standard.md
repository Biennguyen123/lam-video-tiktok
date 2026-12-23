# Chuẩn Viết Kịch Bản Thoại 15s `V3-Win` (Theo Cấu Trúc Video AI Win Kalodata)

Bóc tách trực tiếp từ các video AI doanh thu cao gần đây trên Kalodata (`@shophuongbong97`, `@dungmet5`, `@xinhreviewthat`, `@ho.ha.du`). Áp dụng cho sheet **`V3-Win`** trong `FORM LAM video 15s.xlsx`.

---

## 1. Khác biệt cốt lõi so với `V2-OK`
1. **Bỏ hook rập khuôn "Khoan lướt vội, shop mới mở..."** — người xem nghe là nhận ra quảng cáo ngay. Thay bằng **3 nhóm Hook thực chiến**: *Lợi ích/Combo*, *Kết quả thị giác (Before-After)*, và *Tổng kho xả giá*.
2. **Đưa Neo giá lên GIỮA Phần 1 (giây 6–9)** thay vì dồn xuống cuối Phần 1.
3. **Thay thông số khô bằng tình huống sử dụng cụ thể** (túi xách: *đựng vừa sách vở A4, laptop đi học chính, đi làm, đi chơi*; gia dụng: *đặt góc bếp, dán cửa phòng, dùng bữa cho bé*).
4. **Đổi cách gọi đúng tệp khách:**
   - **Túi xách:** ưu tiên `"các bác ơi"`, `"các chị em mình"`.
   - **Gia dụng:** ưu tiên `"anh chị ơi"`, `"các mẹ"`, hoặc mở trực tiếp bằng câu cảm xúc/hiện trạng.

- **Độ dài & Khớp Ảnh 4 (`Col D` — Đạo diễn cảnh biến hóa):**
  - Trong sheet **`V3-Win`**, `$F$2` và `$E$2` chỉ giữ phần **Quy tắc lõi siêu gọn (~55 từ)** (9:16 dọc, sạch chữ/watermark, 1 giọng nữ Việt 25–30t tự nhiên, khóa sản phẩm Ảnh 1–3).
  - Cột **`D4:D13`** chứa **Đạo diễn cảnh biến hóa riêng cho từng clip `1-1`..`5-2`**, khớp chính xác với loại **Ảnh 4** đi kèm (`Tổng kho`, `POV mở túi/test`, `Đeo ngoài phố/After`) — tránh xung đột giữa chữ prompt và ảnh.
  - Công thức cột `C`: `=$F$2&" 【CẢNH QUAY】 "&D4&" 【ĐỌC NGUYÊN VĂN LỜI THOẠI】 "&B4` (và `$E$2` cho Phần 2).

## 2. Quy tắc kỹ thuật (Giữ chuẩn để `@GrokKian_bot` đọc mượt)
- **Số lượng:** Đúng **5 cặp** = **10 đoạn thoại** (`1-1`, `1-2`, ..., `5-1`, `5-2`).
- **Độ dài:** **60 – 68 từ / đoạn** (giới hạn an toàn `55–72` từ).
- **Chữ thuần:** Không emoji, không gạch đầu dòng, không ký tự đặc biệt. **Tất cả số và đơn vị viết thành chữ tiếng Việt** (`hai trăm nghìn`, `một trăm`, `bốn phẩy bảy sao`, `mười lăm ngày`).
- **Chính sách TikTok:** Không dùng từ công kích/tục, không cam kết tuyệt đối (`rẻ nhất sàn`, `tốt nhất thị trường`, `100% khỏi`). Chỉ dùng thông số thật từ ảnh/Kalodata.

---

## 3. Cấu trúc chuẩn từng Cặp Kịch Bản (`X-1` & `X-2`)

### Phần 1 (`X-1` — Hook giữ chân 2s đầu + Neo giá ở giữa + Điểm ăn tiền, 60–68 từ)
1. **Giây 0–4 (Hook trực diện — chọn 1 trong 5 kiểu không trùng nhau giữa 5 cặp):**
   - *Kiểu 1 (Combo / Giá trị):* `"Mua một được hai..."` / `"Chỉ với một em túi này mà đựng gọn từ laptop đến sách vở luôn các chị em mình ơi."`
   - *Kiểu 2 (Kết quả / Biến hóa):* `"Ai đi ngang qua... mà không dừng lại..."` / `"Nhìn gọn vậy thôi chứ lên dáng cực kỳ sang luôn các bác ơi."`
   - *Kiểu 3 (Tổng kho xả giá):* `"Lâu lâu tổng kho mới xả giá này một lần các bác ơi, hôm nay trợ giá thẳng trên kênh luôn."`
   - *Kiểu 4 (Nỗi đau đời thường):* `"Trước giờ [bất tiện khi dùng đồ cũ], từ ngày đổi sang em [tên SP] này nhàn hơn hẳn luôn anh chị ơi."`
   - *Kiểu 5 (So sánh giá ngoài tiệm):* `"Ở ngoài mua lẻ vừa chát vừa ít mẫu, trên đây săn thẳng tại kho nhẹ ví hơn hẳn luôn đó ạ."`
2. **Giây 4–10 (Neo giá sớm + Tên SP + Lợi ích chính):**
   `"Hôm nay TikTok trợ giá độc quyền, giá không phải [mốc A cao hơn] hay [mốc B cao hơn] đâu, mỗi tài khoản các chị em mình sẽ thấy một mức giá ưu đãi khác nhau nhé."`
3. **Giây 10–15 (Chốt thông số nổi bật dẫn sang Phần 2):**
   Nêu chất liệu/kích thước thật (ví dụ: *vải canvas dày dặn, quai bản to chắc chắn, đựng vừa khổ giấy A4*).

### Phần 2 (`X-2` — Chứng minh dùng thật + Tình huống đời sống + CTA, 60–68 từ)
1. **Giây 0–5 (Mô tả khớp cảnh POV đôi tay):** Mô tả chi tiết ngăn chứa / đường may / khóa kéo / thao tác sử dụng thực tế (*mở khóa ra ngăn rộng thênh thang, thêm túi phụ bên hông có nút bấm tiện lợi*).
2. **Giây 5–10 (Tình huống sử dụng cụ thể & Uy tín thật):** Đi học, đi làm, đi chơi, mang cả ngày không đau vai; kèm điểm tựa thật (nếu có: *hơn ba nghìn tám trăm lượt bán, bốn phẩy bảy sao, hỗ trợ miễn phí vận chuyển*).
3. **Giây 10–15 (CTA thúc đẩy hành động):**
   `"Chần chừ là hết đợt trợ giá quay về giá gốc ngay đó ạ, các chị em mình bấm liền vào giỏ hàng màu vàng góc trái màn hình để chốt đơn nhé."`
