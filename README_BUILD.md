# Bộ build Firmware Xiaozhi H0A (Jarvis + Ngắt 10s Im Lặng + Nhạc VN)

Bộ file này build firmware tùy chỉnh từ nhánh `develop_vn` của `TienHuyIoT/xiaozhi-esp32_vietnam` trên GitHub Actions (miễn phí, không cần cài ESP-IDF trên máy).

## Tính năng đã tích hợp sẵn

1. **Tự ngắt im lặng kiểu Google Home (Option B) + Timeout 10 giây:**
   - Khi nói `"Jarvis"` rồi ra lệnh (ví dụ bật đèn, hỏi thời tiết, phát nhạc), ngay sau khi Jarvis trả lời xong, loa tự ngắt kênh âm thanh và về `Standby` im lặng, không chờ 30 giây và không nói câu tạm biệt.
   - Nếu gọi `"Jarvis"` nhưng không nói gì trong 10 giây, loa tự tắt mic và về `Standby` im lặng.
2. **Nghe nhạc online & Radio VOV:** kế thừa `esp32_music` và `esp32_radio` từ bản Việt Nam (`develop_vn`), phát trực tiếp ra loa Google Home Mini H0A.
3. **Từ đánh thức cố định `"Jarvis"` (`wn9_jarvis_tts`):** đóng gói sẵn trong firmware, không mất khi xóa flash.
4. **Tắt thiết bị ảo `self.lamp`:** tránh Jarvis nhầm lẫn đèn ảo trên ESP32 với đèn thật trong Home Assistant.
5. **Cấu hình chân mạch (`bread-compact-wifi`, không màn hình):** giữ nguyên sơ đồ chân H0A hiện tại (`INMP441`: GPIO 4/5/6, `MAX98357A`: GPIO 7/15/16, `LED`: GPIO 48).

## Cách build trên GitHub (4 bước)

1. Tạo một repository mới trên GitHub (ví dụ `xiaozhi-h0a-build`, để Public hoặc Private đều được).
2. Tải toàn bộ nội dung trong thư mục `xiaozhi_vn_build` lên root của repository đó (đảm bảo trên GitHub thấy thư mục `.github/workflows/build_h0a_jarvis.yml`, `apply_patches.py`, và `README_BUILD.md`).
3. Trên GitHub, vào tab **Actions** -> chọn **Build Xiaozhi H0A (Jarvis + 10s Silent + VN Music)** -> bấm **Run workflow** (chờ khoảng 5 đến 10 phút).
4. Khi build xong (dấu tích xanh), mở lần chạy đó -> tải artifact **xiaozhi-h0a-jarvis-music** về máy, giải nén lấy file `merged-binary.bin`, rồi gửi lại đây để mình nạp thẳng vào mạch qua cổng `COM13`.
