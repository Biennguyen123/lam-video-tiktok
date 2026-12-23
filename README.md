# Làm Video TikTok Affiliate 5 Chặng (`lam-video-tiktok`)

Bộ skill & công cụ tự động hóa quy trình làm video review TikTok Affiliate (chủ yếu cho 2 ngành **Gia dụng đời sống** và **Túi xách / Thời trang**) theo mô hình **Human-in-the-loop**: AI làm toàn bộ khâu lọc dữ liệu, tạo/cắt ảnh, viết kịch bản vào Excel, gửi Bot Telegram và ghép cặp video; bạn chỉ duyệt nhanh tại các điểm chốt để kiểm soát chất lượng bán hàng.

---

## Danh sách các Skill nhỏ (Module chức năng) bên trong

Bạn có thể gọi **từng skill nhỏ riêng lẻ** hoặc yêu cầu chạy **trọn bộ 5 chặng liên hoàn**:

| STT | Tên skill nhỏ | Công dụng chính | Công cụ / File xử lý | Cách gọi nhanh bằng tiếng Việt |
| :-: | :--- | :--- | :--- | :--- |
| **1** | **Lọc sản phẩm Win Kalodata** | Áp bộ lọc tối ưu cho tài khoản Kalodata Free 7 ngày (không tốn lượt xem thừa), chấm điểm 100 điểm theo tiêu chí *Win + Dễ làm ảnh AI*, xuất Top 5–10 sản phẩm để bạn duyệt. | [docs/kalodata_win_guide.md](./docs/kalodata_win_guide.md) | *"Tìm sản phẩm gia dụng win trên Kalodata cho tôi duyệt"* hoặc *"Chấm điểm danh sách Kalodata này giúp tôi"* |
| **2** | **Tạo ảnh AI Google Flow V2** | Vận hành Flow Tool **`khunghinhchuan V2`**: chọn đúng ngành (`Gia dụng` / `Túi xách`), AI tự đọc ảnh sản phẩm điền sẵn *Tên thương hiệu + Thông tin SP + Lệnh bối cảnh*, tạo chuẩn số lượng khớp Bot Tele (`3 Solo + 6 hoặc 10 Người`). | Flow Tool `khunghinhchuan V2` | *"Mở Google Flow V2, tự điền thông tin từ ảnh sản phẩm và tạo bộ 3 Solo + 10 Người"* |
| **3** | **Smart-Crop & Duyệt ảnh 1 trang** | Tự động cắt bỏ watermark AI ở đáy ảnh, phát hiện vùng sản phẩm/người mẫu để zoom nổi bật chuẩn `9:16` (`1080x1920`), rồi mở trang web duyệt ảnh 1-click để xuất thẳng thành `1.png`, `2.png`, `3.png` và `Girl_01..10.png` vào `giai nen/<NN>/`. | [scripts/smart_crop_and_review.py](./scripts/smart_crop_and_review.py) | *"Smart-crop thư mục ảnh vừa tải từ Flow và mở trang duyệt nhanh cho folder 11"* |
| **4** | **Viết kịch bản V2 & Điền Excel `V2-OK`** | Tạo 5 cặp (10 câu thoại, 60–68 từ/phần), chuyển toàn bộ số sang chữ tiếng Việt, loại từ khóa dễ bóp tương tác TikTok, kiểm tra QA rồi tự động ghi vào cột trống tiếp theo trong sheet `V2-OK` của `FORM LAM video 15s.xlsx` (kể cả khi Excel đang mở trên OneDrive). | [docs/script_v2_standard.md](./docs/script_v2_standard.md)<br>[scripts/excel_v2ok_writer.py](./scripts/excel_v2ok_writer.py) | *"Viết 5 cặp kịch bản mới cho sản phẩm folder 11 và điền vào Excel V2-OK"* |
| **5** | **Chạy Bot Tele & Ghép cặp thành phẩm** | Phối hợp với skill [video-bot-tele](https://github.com/Biennguyen123/video-bot-tele) gửi album 4 ảnh + script lên `@GrokKian_bot`, tải `X-1.mp4` / `X-2.mp4`, kiểm tra cặp đủ và tự động ghép thành video ~30s hoàn chỉnh vào `video/THANH_PHAM/` (bỏ qua cặp thiếu để không lệch). | [scripts/auto_merge_pairs.py](./scripts/auto_merge_pairs.py)<br>+ `video-bot-tele` | *"Chạy Bot Tele folder 11 xong ghép cặp video thành phẩm luôn cho tôi"* |

---

## Yêu cầu trước khi sử dụng

1. **Môi trường trên Windows:**
   - **Python 3.11+** với các thư viện: `pillow`, `numpy`, `openpyxl` (`pip install pillow numpy openpyxl`).
   - **FFmpeg** đã cài và nằm trong `PATH` (để ghép cặp video tự động).
   - **PowerShell 5.1+** và Microsoft Excel (nếu giữ `FORM LAM video 15s.xlsx` mở trên OneDrive).
2. **Tài khoản & Skill đi kèm:**
   - **Telegram MCP + skill [`video-bot-tele`](https://github.com/Biennguyen123/video-bot-tele)**: Cần cài đặt sẵn nếu dùng Chặng 5.
   - **Google Flow (`khunghinhchuan V2`)**: Đăng nhập tài khoản Google trên trình duyệt khi chạy Chặng 2.
   - **Kalodata (bản Free 7 ngày)**: Đăng nhập tài khoản hiện hành (hoặc gửi ảnh chụp danh sách) khi chạy Chặng 1.

---

## Hướng dẫn sử dụng chi tiết từng lệnh CLI (nếu chạy tay)

### Chặng 3: Smart-Crop & Mở trang duyệt ảnh 1 trang
```powershell
python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\smart_crop_and_review.py" `
  --input-dir "D:\DuongDan\ThuMucAnhFlow" `
  --base-dir "D:\OneDrive\kenh tiktok\Men vigor\VIDEO\03-1218 - gia dung  -chua dang" `
  --folder "11" `
  --serve
```
- Trình duyệt sẽ tự mở địa chỉ `http://127.0.0.1:8765/`.
- Bạn có thể bấm **Zoom+ / Cắt sâu** hoặc **Nới rộng** trên từng ảnh nếu muốn chỉnh khung, tick chọn 3 ảnh Nguyên liệu (`1, 2, 3`) + các ảnh Người mẫu (`Girl_01..`), rồi bấm **Xuất vào giai nen (<NN>)**.

### Chặng 4: Kiểm tra QA & Ghi kịch bản vào Excel `V2-OK`
```powershell
# Kiểm tra độ dài từ, số viết thành chữ và từ nhạy cảm trước (chưa ghi file)
python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\excel_v2ok_writer.py" `
  --script-json ".\scripts_folder11.json" `
  --dry-run

# Ghi trực tiếp vào cột trống tiếp theo của sheet V2-OK
python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\excel_v2ok_writer.py" `
  --script-json ".\scripts_folder11.json"
```

### Chặng 5: Tự động ghép cặp video thành phẩm (`X-1.mp4` + `X-2.mp4`)
```powershell
python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\auto_merge_pairs.py" `
  --video-dir "D:\OneDrive\kenh tiktok\Men vigor\VIDEO\03-1218 - gia dung  -chua dang\video" `
  --results ".\folder11_results.json" `
  --folder "11" `
  --product "Ke gia vi xoay"
```
- Video ghép hoàn chỉnh sẽ nằm trong thư mục `video\THANH_PHAM\`. Mọi cặp thiếu 1 trong 2 file sẽ được bỏ qua kèm cảnh báo rõ ràng để tránh ghép lệch thoại.

---

## Cài đặt & Cập nhật trên PC mới

### Cài đặt mới
```powershell
git clone https://github.com/Biennguyen123/lam-video-tiktok.git "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok"
```

### Cập nhật bản mới nhất từ GitHub
```powershell
cd "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok"
git pull
```

### Đẩy thay đổi mới lên GitHub
```powershell
cd "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok"
git add .
git commit -m "Update lam-video-tiktok skill"
git push
```
