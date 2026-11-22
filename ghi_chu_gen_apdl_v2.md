# Ghi chú: kế hoạch gen_apdl_for_DN_v2.py (chuyển từ phiên chat trên PC, 16.11.2026)

## Yêu cầu
Viết `gen_apdl_for_DN_v2.py`, cùng chức năng với `gen_apdl_for_DN.py` (sinh APDL, chạy tĩnh + modal 12 mode, ghi `DN_results.txt`) nhưng theo cách tiếp cận khác:
1. Tạo điểm trên mặt ngoài cánh (OML), mép trước chia dày hơn (cosine).
2. Tại mỗi mặt cắt, theo xếp lớp, tạo điểm offset vào trong đúng chiều dày, sau đó chia thành các lớp phần tử.
3. Mũ dầm: tạo thêm điểm theo **phương thẳng đứng** (không theo pháp tuyến bề mặt).
4. Bụng dầm và lõi foam: nối điểm dưới cùng của mũ trên với điểm trên cùng của mũ dưới.

## Đánh giá đã thống nhất
- Khả thi. Lợi ích chính là hình học và khối lượng đúng: hết chồng lấn/khe hở, bỏ được `UD0/F0`, `MPC184` và `SECOFFSET`. Tần số và độ võng tổng thể có lẽ chỉ đổi ít.
- Giữ bản v1 để đối chiếu chéo.

## Phần tử đề xuất
- **SOLSH190** nhiều lớp cho lớp mặt vỏ, mũ dầm, side cap, thành bụng dầm. Mỗi phần tử gộp một nhóm lớp (ví dụ 1 woven = 2 lớp ±45).
- **SOLID185** cho foam (vỏ, bụng dầm, rib).
- Quy mô ước tính khoảng 80–100 nghìn nút.

## Lưu ý kỹ thuật
- Độ dốc biên dạng tại dầm khoảng 6.4° / 6.8°, nên offset đứng làm sai chiều dày khoảng 0.7%, chấp nhận được. Dải gia cường cũng nên offset đứng (hoặc chuyển dần từ pháp tuyến sang đứng) để chung nút với mũ.
- **Chuyển tiếp chiều dày** (khó nhất): dùng các tầng cố định cho vỏ: woven ngoài / lõi giữa (foam hoặc 4UD) / woven trong / gói mũ dầm.
  - Zone 1: foam 5 mm vát xuống 4UD (1.05 mm).
  - Zone 2: lõi giữa về 0, cần phần tử nêm hoặc để bậc.
- **Mép sau**: khoảng 5–6% dây cung cuối, hai mặt offset cắt nhau, phải chọn cách đóng.
- **Mép trước**: bán kính mũi khoảng 13.6 mm, lớn hơn chiều dày 6.05 mm, nên không tự cắt.
- **Rib** làm khối: cần thêm trạm dọc sải tại yr ± t/2.
- **SOLSH190**: phương xếp lớp theo thứ tự nút. Kiểm tra bằng hình vẽ mặt cắt như v1.
- Sau khi sinh APDL: đối chiếu khối lượng theo TYPE với MATLAB và v1.

## Kế hoạch từng bước
1. Vỏ + dầm trước.
2. Đối chiếu khối lượng.
3. Thêm dầm sau, rib, mép sau.

## Câu hỏi còn chờ trả lời (chưa viết code)
- Mép sau: foam lấp đầy nêm (đề xuất) hay cắt cụt foam?
- Chuyển tiếp chiều dày: vát qua một phần tử (đề xuất) hay để bậc vuông như MATLAB?
- Rib: làm khối ngay, hay tạm giữ dạng shell ở bước đầu?
