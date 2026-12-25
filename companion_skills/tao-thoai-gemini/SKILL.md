---
name: tao-thoai-gemini
description: >-
  Tao 5 cap (10 cau) kich ban thoai TikTok 15s truc tiep tu anh san pham bang
  Gemini API cuc bo (gemini-3-flash-preview) de khong ton token doc anh va viet
  thoai tren Antigravity, sau do mo Bang Duyet 1 trang (--review) de nguoi dung
  doc sua truoc khi ghi Excel V2-OK. Dung khi nguoi dung muon tao thoai / kich
  ban tu anh san pham bang Gemini, tiet kiem token, hoac chay
  scripts/gemini_script_gen.py.
---

# Tạo Thoại Từ Ảnh Sản Phẩm Bằng Gemini (0 Tốn Token Antigravity)

**Quy tắc tiết kiệm token bắt buộc:** Khi người dùng yêu cầu viết thoại / kịch bản từ ảnh sản phẩm bằng Gemini, **KHÔNG tự gọi `read_file` để nạp ảnh vào context của Antigravity** và **KHÔNG tự viết 10 câu thoại bằng token của Antigravity** — hãy ủy thác toàn bộ khâu đọc ảnh + viết thoại + tự sửa QA cho script `gemini_script_gen.py`!

*(Lưu ý: Script này chạy ẩn qua Gemini API trên máy tính của bạn bằng `GEMINI_API_KEY`, nên không hiện lịch sử hay Gem trên trang web `gemini.google.com`. Để bạn đọc sửa trước khi chạy Bot Tele, luôn truyền thêm `--review` để tự động mở Bảng Duyệt 1 trang.)*

## Lệnh chạy nhanh (Mặc định mở Bảng Duyệt `V2-OK`)

```powershell
python "$env:USERPROFILE\.gemini\config\skills\lam-video-tiktok\scripts\gemini_script_gen.py" `
  --image-dir "<THU_MUC_ANH_SAN_PHAM>" `
  --raw-dir "<THU_MUC_ANH_FLOW>" `
  --base-dir "<CHANNEL_BASE_DIR>" `
  --channel "gia_dung" `
  --mode "V2-OK" `
  --folder "<NN>" `
  --out ".\scripts_folder<NN>.json" `
  --review
```

### Các tham số quan trọng
- `--images "<img1>" "<img2>"`: Truyền trực tiếp 1–3 file ảnh nếu không dùng `--image-dir`.
- `--channel`: `gia_dung` (xưng `em` - gọi `anh chị` xuyên suốt) hoặc `tui_xach` (xưng `em` - gọi `các bác` / `các chị em mình` xuyên suốt).
- `--mode`: `V2-OK` (luồng ổn định mặc định), `V3-Win` (nhánh thử nghiệm cũ), hoặc `Storyboard-Auto` (đọc tới 11 ảnh `SOLO`/`ACT`/`MOD` đã duyệt để tự ghép `clip_images[10]` + viết `scene_prompts[10]` 3 bước bám đích danh 4 ảnh + 10 câu thoại khớp cảnh).
- `--review`: Tự động smart-crop và mở trang web Bảng Duyệt (`http://127.0.0.1:8765/`) nạp sẵn ảnh + 10 câu thoại để bạn đọc sửa cho "đã tai" rồi bấm 1 nút ghi Excel.
- `--write-excel`: Ghi thẳng vào `FORM LAM video 15s.xlsx` không qua Bảng Duyệt.
