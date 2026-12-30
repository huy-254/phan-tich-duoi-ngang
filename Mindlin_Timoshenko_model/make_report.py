# -*- coding: utf-8 -*-
# Tao hinh (hinh/*.png) va bao cao Word tu results_DN.mat, tests_DN_*.mat.  Chay: py -3 make_report.py
import os, numpy as np, scipy.io
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH as AL
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

os.chdir(os.path.dirname(os.path.abspath(__file__))); os.makedirs('hinh', exist_ok=True)
R = scipy.io.loadmat('results_DN.mat'); T1, T2, T3 = [scipy.io.loadmat(f'tests_DN_{k}.mat') for k in (1, 2, 3)]
v = lambda k, d=R: np.asarray(d[k]).ravel().astype(float)
N = 6
ip, ib = v('pair').astype(int)[:N]-1, v('pairb').astype(int)[:N]-1
fA, f, fT, fB, y = v('fA')[:N], v('f')[ip], v('fT')[ib], v('fB')[ib], v('y')
MAC = np.array([R['MAC'][ip[j], j] for j in range(N)]); MACs = np.array([R['MACs'][ip[j], j] for j in range(N)]); MACb = np.array([R['MACb'][ib[j], j] for j in range(N)])
beam = R['B']; opp = np.loadtxt('ansys/ansys_opposite.txt'); fAall = np.loadtxt('ansys/ansys_freq.txt')
CA, CP, CB, INK = '#f47230', '#257de0', '#00b894', '#666666'
plt.rcParams.update({'font.size': 14, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.edgecolor': '#999999',
    'xtick.color': INK, 'ytick.color': INK, 'axes.labelcolor': '#191919', 'axes.titlesize': 14, 'lines.linewidth': 2.2})
def grid(a): a.grid(color='#e6e6e6', lw=.7); a.set_axisbelow(True)
def save(fig, n): fig.savefig(f'hinh/{n}.png', dpi=170, bbox_inches='tight'); plt.close(fig)
NAME = ['Uốn 1', 'Uốn 2', 'Xoắn 1', 'Uốn ngang', 'Xoắn 2', 'Uốn 3']
TYP = ['đối xứng', 'phản đối xứng', 'đối xứng', 'đối xứng', 'phản đối xứng', 'đối xứng']
C, L = .55, 1.5
def outline(a, col='#191919', lw=1.2): a.plot([-L, L, L, -L, -L], [C, C, 0, 0, C], color=col, lw=lw)

# Hinh 1: mo hinh
sp, band = R['sp'], R['band']
fig, a = plt.subplots(figsize=(13, 4.2))
a.fill([-L, L, L, -L], [C, C, 0, 0], color='#eaf2fc')
for s in (-1, 1): a.fill([s*1.45, s*L, s*L, s*1.45], [C, C, 0, 0], color='#b6d5f8')
for b in band: a.fill([-L, L, L, -L], [C-b[0], C-b[0], C-b[1], C-b[1]], color='#f6d58a')
outline(a, lw=1.6)
for q in sp[0]: a.plot([-L, L], [C-q, C-q], color=CP, lw=4)
for q in v('rib'): a.plot([q, q], [C-sp[0, 0]-sp[1, 0]/2, C-sp[0, 1]+sp[1, 1]/2], color='#ee7fac', lw=4)
for s in (-1, 1): a.plot([s*(L+.012)]*2, [-.02, C+.02], color='#191919', lw=5, solid_capstyle='butt')
for t, p, o in (('Dầm trước', (-.5, C-sp[0, 0]), (-.62, .68)), ('Dầm sau', (-.5, C-sp[0, 1]), (-.62, -.13)), ('Rib', (0, .3), (.12, .29)),
                ('Dải gia cường 4UD', (.3, C-band[0, 1]+.006), (.12, .68)), ('Vùng sát ngàm\n(vỏ đặc)', (1.47, .5), (1.12, .69)), ('Vỏ sandwich', (.75, .03), (.62, -.13))):
    a.annotate(t, p, o, fontsize=13, va='center', arrowprops=dict(arrowstyle='-', color='#666666'))
a.text(-L-.05, C/2, 'Ngàm', rotation=90, ha='right', va='center'); a.text(L+.05, C/2, 'Ngàm', rotation=90, ha='left', va='center')
a.set_aspect('equal'); a.set_ylim(-.2, .75); a.set_xlabel('y (m)'); a.set_ylabel('x (m), hướng về phía trước'); save(fig, 'mo_hinh')

# Hinh do vong, goc xoan
def load_fig(k, name):
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.9))
    for a, A, Q, B, t in ((ax[0], R['wA'][:, k], R['wP'][:, k], beam[:, 1+2*k], 'Độ võng w giữa hai dầm (mm)'),
                          (ax[1], R['pA'][:, k], R['pP'][:, k], beam[:, 2+2*k], 'Góc xoắn φ (mrad)')):
        a.plot(y, B*1e3, color=CB, ls=':', label='Mô hình dầm'); a.plot(y, A*1e3, color=CA, lw=3.4, label='ANSYS SOLSH190')
        a.plot(y, Q*1e3, color=CP, ls='--', label='Mô hình tấm'); grid(a); a.set_title(t, loc='left'); a.set_xlabel('y (m)'); a.set_xlim(-1.52, 1.52)
    fig.legend(*ax[0].get_legend_handles_labels(), loc='lower center', ncol=3, frameon=False, bbox_to_anchor=(.5, -.09)); fig.tight_layout(); save(fig, name)
load_fig(0, 'uon'); load_fig(1, 'xoan'); load_fig(2, 'tai_thiet_ke')

# Dang dao dong: w tren mat bang (mode uon ngang ve u) va duong cong tai hai dam
cm = LinearSegmentedColormap.from_list('d', ['#1757ac', '#84b9f3', '#efefef', '#f59a9a', '#c02c2d'])
fig, ax = plt.subplots(N, 3, figsize=(17, 17), gridspec_kw=dict(hspace=.62, wspace=.12))
for i in range(N):
    ku = i == 3; ZP, ZA = R['Um' if ku else 'Wm'][:, :, i], R['UmA' if ku else 'WmA'][:, :, i]
    ok = ~np.isnan(ZA); sg = np.sign(np.sum(ZP[ok]*ZA[ok]))
    for a, Z, t in ((ax[i, 0], ZA*np.sign(ZA[ok][np.argmax(abs(ZA[ok]))]), f'ANSYS {fA[i]:.1f} Hz'), (ax[i, 1], ZP*sg*np.sign(ZA[ok][np.argmax(abs(ZA[ok]))]), f'Tấm {f[i]:.1f} Hz')):
        im = a.contourf(R['YG'], R['XG'], Z/np.nanmax(abs(Z)), np.linspace(-1, 1, 21), cmap=cm)
        if not ku: a.contour(R['YG'], R['XG'], Z, [0], colors='#191919', linewidths=1)
        outline(a); a.set_aspect('equal'); a.axis('off'); a.set_title(f'{NAME[i]}: {t}'.replace('.', ','))
    a = ax[i, 2]; A, Q = R['SA'][:, :, i], R['SP'][:, :, ip[i]]; Q = Q*np.sign(np.sum(A*Q))
    sa, sq = abs(A).max(), abs(Q).max(); sa = sa*np.sign(A.flat[np.argmax(abs(A))]); sq = sq*np.sign(sa)
    for n, lab in (((0, 'w'), (1, 'φ·b')) if not ku else ((2, 'u'),)):
        a.plot(y, A[:, n]/sa, color=CA, lw=3.4); a.plot(y, Q[:, n]/sq, color=CP, ls='--')
        k = np.argmax(abs(A[:, n])); s = np.sign(A[k, n]/sa)
        a.annotate(lab, (y[k], A[k, n]/sa), xytext=(0, 7 if s > 0 else -19), textcoords='offset points', ha='center', fontsize=14)
    a.set_ylim(-1.45, 1.45); grid(a); a.set_title(f'MAC = {MAC[i]:.3f}'.replace('.', ','))
    if i == N-1: a.set_xlabel('y (m)')
h = [plt.Line2D([], [], color=CA, lw=3.4, label='ANSYS SOLSH190'), plt.Line2D([], [], color=CP, ls='--', label='Mô hình tấm')]
fig.legend(handles=h, loc='lower right', ncol=2, frameon=False, bbox_to_anchor=(.91, .045))
fig.colorbar(im, cax=fig.add_axes([.2, .075, .35, .009]), orientation='horizontal', ticks=[-1, 0, 1]); save(fig, 'mode')

d = Document(); s = d.sections[0]; s.page_width, s.page_height = Cm(21), Cm(29.7); s.left_margin, s.right_margin, s.top_margin, s.bottom_margin = Cm(2.5), Cm(2), Cm(2), Cm(2)
for n, z, b in (('Normal', 12.5, 0), ('Title', 17, 1), ('Heading 1', 14.5, 1), ('List Bullet', 12.5, 0)):
    t = d.styles[n]; t.font.name = 'Times New Roman'; t.font.size = Pt(z); t.font.bold = bool(b); t.font.color.rgb = RGBColor(0, 0, 0)
    rp = t.element.get_or_add_rPr(); rf = rp.find(qn('w:rFonts'))
    if rf is None: rf = OxmlElement('w:rFonts'); rp.append(rf)
    for k in list(rf.attrib):
        if 'Theme' in k: del rf.attrib[k]
    for k in ('ascii', 'hAnsi', 'cs', 'eastAsia'): rf.set(qn('w:'+k), 'Times New Roman')
    t.paragraph_format.space_after = Pt(5)
d.styles['Heading 1'].paragraph_format.keep_with_next = True
nv = lambda x, n=2: f'{x:.{n}f}'.replace('.', ',').replace('-', '−')
pc = lambda x: f'{100*x:+.1f}\u00a0%'.replace('.', ',').replace('-', '−')
H = lambda t: d.add_heading(t, 1)
def Pp(t, st=None, al=AL.JUSTIFY):
    p = d.add_paragraph(style=st); p.alignment = al
    for i, z in enumerate(t.split('**')): p.add_run(z).bold = bool(i % 2)
    return p
B = lambda t: Pp(t, 'List Bullet')
no = {'Bảng': 0, 'Hình': 0}
def cap(kind, t):
    no[kind] += 1; p = Pp(f'**{kind} {no[kind]}.** {t}', al=AL.CENTER); return p
def Tb(t, head, rows, w):
    cap('Bảng', t).paragraph_format.keep_with_next = True
    tb = d.add_table(0, len(head)); tb.style = 'Table Grid'; tb.alignment = WD_TABLE_ALIGNMENT.CENTER
    for n, r in enumerate([head] + rows):
        cs = tb.add_row().cells
        for i, z in enumerate(r):
            p = cs[i].paragraphs[0]; q = p.add_run(z); q.font.size = Pt(11); q.bold = n == 0; p.alignment = AL.CENTER if i else AL.LEFT
            p.paragraph_format.space_after = Pt(1); p.paragraph_format.keep_with_next = n < len(rows); cs[i].width = Cm(w[i])
            if n == 0:
                sh = OxmlElement('w:shd'); sh.set(qn('w:val'), 'clear'); sh.set(qn('w:fill'), 'E8E8E8'); cs[i]._tc.get_or_add_tcPr().append(sh)
        tp = tb.rows[-1]._tr.get_or_add_trPr(); e = OxmlElement('w:cantSplit'); tp.append(e)
    d.add_paragraph().paragraph_format.space_after = Pt(0)
def Fg(n, t, w):
    p = d.add_paragraph(); p.alignment = AL.CENTER; p.paragraph_format.keep_with_next = True; p.add_run().add_picture(f'hinh/{n}.png', width=Cm(w)); cap('Hình', t)

wA, wP, pA, pP = [R[k] for k in ('wA', 'wP', 'pA', 'pP')]; e = -1; at = lambda q: int(np.argmin(abs(y-q)))
fv, fc = T3['fv'], T2['fc']; EI, GJ = v('EI', T1), v('GJ', T1); m = R['mass'][0, 0]; mt = float(m['total'].squeeze()); mA = float(v('mA')[0])
mx = lambda a: 100*float(np.max(np.abs(a))); c0 = at(0); srt = lambda a: np.sort(a)
d.add_heading('So sánh mô hình tấm Mindlin – dầm Timoshenko với ANSYS SOLSH190 cho đuôi ngang', 0).alignment = AL.CENTER
H('1. Kết luận chính')
B(f'Sáu tần số đầu lệch ANSYS từ {pc(min(f/fA-1))} đến {pc(max(f/fA-1))}; MAC tại hai dầm từ {nv(min(MAC),3)} trở lên, MAC trên toàn mặt bằng từ {nv(min(MACs),3)} trở lên.')
B(f'Mô hình dầm lệch nhiều nhất ở uốn ngang ({nv(fT[3],1)} so với {nv(fA[3],1)} Hz, {pc(fT[3]/fA[3]-1)}) và xoắn 2 ({nv(fT[4],1)} so với {nv(fA[4],1)} Hz, {pc(fT[4]/fA[4]-1)}). Mô hình tấm đưa hai sai số này về {pc(f[3]/fA[3]-1)} và {pc(f[4]/fA[4]-1)}.')
B(f'Tải thiết kế, ngàm hai đầu: độ võng giữa sải của tấm là {nv(wP[c0,2]*1e3)} mm, ANSYS {nv(wA[c0,2]*1e3)} mm ({pc(wP[c0,2]/wA[c0,2]-1)}); mô hình dầm {nv(beam[c0,5]*1e3)} mm ({pc(beam[c0,5]/wA[c0,2]-1)}).')
B('Không có hệ số nào được hiệu chỉnh theo ANSYS.')
B(f'Giới hạn: từ mode 7 ({nv(fAall[6],1)} Hz) ANSYS có thêm các mode mà hai mặt vỏ dao động ngược chiều nhau. Mô hình tấm không mô tả được loại mode này.')
H('2. Mô hình')
Pp('Đuôi được đưa về mặt giữa. Vỏ là tấm, hai dầm và 5 rib là các dầm Timoshenko gắn vào tấm. Mỗi nút có 5 bậc tự do: độ võng w, hai góc xoay βx, βy và hai chuyển vị trong mặt phẳng u, v. Cách lập giống mô hình đuôi đứng; phần khác là hình học, xếp lớp và liên kết của đuôi ngang.')
Fg('mo_hinh', 'Mô hình tấm – dầm của đuôi ngang.', 15.5)
B('**Vỏ:** 1woven/foam 5 mm/1woven; dải gia cường 40 mm và 42 mm dọc hai dầm là 1woven/4UD/1woven. Từ |y| = 1,45 m ra ngàm là 4woven và 2woven/4UD/2woven. Hai mặt vỏ nằm ở cao độ thật của NACA 0015.')
B('**Đoạn vát lõi:** cạnh dải gia cường, lõi foam mỏng dần trên một đoạn 10–15 mm, lấy đúng như hình học của lưới SOLSH190.')
B('**Dầm trước, dầm sau:** mũ dầm, side cap và bụng dầm theo xếp lớp của cross_section_analysis_DN.m. **Rib:** tại y = 0, ±1,2 m và sát hai ngàm, chỉ nằm giữa hai dầm.')
B(f'**Khối lượng:** {nv(mt)} kg, ANSYS {nv(mA)} kg.')
Pp('**Ba bài toán.** (a) Ngàm hai đầu y = ±1,5 m: tải thiết kế và dao động riêng, đúng liên kết đang dùng cho đuôi ngang. (b) và (c) Công xôn, ngàm y = −1,5 m, mô men 100 N.m đặt tại y = +1,5 m qua RBE3: uốn thuần và xoắn thuần, để tách riêng EI và GJ như đã làm với đuôi đứng. ANSYS được chạy lại cho cả ba bài toán trên cùng lưới APDL_for_DN_SOLSH190.inp.')
Pp('Cột “Dầm” là mô hình dầm tương đương của main_DN.m, dùng phần tử Timoshenko cho uốn đứng. Bảng tần số có thêm kết quả Bernoulli, là phương án coupled_beam.m đang chọn. Độ võng w lấy tại điểm giữa hai dầm; góc xoắn φ = (w dầm trước − w dầm sau)/khoảng cách, dương khi mép trước đi lên.')
def tab(k, t, ys):
    rows = []
    for q in ys:
        i = at(q); r = wP[i, k]/wA[i, k] if k != 1 else pP[i, k]/pA[i, k]
        rows.append([nv(y[i], 2)] + [nv(z*1e3, 3) for z in (wA[i,k], wP[i,k], beam[i,1+2*k], pA[i,k], pP[i,k], beam[i,2+2*k])] + [pc(r-1)])
    Tb(t, ['y (m)', 'w ANSYS (mm)', 'w tấm (mm)', 'w dầm (mm)', 'φ ANSYS (mrad)', 'φ tấm (mrad)', 'φ dầm (mrad)', 'Lệch ' + ('φ' if k == 1 else 'w') + ' của tấm'], rows, [1.6]+[2.1]*7)
H('3. Tải thiết kế, ngàm hai đầu')
Pp('Tải từ aerodynamic_load.txt (600, 1200, 600 N tại y = −1,2; 0; 1,2 m), 80 % vào dầm trước và 20 % vào dầm sau, cộng trọng lượng bản thân. Kết quả đối xứng nên bảng chỉ ghi nửa phải.')
tab(2, 'Tải thiết kế, ngàm hai đầu.', (0, .3, .6, .9, 1.2, 1.4))
Fg('tai_thiet_ke', 'Tải thiết kế: độ võng và góc xoắn dọc sải.', 15.5)
q = abs(y) <= 1.2+1e-6
Pp(f'Trong khoảng |y| ≤ 1,2 m, độ võng của tấm lệch tối đa {nv(mx(wP[q,2]/wA[q,2]-1),1)} %, mô hình dầm lệch tới {nv(mx(beam[q,5]/wA[q,2]-1),1)} %. Góc xoắn nhỏ (khoảng 0,2 mrad); tại y = 0, nơi đặt lực 1200 N, tấm cho {nv(pP[c0,2]*1e3,3)} mrad so với {nv(pA[c0,2]*1e3,3)} mrad của ANSYS ({pc(pP[c0,2]/pA[c0,2]-1)}). Đây là điểm khớp kém nhất của bài toán này.')
H('4. Uốn thuần và xoắn thuần')
tab(0, 'Uốn thuần, Mx = 100 N.m (công xôn).', (-1, -.5, 0, .5, 1, 1.5))
Fg('uon', 'Uốn thuần: độ võng và góc xoắn dọc sải.', 15.5)
tab(1, 'Xoắn thuần, My = 100 N.m (công xôn).', (-1, -.5, 0, .5, 1, 1.5))
Fg('xoan', 'Xoắn thuần: độ võng và góc xoắn dọc sải.', 15.5)
Tb('Độ cứng tách từ hai bài toán trên, trong đoạn |y| < 1 m.', ['Độ cứng (N.m²)', 'ANSYS', 'Tấm', 'Dầm', 'Lệch (tấm)', 'Lệch (dầm)'],
   [[n, *(f'{z:.0f}' for z in q), pc(q[1]/q[0]-1), pc(q[2]/q[0]-1)] for n, q in (('EI', EI), ('GJ', GJ))], [3.2]+[2.4]*5)
Pp(f'Uốn thuần sinh ra góc xoắn nhỏ khoảng 0,02 mrad ở cả ANSYS và mô hình tấm; mô hình dầm không có ghép này nên cho φ = 0. Khi xoắn thuần, GJ của mô hình dầm chỉ lệch {pc(GJ[2]/GJ[0]-1)}. Điều này khác hẳn đuôi đứng, nơi GJ hiệu dụng của ANSYS chỉ bằng khoảng 0,55 GJ Bredt.')
H('5. Tần số riêng, ngàm hai đầu')
Tb('Tần số riêng (Hz) và MAC so với ANSYS.', ['Mode', 'ANSYS', 'Tấm', 'Lệch', 'MAC tại dầm', 'MAC mặt bằng', 'Dầm Timo.', 'Lệch', 'MAC', 'Dầm Bern.'],
   [[f'{i+1}. {NAME[i]} ({TYP[i]})', nv(fA[i],1), nv(f[i],1), pc(f[i]/fA[i]-1).replace('\u00a0', ''), nv(MAC[i],3), nv(MACs[i],3), nv(fT[i],1), pc(fT[i]/fA[i]-1).replace('\u00a0', ''), nv(MACb[i],3), nv(fB[i],1)] for i in range(N)], [3.0]+[1.5]*9)
Pp('Các mode được ghép cặp theo MAC lớn nhất. “MAC tại dầm” dùng w, φ·b và u ở hai dầm (b là nửa khoảng cách hai dầm); “MAC mặt bằng” dùng w và u trung bình của hai mặt vỏ tại 8586 điểm trên toàn đuôi, nên kiểm tra cả phần vỏ xa dầm.')
Fg('mode', 'Dạng dao động. Cột trái và giữa: w trên mặt bằng (mode uốn ngang vẽ u), mép trước ở trên, đường đen là đường nút. Cột phải: chuyển vị tại hai dầm.', 16.3)
Pp('**Xoắn.** Ép mặt cắt của mô hình tấm thẳng theo dây cung làm tần số tăng mạnh:')
Tb('Tần số của mô hình tấm khi bỏ từng hiệu ứng (Hz). Mode 5 và 6 xếp theo tần số tăng dần.', ['Trường hợp'] + [f'Mode {k}' for k in range(1, 7)],
   [[n, *(nv(z, 1) for z in q)] for n, q in (('Mô hình đầy đủ', fc[1]), ('Ép cứng mặt cắt theo dây cung', fv[0]), ('Lõi foam không biến dạng cắt', fv[1]), ('Không vát lõi cạnh dải gia cường', fv[2]), ('ANSYS', srt(fA)))], [5.6]+[1.75]*6)
Pp(f'Như vậy khi dao động, mặt cắt bị méo đáng kể dù khi xoắn thuần tĩnh thì gần như không. Lực quán tính phân bố trên vỏ uốn cục bộ các mảng vỏ rộng giữa và sau hai dầm. Mô hình dầm giữ mặt cắt cứng nên cho xoắn 2 cao hơn ANSYS {nv(100*(fT[4]/fA[4]-1),0)} %.')
Pp('**Uốn ngang.** Mô hình dầm tính uốn ngang theo Euler–Bernoulli, không có biến dạng cắt theo dây cung, trong khi dây cung 0,55 m là lớn so với sải 3 m. Mô hình tấm có biến dạng cắt này trong vỏ. Đây nhiều khả năng là nguyên nhân chính của sai số mô hình dầm; ở đuôi đứng, thêm độ cứng cắt theo dây cung đã làm giảm sai số từ +16 % còn +8 %.')
o = lambda k: nv(100*opp[k-1], 0); p9, p10 = [int(v('pair')[k-1])-1 for k in (9, 10)]; fp = v('f')
Pp(f'**Mode 7 trở lên.** Ở các mode 7, 8, 11 và 12 của ANSYS ({nv(fAall[6],1)}; {nv(fAall[7],1)}; {nv(fAall[10],1)}; {nv(fAall[11],1)} Hz), chuyển động ngược chiều của hai mặt vỏ chiếm trên 99 %. Mô hình tấm chỉ có một độ võng w cho cả hai mặt nên không có mode tương ứng. Mode 9 và 10 ({nv(fAall[8],1)} và {nv(fAall[9],1)} Hz) có hai mặt vỏ cùng chiều; mô hình tấm cho {nv(fp[p9],1)} Hz ({pc(fp[p9]/fAall[8]-1)}, MAC mặt bằng {nv(R["MACs"][p9,8],3)}) và {nv(fp[p10],1)} Hz ({pc(fp[p10]/fAall[9]-1)}, MAC mặt bằng {nv(R["MACs"][p10,9],3)}). Mode 10 chỉ khớp một phần, vì vậy chỉ nên dùng mô hình tấm cho 6 mode đầu, tức dưới khoảng 300 Hz.')
H('6. Kiểm tra mô hình')
B('**Chuyển động vật rắn:** khi bỏ ngàm có đúng 6 mode tần số bằng 0.')
B(f'**Hội tụ lưới:** lưới dùng để tính có 20 vùng theo dây cung (bậc 5). Tăng số phần tử theo sải từ 8 lên 14 trên mỗi đoạn 1,2 m, 6 tần số thay đổi tối đa {nv(mx(fc[2]/fc[1]-1),2)} %; tăng bậc theo dây cung từ 5 lên 7 thay đổi tối đa {nv(mx(fc[3]/fc[1]-1),2)} %.')
Pp('**Khác với mô hình đuôi đứng về cách chia lưới.** Khi dùng nguyên cách chia lưới của đuôi đứng, tần số giảm mãi khi lưới mịn dần. Đã sửa ba điểm:')
B(f'Độ võng w chỉ liên tục về giá trị giữa các phần tử theo sải, nên mỗi biên phần tử thành một bản lề cho phần uốn cục bộ của vỏ. Đã thêm điều kiện liên tục của ∂w/∂y. Nếu bỏ điều kiện này, mode 5 là {nv(fv[3,4],1)} Hz với 8 phần tử và {nv(fv[4,4],1)} Hz với 16 phần tử, tức là gần ANSYS hơn nhưng không hội tụ.')
B('Biên vùng theo dây cung được đặt đúng tại đường dầm, side cap, mép mũ dầm và hai đầu đoạn vát lõi, nơi biến dạng bị gãy.')
B('Tích phân dọc rib được chia theo từng vùng thay vì dùng cố định 12 điểm cho cả rib.')
H('7. Giới hạn và lưu ý')
B(f'Các tần số của tấm đều cao hơn ANSYS một chút ({pc(min(f/fA-1))} đến {pc(max(f/fA-1))}) và độ võng khi uốn (trừ sát ngàm) thấp hơn 1–3 %. Mô hình tấm hơi cứng hơn; nguyên nhân cụ thể chưa được tách riêng.')
B('Biến dạng cắt của lõi foam được đưa vào bằng hệ số giảm độ cứng, suy từ dạng uốn chữ S của vỏ giữa hai dầm; đây là gần đúng.')
B('Mô hình không tả được hai mặt vỏ biến dạng khác nhau, mất ổn định cục bộ hay ứng suất tại chỗ nối. Báo cáo này chưa so sánh ứng suất.')
d.save('Bao_cao_tam_Mindlin_Timoshenko_vs_SOLSH190_DN.docx')
