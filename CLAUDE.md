# CLAUDE.md — Phân tích đuôi ngang UAV (composite)

Chi tiết đầy đủ nằm trong `README.md` (luồng tính, bảng biến, thông số). File này chỉ ghi những gì cần nhớ khi làm việc.

## Bối cảnh
- UAV twin boom. Cụm đuôi hình chữ U: đuôi ngang + hai đuôi đứng. Boom nối cánh chính với đuôi ngang (phân tích boom ở folder riêng, nếu có).
- Folder này là **bản sao từ `../1. phan tich canh chinh`** (xem `readme.txt`). Nhiều file trùng tên/giống nhau giữa hai folder; **chỉ sửa file trong folder này**, không sửa folder cánh chính.
- Khi phân tích riêng: đuôi ngang **ngàm chặt tại y = ±1.5 m** (`fix_loc`).
- Mô hình: dầm tương đương (MATLAB) → kiểm chứng bằng shell FEM ANSYS APDL (Python sinh file).

## Quy trình chuẩn
1. `main_DN` (MATLAB) → `equivalent_beam_DN.txt`, tần số riêng, dạng dao động, độ võng tĩnh.
2. `py -3 gen_apdl_for_DN_SHELL181.py` → `APDL_for_DN_SHELL181.inp` → `DN_results_SHELL181.txt`; `py -3 gen_apdl_for_DN_SOLSH190.py` → `APDL_for_DN_SOLSH190.inp` → `DN_results_SOLSH190.txt` (tĩnh + modal 12 mode). **FEM tham chiếu: SOLSH190.** Tên file đầu ra ghi rõ mô hình (`SHELL181` / `SOLSH190`), không dùng v1/v2.
3. So sánh MATLAB ↔ SOLSH190 (tần số, MAC, độ võng, bền): `bao_cao_so_sanh/` (`xuat_ket_qua_MATLAB.m` → `so_sanh.py`, `so_sanh_ben.py`, `tao_bao_cao.py`). `compare_MAC_DN.m` (+ `mac.m`, `fit_section_motion.m`, `beam_mode_at_stations.m`) mới là khung, chưa dùng.

## Quy ước cứng
- Đơn vị MATLAB: SI (m, N, kg). File `.dat` của airfoil: mm, dây cung 550 mm, cột `[x 0 z]`.
- Vị trí theo dây cung (x_E, x_C, x_N, z_E, z_C) tính theo **phần dây cung từ mép trước**.
- Trục: y dọc sải, x dọc dây cung (dương về phía trước với chuyển vị u), z đứng. Bậc tự do mỗi nút `[w, w', φ, u, u']`.
- `cross_section_analysis_DN.m` và các file vật liệu là **script dùng chung workspace** với `main_DN.m`. Đặt tên biến mới cẩn thận, không ghi đè `n`, `ii`, `pass`, `scale`, `stack`.
- Xếp lớp viết dạng chuỗi với `par`; tên biến vật liệu phải đúng mẫu `<thuộc tính>_<vật liệu>` (`E1_UD`, `t_core`).
- Vòng lặp mặt cắt chạy từ đầu mút về giữa, **2 lượt** (lượt 1 tính phản lực ngàm, lượt 2 tính nội lực/HSAT). Đừng gộp thành 1 lượt.
- Tải: `aerodynamic_load.txt` là lực tập trung **cho toàn đuôi, đã nhân hệ số**; chỉ lấy y ≥ 0, lực tại y = 0 chia đôi.

## Đồng bộ MATLAB ↔ APDL
Khi đổi xếp lớp, hình học, vị trí dầm, bề rộng side cap/dải gia cường trong MATLAB, **phải sửa tương ứng** trong `gen_apdl_DN.py` (các hàm `skin`, `SKR`, `cap1`, `cap2`, `side1/2`, `web1/2`, `rib`). Ngược lại cũng vậy. Hướng 0° của lớp dọc sải, qua `LOCAL,11`.

## Bài học / lỗi đã gặp
- 24.10.2026: khối lượng trong ANSYS sai do foam bị gán nhầm vật liệu thành thép. Sau khi sinh APDL, luôn đối chiếu **khối lượng theo TYPE** với MATLAB trước khi tin kết quả.
- Phân tích MAC đã có code nhưng chưa áp dụng đầy đủ do chưa có kết quả FEM (xem git log).

## Việc không làm
- Không xóa/ghi đè `.git_old/` (bản sao lưu repo cũ, đã nằm trong `.gitignore`).
- Không sửa file `.inp` sinh tự động bằng tay; sửa `gen_apdl_DN.py` rồi sinh lại.
- Không commit/push nếu chưa được yêu cầu.

## Ngôn ngữ
Trả lời và viết comment/tài liệu bằng tiếng Việt (tên file, biến giữ nguyên như hiện có, không dấu).
