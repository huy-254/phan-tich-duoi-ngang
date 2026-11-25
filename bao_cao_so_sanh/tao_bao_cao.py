# -*- coding: utf-8 -*-
"""
tao_bao_cao.py - Sinh bao cao Word so sanh MATLAB - APDL SOLSH190 cho duoi ngang.
Doc ket_qua_so_sanh.json (so_sanh.py), ../ket_qua_MATLAB_so_sanh.mat va cac hinh trong thu muc nay.
Chay (can python-docx, scipy):  python tao_bao_cao.py
"""
import os, json
import scipy.io
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'Bao_cao_so_sanh_duoi_ngang_MATLAB_SOLSH190.docx')
D = json.load(open(os.path.join(HERE, 'ket_qua_so_sanh.json'), encoding='utf-8'))
ROWS = D['rows']
SD = D['static']
MAT = scipy.io.loadmat(os.path.join(PROJ, 'ket_qua_MATLAB_so_sanh.mat'))
BEN = json.load(open(os.path.join(HERE, 'ket_qua_ben.json'), encoding='utf-8'))   # so_sanh_ben.py

# ================================================================ dinh dang
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
sec.left_margin = sec.right_margin = Cm(2.2)
sec.top_margin = sec.bottom_margin = Cm(2.0)


def set_font(style, name='Times New Roman', size=12, bold=None, color=None):
    style.font.name = name
    style.font.size = Pt(size)
    if bold is not None: style.font.bold = bold
    if color: style.font.color.rgb = RGBColor.from_string(color)
    rpr = style.element.get_or_add_rPr()
    rf = rpr.find(qn('w:rFonts'))
    if rf is None:
        rf = OxmlElement('w:rFonts'); rpr.append(rf)
    for a in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'):
        rf.set(qn(a), name)


st = doc.styles
set_font(st['Normal'], size=12)
st['Normal'].paragraph_format.space_after = Pt(6)
st['Normal'].paragraph_format.line_spacing = 1.2
for lvl, size, before in ((1, 15, 18), (2, 13, 12), (3, 12, 10)):
    s = st[f'Heading {lvl}']
    set_font(s, size=size, bold=True, color='1F3864')
    s.font.italic = False
    pf = s.paragraph_format
    pf.space_before, pf.space_after, pf.keep_with_next = Pt(before), Pt(6), True
set_font(st['Title'], size=20, bold=True, color='1F3864')
for nm in ('List Bullet', 'Caption'):
    set_font(st[nm], size=12 if nm != 'Caption' else 10.5)
st['Caption'].font.italic = True
st['Caption'].font.color.rgb = RGBColor(0x40, 0x40, 0x40)


def P(text='', bold_prefix=None, style=None, align=None, italic=False, size=None):
    p = doc.add_paragraph(style=style)
    if bold_prefix:
        r = p.add_run(bold_prefix); r.bold = True
    if text:
        r = p.add_run(text); r.italic = italic
        if size: r.font.size = Pt(size)
    if align == 'c': p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    else: p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return p


def B(text, bold_prefix=None):
    return P(text, bold_prefix, style='List Bullet')


def H(text, lvl):
    return doc.add_heading(text, level=lvl)


def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement('w:shd')
    sh.set(qn('w:val'), 'clear'); sh.set(qn('w:color'), 'auto'); sh.set(qn('w:fill'), hexcolor)
    tcPr.append(sh)


FIG_N = [0]; TAB_N = [0]


def caption(kind, text):
    if kind == 'Bảng':
        TAB_N[0] += 1; n = TAB_N[0]
    else:
        FIG_N[0] += 1; n = FIG_N[0]
    p = doc.add_paragraph(style='Caption')
    r = p.add_run(f'{kind} {n}. '); r.bold = True
    p.add_run(text)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if kind == 'Bảng': p.paragraph_format.keep_with_next = True
    return n


def table(headers, rows, widths, cap=None, size=10, align_num=True, bold_last=False):
    if cap: caption('Bảng', cap)
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]; c.text = ''
        r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(size)
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        shade(c, 'DCE6F2')
    for ri, row in enumerate(rows):
        for i, v in enumerate(row):
            c = t.rows[ri + 1].cells[i]; c.text = ''
            r = c.paragraphs[0].add_run(str(v)); r.font.size = Pt(size)
            if bold_last and ri == len(rows) - 1: r.bold = True
            isnum = align_num and i > 0 and str(v).replace('.', '').replace(',', '').replace('−', '').replace('+', '').replace('%', '').replace(' ', '').isdigit()
            c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT if isnum else WD_ALIGN_PARAGRAPH.LEFT
    for row in t.rows:
        tr = row._tr.get_or_add_trPr()
        tr.append(OxmlElement('w:cantSplit'))
        for i, w in enumerate(widths):
            row.cells[i].width = Cm(w)
            for p in row.cells[i].paragraphs:
                p.paragraph_format.space_after = Pt(1); p.paragraph_format.line_spacing = 1.0
                p.paragraph_format.keep_with_next = row is not t.rows[-1]
    t.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def fig(path, width_cm, cap):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Cm(width_cm))
    return caption('Hình', cap)


def f(x, n=3):
    return f'{x:.{n}f}'.replace('-', '−')


def pct(a, b):
    if abs(100*(a/b - 1)) < 0.05: return '0.0%'
    return f'{100*(a/b - 1):+.1f}%'.replace('-', '−')


def toc():
    p = doc.add_paragraph()
    r = p.add_run()
    for tag, txt in (('begin', None), (None, 'TOC \\o "1-3" \\h \\z \\u'), ('separate', None), (None, None), ('end', None)):
        if tag:
            fc = OxmlElement('w:fldChar'); fc.set(qn('w:fldCharType'), tag); r._r.append(fc)
        elif txt:
            it = OxmlElement('w:instrText'); it.set(qn('xml:space'), 'preserve'); it.text = txt; r._r.append(it)
        else:
            t = OxmlElement('w:t'); t.text = 'Mục lục sẽ hiện sau khi cập nhật trường (F9).'; r._r.append(t)


# ================================================================ so lieu
KIND_VN = {'uon dung': 'Uốn đứng', 'xoan': 'Xoắn', 'uon ngang': 'Uốn ngang'}
cnt = {}
for r in ROWS:
    cnt[r['kind']] = cnt.get(r['kind'], 0) + 1
    r['name'] = f"{KIND_VN[r['kind']]} {cnt[r['kind']]}"
    r['sym'] = 'Đối xứng' if r['typ'] == 'S' else 'Phản đối xứng'
row_by = lambda k: ROWS[k - 1]
RELIABLE = len(ROWS)         # so mode MATLAB duoi 300 Hz (so_sanh.py chi giu cac mode nay)
FEM5 = D['fem_modes'][4]['f']   # mode SOLSH190 thu 5: xoan phan doi xung, khong co cap MATLAB duoi 300 Hz
F_TORSION2_MATLAB = float(MAT['Df'].ravel()[5])   # mode MATLAB 6: xoan 2 (phan doi xung), ngoai vung so sanh

mass_cmp = MAT['mass_cmp'].ravel()
MASS = [  # thanh phan: MATLAB, SOLSH190 (kg)
    ('Vỏ (kể cả dải gia cường)', mass_cmp[0], 7.447),
    ('Mũ dầm', mass_cmp[1], 1.645),
    ('Side cap', mass_cmp[2], 0.455),
    ('Thành dầm (thành + lõi foam)', mass_cmp[3], 2.292),
    ('Rib', mass_cmp[4], 0.354),
    ('Foam lấp mép sau', 0.0, 0.009),
]
MT = (float(MAT['mass_tot'].ravel()[0]), 12.202)
M_MAX = max(t['M_all'] for t in BEN['table'])     # chi so Tsai-Hill lon nhat lop soi, MATLAB
F_MAX = max(t['F_all'] for t in BEN['table'])     # SOLSH190
F_OLD = [53.23, 145.52, 198.98, 282.54, 284.60]    # MATLAB truoc khi sua tinh trung thanh dam (bao cao 19/11)
TW = 0.6909 - 0.1618


def twist_deg(case_row):
    """Goc xoan (do) tu do vong hai thanh dam (mm)."""
    import math
    return math.degrees((case_row[1] - case_row[2]) / 1000 / (TW*0.55))


# ================================================================ trang bia
P('BÁO CÁO KỸ THUẬT', align='c', size=13).runs[0].bold = True
doc.add_paragraph('So sánh mô hình dầm tương đương (MATLAB) với mô hình phần tử hữu hạn APDL-SOLSH190 cho đuôi ngang UAV twin boom',
                  style='Title').alignment = WD_ALIGN_PARAGRAPH.CENTER
P('Khối lượng, độ võng tĩnh, tần số riêng, dạng dao động (MAC) và chỉ số phá hủy Tsai–Hill', align='c', italic=True)
P('Ngày lập: 25/11/2026', align='c')
P('Phần mềm: MATLAB R2023b; ANSYS Mechanical APDL 2023 R1; Python 3.13', align='c', size=11)
P()
P('Tóm tắt. ').runs[0].bold = True
mac5 = min(r['mac_MSO'] for r in ROWS[:RELIABLE])
P(f'Báo cáo so sánh mô hình dầm tương đương MATLAB của đuôi ngang (sau khi sửa lỗi tính trùng thành dầm và cách tính mômen xoắn ngày 24/11/2026) '
  f'với mô hình khối nhiều lớp SOLSH190 trong ANSYS APDL. Hai mô hình lệch nhau {pct(MT[1], MT[0])} về khối lượng và '
  f'{pct(SD["0.0"]["SOLSH190"][0], SD["0.0"]["MATLAB"][0])} về độ võng giữa nhịp dưới tải thiết kế. Năm mode đầu ghép cặp với MAC ≥ {int(mac5*100)/100:.2f}: '
  f'uốn đứng 1 {pct(row_by(1)["f_SO"], row_by(1)["f_M"])}, uốn đứng 2 {pct(row_by(2)["f_SO"], row_by(2)["f_M"])}, '
  f'xoắn 1 {pct(row_by(3)["f_SO"], row_by(3)["f_M"])}, uốn đứng 3 {pct(row_by(4)["f_SO"], row_by(4)["f_M"])}, '
  f'uốn ngang 1 {pct(row_by(5)["f_SO"], row_by(5)["f_M"])}. So sánh dạng dao động chỉ xét các mode dưới 300 Hz (5 mode MATLAB, 6 mode SOLSH190); '
  f'mode SOLSH190 thứ 5 ({FEM5:.1f} Hz, chủ yếu là vỏ phồng giữa các rib) không có mode MATLAB tương ứng. '
  f'Chỉ số phá hủy Tsai–Hill lớn nhất của lớp sợi: MATLAB {M_MAX:.3f}, SOLSH190 {F_MAX:.3f} (hệ số an toàn {1/M_MAX:.1f} và {1/F_MAX:.1f}), '
  'cùng nằm sát vùng ngàm; vỏ, dải gia cường và mũ dầm khớp nhau trên toàn sải, thành dầm MATLAB cao hơn SOLSH190 (SOLSH190 thấp hơn 22–34%).')
doc.add_page_break()
P('MỤC LỤC', align='c').runs[0].bold = True
toc()
doc.add_page_break()

# ================================================================ 1. mo hinh
H('1. Mô hình và cách so sánh', 1)
H('1.1. Kết cấu, tải và điều kiện biên', 2)
P('Đuôi ngang thuộc cụm đuôi hình chữ U của UAV twin boom, profile NACA 0015, dây cung 0.55 m không đổi, sải −1.5 … +1.5 m, '
  'ngàm chặt tại hai đầu y = ±1.5 m (vị trí nối với boom). Hộp hai dầm: tâm dầm trước tại 0.1618c, dầm sau tại 0.6909c; rib tại y = 0, ±1.2, ±1.5 m. '
  'Tải thiết kế: 1200 N tại y = 0 và 600 N tại y = ±1.2 m (aerodynamic_load.txt, đã nhân hệ số), 80% vào dầm trước, 20% vào dầm sau, cộng trọng lượng bản thân 1g.')
H('1.2. Mô hình dầm MATLAB', 2)
P('main_DN.m tính đặc trưng mặt cắt (EI, GJ, EI theo phương dây cung, khối lượng, tâm cắt) bằng cross_section_analysis_DN.m, '
  'rồi giải dầm Euler–Bernoulli 5 bậc tự do/nút [w, w′, φ, u, u′] toàn nhịp bằng coupled_beam.m. Hai sửa đổi ngày 24/11/2026:')
B('Thành dầm chỉ tính đoạn giữa hai mũ dầm (h_foam thay cho h_spar) trong khối lượng, trọng tâm, EA, EI, EI_xz và Im, vì mũ dầm rộng bằng thành dầm. '
  f'Khối lượng toàn đuôi ngang giảm từ 12.752 xuống {MT[0]:.3f} kg; tần số tăng 0.4–1.5%.', 'Bỏ tính trùng thành dầm. ')
B('Cánh tay đòn của lực khí động tính bằng tọa độ x thật của điểm đặt lực. Vì đuôi ngang có dây cung và mép trước không đổi, kết quả không đổi.',
  'Mômen xoắn khí động. ')
P('main_DN.m tính 5 mode; script xuất kết quả giải lại bài toán trị riêng trên cùng ma trận K, M và lấy 10 mode, trong đó chỉ các mode dưới 300 Hz được đem so sánh.')
H('1.3. Mô hình APDL-SOLSH190', 2)
P('Sinh bằng gen_apdl_for_DN_SOLSH190.py. Mỗi tầng xếp lớp được dựng với chiều dày thật: vỏ 3 tầng (woven ngoài / lõi / woven trong), '
  'mũ dầm và side cap là các tầng khối đắp vào trong (offset thẳng đứng ở vùng dầm), thành dầm gồm hai thành woven và lõi foam, rib là khối dày 12.1 mm theo phương sải. '
  'Phần tử SOLSH190 cho các tầng composite, SOLID185 cho foam; mọi liên kết bằng chung nút. Ngàm: mọi nút tại y = ±1.5 m.')
table(['Hạng mục', 'Giá trị'], [
    ['Nút / phần tử / section', f"{D['mesh']['nnode']:,} / {D['mesh']['nelem']:,} / 14".replace(',', ' ')],
    ['Số phương trình', '276 177'],
    ['Thời gian chạy (8 nhân)', '83 s (input gốc: tĩnh + modal 12 mode; bổ sung: tĩnh + modal 30 mode)'],
    ['Lỗi / cảnh báo ANSYS', '0 lỗi; 33 600 / 72 988 phần tử có tỷ lệ cạnh > 20 (lớp woven 0.5 mm dài 15–20 mm, đúng loại phần tử SOLSH190 được thiết kế)'],
    ['Khối lượng ANSYS', '12.202 kg, trùng giá trị Python tính trước khi ghi input'],
], [4.6, 12.0], 'Quy mô mô hình APDL-SOLSH190', size=9.5, align_num=False)
fig(os.path.join(PROJ, 'DN_SOLSH190_section_y0600.png'), 15.0, 'SOLSH190 – mặt cắt tại y = 0.6 m: toàn mặt cắt, hai dầm, mép trước và mép sau')
H('1.4. Cách so sánh', 2)
B('Mỗi mô hình được quy về ba đại lượng theo sải: độ võng tại thành dầm trước UZ_f, tại thành dầm sau UZ_r và chuyển vị theo dây cung UX. '
  'MATLAB: UZ_f = w + φ·(x_E − 0.1618)·c, UZ_r = w + φ·(x_E − 0.6909)·c, UX = u. SOLSH190: trung bình chuyển vị của mọi nút thành dầm (cả foam) tại mỗi trạm.')
B('Độ võng trình bày là trung bình hai thành dầm; góc xoắn = (UZ_f − UZ_r)/((0.6909 − 0.1618)·c).')
B('Dạng dao động: ghép ba đường trên lưới chung y = −1.5 … 1.5 m (bước 0.025 m) thành một véc-tơ, tính chỉ số MAC giữa các mode dưới 300 Hz của hai mô hình '
  '(5 mode MATLAB, 6 mode SOLSH190). Trên 300 Hz, SOLSH190 bắt đầu có nhiều mode cục bộ của tấm vỏ mà véc-tơ tại thành dầm không phân biệt được với mode dầm. '
  'Mỗi mode MATLAB được ghép với mode SOLSH190 cùng kiểu đối xứng có MAC lớn nhất (mỗi mode dùng một lần, chỉ nhận khi MAC > 0.5).')

# ================================================================ 2. ket qua
H('2. Kết quả', 1)
H('2.1. Khối lượng', 2)
rows = [[n, f(a), f(c), pct(c, a) if a else '–'] for n, a, c in MASS]
rows.append(['Tổng', f(MT[0]), f(MT[1]), pct(MT[1], MT[0])])
table(['Thành phần', 'MATLAB (kg)', 'SOLSH190 (kg)', 'SOLSH190 / MATLAB'], rows, [5.6, 3.0, 3.0, 3.4],
      'Khối lượng toàn đuôi ngang theo thành phần', size=9.5, bold_last=True)
P('SOLSH190 tách theo TYPE (vỏ: TYPE 1, 2; mũ dầm: 3; side cap: 4; thành dầm: 5, 6, 7; rib: 8; foam mép sau: 9). '
  'MATLAB tách bằng cách lặp lại đúng các số hạng của m_airfoil trong cross_section_analysis_DN.m.')

H('2.2. Độ võng và góc xoắn dưới tải thiết kế', 2)
rr = []
for yy in ('0.0', '0.3', '0.6', '0.9', '1.2'):
    v = SD[yy]
    rr.append([yy, f(v['MATLAB'][0]), f(v['SOLSH190'][0]), pct(v['SOLSH190'][0], v['MATLAB'][0]),
               f(twist_deg(v['MATLAB']), 4), f(twist_deg(v['SOLSH190']), 4)])
table(['y (m)', 'Võng MATLAB (mm)', 'Võng SOLSH190 (mm)', 'SOLSH190 / MATLAB', 'Xoắn MATLAB (°)', 'Xoắn SOLSH190 (°)'], rr,
      [1.6, 3.0, 3.0, 3.0, 2.9, 3.0], 'Độ võng trung bình hai thành dầm và góc xoắn – tải thiết kế', size=9.5)
fig(os.path.join(HERE, 'static_design.png'), 16.0, 'Độ võng và góc xoắn theo sải – tải thiết kế (nửa phải)')

H('2.3. Tần số riêng và MAC', 2)
rr = []
for r in ROWS:
    if r['f_SO'] is None:
        rr.append([str(r['k']), r['name'], r['sym'], f(r['f_M'], 2), '–', '–', '–', f(r['mac_MSO'])])
    else:
        rr.append([str(r['k']), r['name'], r['sym'], f(r['f_M'], 2), str(r['i_SO'] + 1), f(r['f_SO'], 2),
                   pct(r['f_SO'], r['f_M']), f(r['mac_MSO'])])
table(['#', 'Dạng dao động', 'Kiểu', 'MATLAB (Hz)', 'Mode FEM', 'SOLSH190 (Hz)', 'SO / M', 'MAC'], rr,
      [0.8, 2.8, 2.6, 2.2, 1.6, 2.4, 1.8, 1.6],
      'Tần số riêng và MAC theo cặp mode đã ghép (thứ tự theo MATLAB; MAC của mode không ghép được là giá trị lớn nhất tìm thấy)', size=9)
P('Dạng dao động của MATLAB lấy theo tỷ lệ động năng (nhóm bậc tự do chiếm ưu thế: uốn đứng w, w′; xoắn φ; uốn ngang u, u′). '
  'Cột "Mode FEM" là số thứ tự mode SOLSH190.')
fig(os.path.join(HERE, 'tan_so.png'), 11.0, 'Tần số riêng của các mode MATLAB dưới 300 Hz và mode SOLSH190 ghép tương ứng')
fig(os.path.join(HERE, 'mac_MATLAB_SOLSH190.png'), 11.0, 'Ma trận MAC giữa các mode dưới 300 Hz: 5 mode MATLAB và 6 mode SOLSH190')
H('2.4. Dạng dao động', 2)
P('Mỗi hình ứng với một mode. Hàng trên: dạng dao động 3D của SOLSH190 (ANSYS, màu theo chuyển vị tổng USUM) và của MATLAB '
  '(mặt cắt dây cung dịch chuyển theo w, u và xoay φ quanh trục đàn hồi, màu theo độ lớn chuyển vị). Hàng dưới: độ võng trung bình w, '
  'góc xoắn và chuyển vị uốn ngang u theo sải. Mode SOLSH190 được nhân với hệ số bình phương tối thiểu để cùng dấu và cùng biên độ với mode MATLAB, '
  'sau đó cả hai chia cho biên độ lớn nhất của véc-tơ MATLAB.')
for item in D['mode_figs']:
    if item['matlab'] is None:
        fig(os.path.join(HERE, item['file']), 16.0,
            f'Mode SOLSH190 {item["fem"] + 1} ({FEM5:.1f} Hz): không có mode MATLAB tương ứng dưới 300 Hz')
    else:
        r = row_by(item['matlab'])
        fig(os.path.join(HERE, item['file']), 16.0,
            f'Mode MATLAB {r["k"]} ({r["name"]}, {r["sym"].lower()}) và mode SOLSH190 {r["i_SO"] + 1}')

H('2.5. Chỉ số phá hủy Tsai–Hill', 2)
P('MATLAB: cross_section_analysis_DN.m tính biến dạng của từng chi tiết từ ứng suất uốn và dòng cắt tại mặt cắt, rồi chỉ số Tsai–Hill của từng lớp '
  '(THstrength.m). SOLSH190: giải lại bài toán tĩnh với KEYOPT(8) = 1 để lưu ứng suất mọi lớp, lấy ứng suất S1 (dọc sợi), S2 (ngang sợi), S12 (cắt) '
  'ở giữa chiều dày lớp, tại tâm phần tử, rồi tính chỉ số Tsai–Hill bằng cùng công thức và cùng giới hạn bền '
  f'(lớp UD: kéo/nén dọc {BEN["strength_UD_MPa"][0]:.0f}/{BEN["strength_UD_MPa"][1]:.0f} MPa, kéo/nén ngang {BEN["strength_UD_MPa"][2]:.1f}/{BEN["strength_UD_MPa"][3]:.1f} MPa, '
  f'cắt {BEN["strength_UD_MPa"][4]:.1f} MPa; foam: {BEN["strength_core_MPa"][0]:.1f} MPa, cắt {BEN["strength_core_MPa"][4]:.2f} MPa). '
  'Giá trị của SOLSH190 là giá trị lớn nhất trên các phần tử cùng chi tiết tại mỗi trạm |y| (gộp hai nửa). '
  'Hệ số an toàn bằng nghịch đảo chỉ số: 1/f. Bảng dưới chỉ xét lớp sợi; các giá trị lớn nhất lấy trên đoạn |y| < 1.45 m (vùng xếp lớp bên trong).')
rr = []
for t in BEN['table']:
    rr.append([t['label'], f(t['M_y0']), f(t['F_y0']), f(t['M_y06']), f(t['F_y06']), f(t['M_in']), f(t['F_in']), pct(t['F_in'], t['M_in'])])
table(['Chi tiết', 'M y=0', 'SO y=0', 'M y=0.6', 'SO y=0.6', 'M lớn nhất', 'SO lớn nhất', 'SO / M'], rr,
      [3.9, 1.6, 1.6, 1.7, 1.8, 1.9, 1.9, 1.6],
      'Chỉ số Tsai–Hill lớn nhất theo các lớp sợi (M: MATLAB, SO: SOLSH190); cột lớn nhất lấy trên |y| < 1.45 m', size=8.5)
O = BEN['other']
table(['Chi tiết', 'MATLAB', 'SOLSH190'], [
    ['Rib, lớp sợi (tại y = 0, ±1.2, ±1.5 m)', f(O['rib_soi']['M']), f(O['rib_soi']['F'])],
    ['Lõi foam của vỏ', f(O['vo_loi_foam']['M']), f(O['vo_loi_foam']['F'])],
    ['Lõi foam của rib', f(O['rib_loi_foam']['M']), f(O['rib_loi_foam']['F'])],
], [7.0, 3.0, 3.0], 'Chỉ số Tsai–Hill lớn nhất của rib và các lớp lõi foam', size=9.5)
fig(os.path.join(HERE, 'ben_Tsai_Hill.png'), 16.0, 'Chỉ số Tsai–Hill lớn nhất theo các lớp sợi dọc sải – MATLAB và SOLSH190 (mặt trên: nét liền, mặt dưới: nét đứt)')

# ================================================================ 3. nhan xet
H('3. Nhận xét', 1)
H('3.1. Khối lượng và độ võng', 2)
B(f'Khối lượng SOLSH190 {pct(MT[1], MT[0])} so với MATLAB ({MT[1]:.3f} so với {MT[0]:.3f} kg). Mũ dầm, side cap và thành dầm khớp trong khoảng 1%; '
  f'sau khi bỏ tính trùng, thành dầm MATLAB ({mass_cmp[3]:.3f} kg) gần bằng SOLSH190 ({2.292:.3f} kg). '
  f'Vỏ SOLSH190 nhẹ hơn {mass_cmp[0]-7.447:.2f} kg vì vỏ nằm phía trong mặt ngoài (chu vi trung bình ngắn hơn) và được co mỏng ở mép sau; '
  f'rib SOLSH190 nặng hơn {0.354-mass_cmp[4]:.2f} kg do có thêm hai dải phần tử lấp góc mũ dầm / side cap.')
B(f'Độ võng: SOLSH190 võng ít hơn MATLAB 5–6% trên đoạn y = 0 … 0.9 m (giữa nhịp {f(SD["0.0"]["SOLSH190"][0])} so với {f(SD["0.0"]["MATLAB"][0])} mm); '
  f'gần ngàm (y = 1.2 m) chỉ lệch {pct(SD["1.2"]["SOLSH190"][0], SD["1.2"]["MATLAB"][0])}. Giá trị tuyệt đối rất nhỏ (dưới 2.4 mm).')
B('Góc xoắn dưới tải thiết kế rất nhỏ (≤ 0.014°) ở cả hai mô hình. Giá trị ở giữa nhịp khớp nhau; FEM giữ góc xoắn gần như không đổi trên đoạn y = 0 … 0.8 m rồi giảm nhanh về ngàm, '
  'còn MATLAB giảm gần tuyến tính. Ở mức độ lớn này, chênh lệch không có ý nghĩa thực tế.')
H('3.2. Năm mode MATLAB dưới 300 Hz', 2)
B(f'Uốn đứng 1 và 2: {pct(row_by(1)["f_SO"], row_by(1)["f_M"])} và {pct(row_by(2)["f_SO"], row_by(2)["f_M"])}, MAC {row_by(1)["mac_MSO"]:.2f} và {row_by(2)["mac_MSO"]:.2f}. '
  f'FEM cứng hơn ở uốn đứng 1, phù hợp với độ võng tĩnh nhỏ hơn khoảng 5%.')
B(f'Xoắn 1 (đối xứng): MATLAB {row_by(3)["f_M"]:.1f} Hz, SOLSH190 {row_by(3)["f_SO"]:.1f} Hz ({pct(row_by(3)["f_SO"], row_by(3)["f_M"])}), MAC {row_by(3)["mac_MSO"]:.2f}. '
  'Ảnh 3D của SOLSH190 cho thấy tấm vỏ giữa các rib phồng theo, làm góc xoắn tại giữa nhịp (y = 0, vị trí rib) thấp hơn hai bên; dầm MATLAB không mô tả được hiện tượng này.')
B(f'Uốn đứng 3: {pct(row_by(4)["f_SO"], row_by(4)["f_M"])}; FEM mềm hơn dần ở mode bậc cao, đúng xu hướng của dầm Euler–Bernoulli (bỏ qua biến dạng cắt và quán tính xoay).')
B(f'Uốn ngang 1: MATLAB {row_by(5)["f_M"]:.1f} Hz, SOLSH190 {row_by(5)["f_SO"]:.1f} Hz ({pct(row_by(5)["f_SO"], row_by(5)["f_M"])}) dù MAC = {row_by(5)["mac_MSO"]:.3f}. '
  'Dạng dao động trùng khít nên chênh lệch nằm ở độ cứng: theo phương dây cung, "chiều cao" mặt cắt là cả dây cung 0.55 m, lớn so với nhịp 3 m, '
  'nên biến dạng cắt trong mặt phẳng (vỏ ±45° và thành dầm làm việc như tấm chịu cắt) đáng kể mà dầm Euler–Bernoulli bỏ qua. Cùng xu hướng đã thấy ở cánh chính.')
H('3.3. Mode SOLSH190 không có cặp dưới 300 Hz', 2)
B(f'Mode SOLSH190 thứ 5 ({FEM5:.1f} Hz) là mode phản đối xứng, trong đó tấm vỏ giữa các rib (khoang dài 1.2 m giữa y = 0 và y = ±1.2 m) phồng mạnh, '
  'kèm một phần xoắn tổng thể. Dao động cục bộ của vỏ chiếm ưu thế nên dầm tương đương không có mode tương ứng: MAC với cả 5 mode MATLAB đều gần 0. '
  f'Mode xoắn phản đối xứng đầu tiên của MATLAB nằm ở {F_TORSION2_MATLAB:.0f} Hz, ngoài vùng so sánh.')
B('Khoang vỏ dài 1.2 m giữa hai rib là nguyên nhân chính; nếu cần đẩy các mode cục bộ này lên cao, có thể thêm rib hoặc tăng độ cứng vỏ.')
H('3.4. Chỉ số phá hủy Tsai–Hill', 2)
B(f'Chỉ số lớn nhất của lớp sợi: MATLAB {M_MAX:.4f} (hệ số an toàn {1/M_MAX:.1f}), SOLSH190 {F_MAX:.4f} (hệ số an toàn {1/F_MAX:.1f}). '
  'Cả hai đều ở vỏ, sát vùng xếp lớp gần ngàm (|y| ≈ 1.42–1.44 m), nơi mômen uốn lớn nhất. Dưới tải thiết kế, kết cấu còn dư bền rất lớn.')
B('Vỏ, dải gia cường, mũ dầm và side cap: hai đường gần như trùng nhau trên toàn sải; giá trị lớn nhất của SOLSH190 thấp hơn MATLAB 3–19%. '
  'Tại y = 0, vỏ SOLSH190 thấp hơn khoảng 20% vì rib và điểm đặt lực làm ứng suất phân bố lại; tại vùng mômen uốn đổi dấu (|y| ≈ 0.77 m), '
  'SOLSH190 không về 0 do còn ứng suất cắt và ứng suất cục bộ.')
B('Thành dầm: SOLSH190 thấp hơn MATLAB 22–34%. MATLAB lấy ứng suất pháp tại đầu thành dầm (xa trục trung hòa nhất) cộng với dòng cắt lớn nhất '
  'và ứng suất nén do lực tập trung, nên thiên về an toàn.')
B('Rib và lõi foam: chỉ số rất nhỏ ở cả hai mô hình (≤ 0.02). Lõi foam của thành dầm (SOLID185) chưa được tính phía SOLSH190.')

# ================================================================ 4. han che
H('4. Hạn chế và việc tiếp theo', 1)
for a, b in [
    ('Mô hình dầm. ', 'Dầm Euler–Bernoulli quá cứng ở uốn ngang và uốn đứng 3. Nên bật TimoshenkoBeam.m (có kGA theo phương uốn ngang) và so sánh lại.'),
    ('Véc-tơ MAC. ', 'Chỉ dùng điểm tại hai thành dầm. Để tách mode cục bộ, nên thêm điểm ở mép trước, mép sau, giữa tấm vỏ và thành phần UY.'),
    ('Độ cứng xoắn GJ. ', 'Chưa kiểm tra riêng. Có thể đặt mômen xoắn thuần ở giữa nhịp cho cả hai mô hình để so GJ, tách khỏi ảnh hưởng của rib và vỏ phồng.'),
    ('Lưới SOLSH190. ', 'Chưa khảo sát hội tụ lưới (dy, N_H, N_FOAM_X).'),
    ('Độ bền. ', 'Mới so sánh chỉ số Tsai–Hill dưới tải thiết kế. Chưa so ổn định (mất ổn định cục bộ vỏ, rib) và lõi foam thành dầm; '
                 'tải đặt bằng lực nút trên thành dầm nên ứng suất ngay tại điểm đặt lực của SOLSH190 mang tính cục bộ.')]:
    B(b, a)

doc.save(OUT)
print('Da ghi', OUT)
