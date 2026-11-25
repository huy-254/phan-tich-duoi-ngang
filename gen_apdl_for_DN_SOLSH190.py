# -*- coding: utf-8 -*-
"""
gen_apdl_for_DN_SOLSH190.py - Sinh file APDL mo hinh KHOI nhieu lop cho duoi ngang DN.

Khac voi mo hinh SHELL181 (gen_apdl_for_DN_SHELL181.py dung shell dat o mat ngoai), o day moi lop vat lieu
co chieu day that trong hinh hoc:
  B1. Chia diem tren mat ngoai (OML) cua mat cat, mep truoc chia day (cosine).
  B2. Tai moi diem, offset vao trong theo chieu day cac "tang" xep lop:
        tang 1 = woven ngoai, tang 2 = loi (foam hoac UD), tang 3 = woven trong,
        tang A, B = mu dam / side cap (chi co o vung dam).
      Vung dai gia cuong + mu dam: offset theo phuong THANG DUNG; noi khac theo phap tuyen.
  B3. Mep sau: vo tren + vo duoi khong du cho -> giam loi, khe giua lap bang foam.
  B4. Bung dam: noi diem duoi cung cua mu tren voi diem tren cung cua mu duoi.
  B5. Lap lai cho cac tram doc sai, noi hai tram lien tiep thanh phan tu khoi 8 nut.
  B6. Rib: khoi day t_rib theo y, nam giua hai dam; them 2 dai phan tu doc mat trong vo
      (noi tu side cap va tu mu dam) de lap kin goc, khong con khe ho.
  B7. Kiem tra (the tich duong, khoi luong), ve mat cat, ghi APDL.

Phan tu:
  SOLSH190 (khoi-vo nhieu lop): cac tang composite cua vo, mu dam, thanh bung dam, rib.
           Lop 1 nam o mat duoi (mat I-J-K-L), xep dan len mat tren (M-N-O-P).
           ANSYS tu co gian chieu day cac lop theo chieu day hinh hoc that cua phan tu.
  SOLID185 : foam loi bung dam, foam lap mep sau.

Chay:  py -3 gen_apdl_for_DN_SOLSH190.py   -> tao APDL_for_DN_SOLSH190.inp
"""
import os
import numpy as np

# =====================================================================
# 1. THAM SO
# =====================================================================
OUT  = 'APDL_for_DN_SOLSH190.inp'
# File APDL duoc ghi vao tung thu muc duoi day ('.' = thu muc dang lam viec)
OUT_DIRS = ['.', r'E:\luan an\ve lai UAV - ANSYS\APDL duoi ngang SOLSH190']
RES  = 'DN_results_SOLSH190'     # file ket qua APDL ghi ra (DN_results_SOLSH190.txt)
dy   = 0.02                # buoc luoi doc sai lon nhat (m)
N_LE, N_MID, N_AFT = 12, 16, 10   # so phan tu: mep truoc->dai gia cuong truoc, giua 2 dam, dam sau->mep sau
N_FOAM_X = 3               # so phan tu foam theo be rong bung dam
N_H      = 8               # so phan tu theo chieu cao bung dam / rib
FIX_Y = 1.5                # vi tri ngam hai dau (m), nhu fix_loc trong main_DN.m
NMODE = 12
c     = 0.55               # day cung (m), khong doi
xle   = c                  # toa do x cua mep truoc (x huong ve phia truoc)
XI1, XI2 = 0.1618, 0.6909  # vi tri tam dam (phan day cung tu mep truoc)
RIBS   = [0, 1200, 1500]   # vi tri suon (mm), lay doi xung
Y_TIPZ = 1.45              # |y| >= Y_TIPZ: vung xep lop sat ngam
w_reinf_1, w_reinf_2     = 0.040, 0.042         # be rong dai vo gia cuong dam truoc / sau (m)
w_sidecap_1, w_sidecap_2 = 0.011148, 0.011225   # be rong side cap dam truoc / sau (m)
CORE_SKIN, CORE_RIB, CORE_SP1, CORE_SP2 = 0.005, 0.010, 0.014, 0.016
TE_FILL     = 0.8          # mep sau: chieu day vo moi ben <= TE_FILL * nua chieu day bien dang
FRONT_SHARE = 0.8          # ty le tai dat vao dam truoc (nhu M_t trong cross_section_analysis_DN.m)
G_ACC       = 9.81         # trong luong ban than (n_load = 1)
PLOT_SECTIONS = True       # ve minh hoa mat cat ra file PNG (can matplotlib)
SECTION_Y   = [0.6, 1.5]   # vi tri mat cat can ve (m)

# vat lieu (giong material_2D.m / ply.m / ply3D.m 'foye')
E1f, E2f, G12f, nu12f, rhof, vf = 235e9, 15e9, 27e9, 0.2, 1810.0, 0.63
Em, G12m, num, rhom = 4.3e9, 1.6e9, 0.35, 1270.0
nu23f = 0.4
sv = np.sqrt(vf)
E1 = E1f*vf + Em*(1-vf)
E2 = Em*((1-sv) + sv/(1-sv*(1-Em/E2f)))
G12 = G12m*((1-sv) + sv/(1-sv*(1-G12m/G12f)))
nu12 = nu12f*vf + num*(1-vf)
nu23 = vf*nu23f + (1-vf)*(2*num - nu12*E2/E1)
G23 = E2/(2*(1+nu23))
RHO_UD = rhof*vf + rhom*(1-vf)
T_UD = 0.3/rhof/vf                      # chieu day 1 lop UD (m)
E_F, NU_F, RHO_F = 70e6, 0.3, 60.0      # PVC_Foam.m

# =====================================================================
# 2. XEP LOP (giong cross_section_analysis_DN.m va mo hinh SHELL181)
#    Moi lop la bo (vat lieu, chieu day, goc). Woven = 2 lop UD +-45.
# =====================================================================
def W(n=1): return [('UD', T_UD, 45.0), ('UD', T_UD, -45.0)]*n
def U(n=1): return [('UD', T_UD, 0.0)]*n
def F(t):   return [('F', t, 0.0)]
def lam_t(lam): return sum(t for _, t, _ in lam)

def skin_lam(zone_name, kind):
    """Xep lop 3 tang cua vo tai mot doan vo.
    Dau vao:
      zone_name : 'inside' (|y| < Y_TIPZ, phan ben trong) hoac 'outside' (vung sat ngam)
      kind      : loai vung theo day cung - 'skin', 'skin_reinf',
                  'side' hoac 'cap'
    Dau ra:
      list 3 xep lop [ngoai, loi, trong]; moi xep lop la list cac bo
      (vat lieu, chieu day (m), goc (do)).
    """
    if zone_name == 'inside':
        if kind == 'skin': return [W(), F(CORE_SKIN), W()]     # 1woven/F5/1woven
        return [W(), U(4), W()]                                # 1woven/4UD/1woven
    else:
        if kind == 'skin': return [W(), W(2), W()]             # 4woven
        return [W(2), U(4), W(2)]                              # 2woven/4UD/2woven

def cap_lam(kind, spar):
    """Xep lop 2 tang mu dam / side cap [A, B] dap tiep vao mat trong vo.
    Dau vao:
      kind : loai vung nhu skin_lam ('cap', 'side', 'skin_reinf', 'skin')
      spar : 1 = dam truoc, 2 = dam sau (chi anh huong khi kind = 'cap')
    Dau ra:
      [A, B] - hai xep lop (list cac bo (vat lieu, chieu day, goc)):
        kind = 'cap'  : A = 8 lop dau cua mu dam (cung chieu day side cap), B = phan con lai
        kind = 'side' : A = 4 woven, B = []
        vung khac     : [[], []] (khong co tang A, B)
    Tach A/B nhu vay de mu dam va side cap deu la khoi chu nhat, dung chung nut.
    """
    if kind == 'cap':
        cap = (W() + U(4))*3 + W() if spar == 1 else (W() + U(4))*2 + W()  # 3(CDB400/4CU300)/CDB400 ...
        return [cap[:8], cap[8:]]
    if kind == 'side':
        return [W(4), []]
    return [[], []]

def web_wall(): return W(4)                           # moi thanh bung dam: 4 woven
def rib_lam():  return W(2) + F(CORE_RIB) + W(2)      # 2woven/foam10/2woven

def cut_lam(lam, s0, s1):
    """Cat lay phan xep lop nam trong mot khoang chieu day.
    Dau vao:
      lam    : xep lop, list cac bo (vat lieu, chieu day, goc)
      s0, s1 : gioi han khoang chieu day (m), tinh tu mat ngoai cua lop dau tien
    Dau ra:
      xep lop moi chi gom phan cac lop nam trong [s0, s1]; lop bi cat giu vat lieu, goc,
      chieu day rut ngan theo phan nam trong khoang.
    Dung cho rib bi chia thanh nhieu phan tu theo y.
    """
    out, pos = [], 0.0
    for m, t, th in lam:
        a, b = max(pos, s0), min(pos + t, s1)
        if b - a > 1e-12: out.append((m, b - a, th))
        pos += t
    return out

# =====================================================================
# 3. BIEN DANG CANH
#    File .dat: cot [x 0 z] (mm). Noi suy theo sqrt(x/c) de mep truoc tron
#    (z ~ sqrt(x) gan mep truoc), tranh goc nhon khi offset vao trong.
# =====================================================================
def load_airfoil(fn):
    """Doc toa do mot mat bien dang.
    Dau vao:
      fn : ten file .dat, cot [x 0 z] (mm)
    Dau ra:
      mang (n, 2) [x/c, z/c], sap xep tang theo x, chuan hoa theo x lon nhat.
    """
    a = np.loadtxt(fn)[:, [0, 2]]
    a = a[np.argsort(a[:, 0])]
    return a/a[:, 0].max()
up_raw = load_airfoil('upper_point_DN.dat')
lo_raw = load_airfoil('lower_point_DN.dat')
def zu(xi): return np.interp(np.sqrt(xi), np.sqrt(up_raw[:, 0]), up_raw[:, 1])
def zl(xi): return np.interp(np.sqrt(xi), np.sqrt(lo_raw[:, 0]), lo_raw[:, 1])

def zone(ya):   # "inside" = phan ben trong, "outside" = vung sat ngam
    return "inside" if ya < Y_TIPZ else "outside"

# =====================================================================
# 4. B1 - CAC COT DIEM THEO DAY CUNG (xi = phan day cung tu mep truoc)
# =====================================================================
tw = lam_t(web_wall())          # chieu day mot thanh bung dam
w1 = 2*tw + CORE_SP1            # be rong dam truoc
w2 = 2*tw + CORE_SP2            # be rong dam sau
c1a, c1b = XI1 - w1/2/c, XI1 + w1/2/c       # mat truoc / sau dam truoc
c2a, c2b = XI2 - w2/2/c, XI2 + w2/2/c       # mat truoc / sau dam sau
s1b = c1b + w_sidecap_1/c                   # side cap dam truoc: phia sau dam
s2a = c2a - w_sidecap_2/c                   # side cap dam sau: phia truoc dam
m1, m2 = (c1a + s1b)/2, (s2a + c2b)/2       # dai gia cuong dat doi xung tren mu + side cap
r1a, r1b = m1 - w_reinf_1/2/c, m1 + w_reinf_1/2/c
r2a, r2b = m2 - w_reinf_2/2/c, m2 + w_reinf_2/2/c

s = np.linspace(0, 1, N_LE + 1)
xs  = list(r1a*(1 - np.cos(np.pi*s/2)))                                 # mep truoc -> r1a (cosine)
xs += [c1a] + list(np.linspace(c1a + tw/c, c1b - tw/c, N_FOAM_X + 1))   # dam truoc
xs += [c1b, s1b]
xs += list(np.linspace(r1b, r2a, N_MID + 1))                            # giua hai dam
xs += [s2a, c2a] + list(np.linspace(c2a + tw/c, c2b - tw/c, N_FOAM_X + 1))   # dam sau
xs += [c2b]
xs += list(np.linspace(r2b, 1.0, N_AFT + 1))                            # dam sau -> mep sau
xs = np.array(xs)
assert np.all(np.diff(xs) > 0), xs
M = len(xs) - 1                  # chi so cot mep sau

def col(xi): return int(np.argmin(abs(xs - xi)))
K1A, K1B, K2A, K2B = col(c1a), col(c1b), col(c2a), col(c2b)

def region_of(xi):
    """Xac dinh vung ket cau tai mot vi tri theo day cung.
    Dau vao:
      xi : vi tri theo phan day cung tu mep truoc (thuong la trung diem mot doan vo)
    Dau ra:
      (kind, spar):
        kind : 'cap', 'side', 'skin_reinf' hoac 'skin'
        spar : 1 = dam truoc, 2 = dam sau, 0 voi vo thuong
    """
    if c1a < xi < c1b: return 'cap', 1
    if c1b < xi < s1b: return 'side', 1
    if c2a < xi < c2b: return 'cap', 2
    if s2a < xi < c2a: return 'side', 2
    if r1a < xi < r1b: return 'skin_reinf', 1
    if r2a < xi < r2b: return 'skin_reinf', 2
    return 'skin', 0

# Duong bao kin quanh mat cat (nhu mo hinh SHELL181): i = 0..NC-1
#   i = 0..M-1 : mat tren, tu mep sau (xi=1) ve mep truoc
#   i = M      : mep truoc (xi = 0)
#   i = M+1..  : mat duoi, tu mep truoc ve mep sau
# Mat tren dung cot xi = xs[M-i], mat duoi xi = xs[i-M].
NC = 2*M + 1
def xi_of(i): return xs[abs(M - i)]
def is_upper(i): return True if i < M else False

def seg_region(i):
    """Vung cua mot doan vo tren duong bao.
    Dau vao:
      i : chi so cot tren duong bao (0 .. NC-2); doan vo nam giua cot i va i+1
    Dau ra:
      (kind, spar) nhu region_of, danh gia tai trung diem doan.
    """
    return region_of((xi_of(i) + xi_of(i + 1))/2)

RANK = {'skin': 0, 'skin_reinf': 1, 'side': 2, 'cap': 3}
def column_region(i):
    """Vung dung de lay chieu day tai mot cot (nut) tren duong bao.
    Dau vao:
      i : chi so cot tren duong bao (0 .. NC-1)
    Dau ra:
      (kind, spar) cua vung 'manh' nhat (theo RANK) trong hai doan vo ke ben cot i.
    """
    cands = []
    if i > 0:      cands.append(seg_region(i - 1))
    if i < NC - 1: cands.append(seg_region(i))
    return max(cands, key=lambda r: RANK[r[0]])

# Diem OML (x, z) cua tung cot
def oml_point(i):
    """Diem tren mat ngoai (OML) tai mot cot.
    Dau vao:
      i : chi so cot tren duong bao (0 .. NC-1)
    Dau ra:
      mang [x, z] (m), x = xle - xi*c (x huong ve phia truoc).
    """
    xi = xi_of(i)
    z = zu(xi) if i <= M else zl(xi)
    return np.array([xle - xi*c, z*c])
OML = np.array([oml_point(i) for i in range(NC)])

# Mep sau: cot dau tien (tu giua day cung ve sau) ma vo day nhat khong con du cho
t_skin_max = 0.0
for zn in ('inside', 'outside'):
    tiers = skin_lam(zn, 'skin')
    t_total = 0.0
    for l in tiers:
        t_total += lam_t(l)
    if t_total > t_skin_max:
        t_skin_max = t_total

K_FILL = None
for k in range(M + 1):
    if xs[k] > 0.5 and t_skin_max > TE_FILL*zu(xs[k])*c:
        K_FILL = k
        break
if K_FILL is None:
    raise StopIteration

# =====================================================================
# 5. B2, B3 - OFFSET VAO TRONG THEO CHIEU DAY CAC TANG
# =====================================================================
def inward_dir(i):
    """Huong offset vao trong mat cat tai mot cot.
    Dau vao:
      i : chi so cot tren duong bao (0 .. NC-1)
    Dau ra:
      vector don vi [dx, dz] trong mat phang x-z, huong vao trong:
        - vung dai gia cuong + mu dam: thang dung (xuong o mat tren, len o mat duoi)
        - noi khac: phap tuyen cua OML (tiep tuyen tinh bang sai phan trung tam).
    """
    xi = xi_of(i)
    if (r1a <= xi <= r1b) or (r2a <= xi <= r2b):            # vung dam: thang dung
        return np.array([0.0, -1.0]) if is_upper(i) else np.array([0.0, 1.0])
    t = OML[min(i + 1, NC - 1)] - OML[max(i - 1, 0)]        # tiep tuyen
    n = np.array([t[1], -t[0]])                             # quay -90 do -> huong vao trong
    return n/np.linalg.norm(n)
DIRS = np.array([inward_dir(i) for i in range(NC)])

def column_thickness(i, zone_name):
    """Chieu day cac tang xep lop tai mot cot.
    Dau vao:
      i         : chi so cot tren duong bao (0 .. NC-1)
      zone_name : 'inside' hoac 'outside' (xem zone)
    Dau ra:
      [t1, t2, t3, tA, tB] (m): woven ngoai, loi, woven trong, tang A, tang B
      (tA, tB = 0 neu cot khong co mu dam / side cap).
      O mep sau (xi > 0.5), neu vo khong du cho (> TE_FILL*|z|) thi giam loi truoc,
      van khong du thi thu nho ca 3 tang vo.
    """
    kind, spar = column_region(i)
    t1, t2, t3 = [lam_t(l) for l in skin_lam(zone_name, kind)]
    tA, tB = [lam_t(l) for l in cap_lam(kind, spar)]
    xi = xi_of(i)
    if xi > 0.5:                                            # mep sau: kiem tra du cho khong
        avail = TE_FILL*abs(OML[i][1])
        if t1 + t2 + t3 > avail:
            t2 = max(avail - t1 - t3, 0.2*avail)            # giam loi truoc, giu woven
            if t1 + t2 + t3 > avail:                        # van khong du: thu nho ca 3 tang
                f = avail/(t1 + t2 + t3)
                t1, t2, t3 = t1*f, t2*f, t3*f
    return [t1, t2, t3, tA, tB]

def section_levels(yj):
    """Toa do cac muc nut cua toan mat cat tai mot tram doc sai.
    Dau vao:
      yj : toa do y cua tram (m)
    Dau ra:
      mang pos kich thuoc (NC, 6, 3): pos[i, l] = (x, y, z) cua nut muc l tai cot i.
      Muc 0 = OML, 1 = sau woven ngoai, 2 = sau loi, 3 = sau woven trong,
      4 = sau tang A, 5 = sau tang B (tang co chieu day 0 thi trung muc truoc).
    """
    zone_name = zone(abs(yj))
    pos = np.zeros((NC, 6, 3))
    for i in range(NC):
        depth = np.concatenate([[0.0], np.cumsum(column_thickness(i, zone_name))])
        for l in range(6):
            x, z = OML[i] + DIRS[i]*depth[l]
            pos[i, l] = (x, yj, z)
    return pos

# =====================================================================
# 6. B5 - CAC TRAM DOC SAI
# =====================================================================
LOADS = np.atleast_2d(np.loadtxt('aerodynamic_load.txt'))   # [y F], toan duoi, da nhan he so
t_rib = lam_t(rib_lam())
rib_intervals = []                     # cac khoang [a, b] theo y ma rib chiem
for r in RIBS:
    yr = r/1000
    if abs(yr - FIX_Y) < 1e-9: a, b = FIX_Y - t_rib, FIX_Y      # rib dau mut: nam phia trong
    else:                      a, b = yr - t_rib/2, yr + t_rib/2
    rib_intervals += [(a, b), (-b, -a)]

key_y = [0.0, Y_TIPZ, FIX_Y] + [abs(v) for v in LOADS[:, 0]] + [v for ab in rib_intervals for v in ab]
yh = sorted(set(round(v, 9) for v in key_y if v >= 0))
st = [yh[0]]
for a, b in zip(yh[:-1], yh[1:]):
    n_sub = int(np.ceil((b - a)/dy - 1e-9))
    st += list(np.linspace(a, b, n_sub + 1)[1:])
st = np.array(st)
Y = np.concatenate([-st[:0:-1], st])
NS = len(Y)
POS = [section_levels(yj) for yj in Y]

def rib_of_bay(j):
    """Kiem tra khoang giua hai tram co nam trong rib khong.
    Dau vao:
      j : chi so tram (0 .. NS-2); khoang dang xet la [Y[j], Y[j+1]]
    Dau ra:
      (a, b) - khoang y (m) cua rib chua trung diem khoang; None neu khong co rib.
    """
    ym = (Y[j] + Y[j + 1])/2
    for a, b in rib_intervals:
        if a < ym < b: return a, b
    return None

# =====================================================================
# 7. NUT
# =====================================================================
node_ids = {}    # khoa -> so hieu nut
node_xyz = []    # toa do, node_xyz[n-1] la nut n
def get_node(key, xyz):
    """Lay so hieu nut theo khoa, tao nut moi neu chua co.
    Dau vao:
      key : khoa duy nhat cua nut (tuple), vd ('skin', j, i, l)
      xyz : toa do (x, y, z) (m), chi dung khi tao nut moi
    Dau ra:
      so hieu nut (int, bat dau tu 1). Cung khoa -> cung nut, nho vay cac phan tu ke nhau
      dung chung nut.
    """
    if key not in node_ids:
        node_xyz.append(np.array(xyz, dtype=float))
        node_ids[key] = len(node_xyz)
    return node_ids[key]

def skin_node(j, i, l):
    """Nut tren vo.
    Dau vao:
      j : chi so tram doc sai (0 .. NS-1)
      i : chi so cot tren duong bao (0 .. NC-1)
      l : muc nut theo chieu day (0 = OML ... 5, xem section_levels)
    Dau ra:
      so hieu nut.
    """
    return get_node(('skin', j, i, l), POS[j][i, l])

# Rib co them 2 dai phan tu chay doc mat trong vo (lap kin goc mu dam / side cap):
#   dai 1 (noi tu side cap): giua muc 3 va 4, day bang tang A
#   dai 2 (noi tu mu dam)  : giua muc 4 va 5, day bang tang B (noi suy tu dam truoc sang dam sau)
# O cot co mu dam / side cap, muc 4, 5 la nut that cua vo; o cot khac la nut "ao" cua rib.
T_A = lam_t(cap_lam('side', 1)[0])
T_B1, T_B2 = lam_t(cap_lam('cap', 1)[1]), lam_t(cap_lam('cap', 2)[1])
def level_node(j, i, l):
    """Nut o mat trong vo (muc 3, 4, 5), dung cho rib va bung dam.
    Dau vao:
      j : chi so tram doc sai
      i : chi so cot tren duong bao
      l : muc 3 (mat trong woven), 4 (sau tang A) hoac 5 (sau tang B)
    Dau ra:
      so hieu nut:
        - nut that cua vo (skin_node) neu cot co tang tuong ung: muc 3 luon co,
          muc 4 o mu dam / side cap, muc 5 o mu dam;
        - nguoc lai la nut 'ao' cua rib: offset tu muc 3 theo DIRS[i] mot doan T_A (muc 4)
          hoac T_A + tB (muc 5), tB noi suy tuyen tinh tu dam truoc sang dam sau.
    """
    kind, _ = column_region(i)
    if l == 3 or (l == 4 and kind in ('cap', 'side')) or (l == 5 and kind == 'cap'):
        return skin_node(j, i, l)
    tB = T_B1 + (T_B2 - T_B1)*(xi_of(i) - c1b)/(c2a - c1b)
    depth = T_A if l == 4 else T_A + tB
    d = np.array([DIRS[i][0], 0.0, DIRS[i][1]])
    return get_node(('rib', j, i, l), POS[j][i, 3] + d*depth)

def inner_node(j, k, r):
    """Nut trong long hop (bung dam, luoi chinh cua rib).
    Dau vao:
      j : chi so tram doc sai
      k : chi so cot theo day cung (xi = xs[k], 0 .. M)
      r : hang theo chieu cao, 0 .. N_H
    Dau ra:
      so hieu nut: r = 0 la nut muc 5 o mat duoi (cot M+k), r = N_H la nut muc 5 o mat tren
      (cot M-k), r o giua chia deu tren doan thang noi hai nut do.
      O bung dam, muc 5 la mat trong mu dam.
    """
    lo, up = M + k, M - k
    if r == 0:   return level_node(j, lo, 5)
    if r == N_H: return level_node(j, up, 5)
    a, b = node_xyz[level_node(j, lo, 5) - 1], node_xyz[level_node(j, up, 5) - 1]
    return get_node(('in', j, k, r), a + (b - a)*r/N_H)

# =====================================================================
# 8. PHAN TU KHOI 8 NUT
# =====================================================================
TYPE_NAME = {1: 'Vo thuong (3 tang)', 2: 'Vo vung dam - dai gia cuong (3 tang)',
             3: 'Mu dam (tang A, B)', 4: 'Side cap (tang A)',
             5: 'Thanh bung dam truoc', 6: 'Thanh bung dam sau', 7: 'Foam bung dam',
             8: 'Rib', 9: 'Foam lap mep sau'}
SOLID_TYPES = (7, 9)       # SOLID185 (foam dong nhat); cac TYPE con lai la SOLSH190

TETS = [(0, 1, 3, 4), (1, 2, 3, 6), (1, 4, 5, 6), (3, 4, 6, 7), (1, 3, 4, 6)]   # chia hop thanh 5 tu dien
def tet_volumes(nodes8):
    """The tich cac tu dien cua mot phan tu khoi.
    Dau vao:
      nodes8 : 8 so hieu nut theo thu tu ANSYS (I, J, K, L, M, N, O, P)
    Dau ra:
      list 5 the tich (m^3) cua 5 tu dien chia tu phan tu (TETS); tong = the tich phan tu.
    """
    X = [node_xyz[n - 1] for n in nodes8]
    return [np.dot(np.cross(X[b] - X[a], X[d] - X[a]), X[e] - X[a])/6 for a, b, d, e in TETS]

def corner_jacobians(nodes8):
    """Dinh thuc Jacobian tai 8 goc cua phan tu khoi.
    Dau vao:
      nodes8 : 8 so hieu nut theo thu tu ANSYS (I, J, K, L, M, N, O, P)
    Dau ra:
      list 8 gia tri (tich hon hop 3 canh di ra tu moi goc): 4 goc mat duoi roi 4 goc mat tren.
      Tat ca > 0 -> phan tu hop le; co gia tri <= 0 -> phan tu meo hoac nguoc chieu.
    """
    X = [node_xyz[n - 1] for n in nodes8]
    out = []
    for q in range(4):
        nx, pv = (q + 1) % 4, (q - 1) % 4
        out.append(np.dot(np.cross(X[nx] - X[q], X[pv] - X[q]), X[4 + q] - X[q]))                 # goc mat duoi
        out.append(np.dot(np.cross(X[4 + pv] - X[4 + q], X[4 + nx] - X[4 + q]), X[q] - X[4 + q]))  # goc mat tren
    return out

elems = []    # (TYPE, xep lop hoac None, ESYS, [8 nut])
def add_hex(etype, lam, esys, bottom, top):
    """Them mot phan tu khoi 8 nut vao danh sach elems.
    Dau vao:
      etype  : so hieu TYPE (xem TYPE_NAME)
      lam    : xep lop (list cac bo (vat lieu, chieu day, goc)); None voi foam SOLID185
      esys   : he toa do phan tu (11 = 0 do doc sai, 0 = tong the)
      bottom : 4 nut mat duoi (I, J, K, L) - lop 1 nam o mat nay
      top    : 4 nut tuong ung o mat tren (M, N, O, P)
    Dau ra:
      khong tra ve; them (etype, lam, esys, [8 nut]) vao elems.
      Neu the tich am thi dao chieu vong nut, van giu mat duoi / mat tren (giu chieu xep lop).
    """
    if sum(corner_jacobians(bottom + top)) < 0:
        bottom = [bottom[0], bottom[3], bottom[2], bottom[1]]
        top    = [top[0], top[3], top[2], top[1]]
    elems.append((etype, lam, esys, bottom + top))

def skin_face(j, i, l):
    """Mat tu giac cua doan vo o mot muc chieu day.
    Dau vao:
      j : chi so tram (mat nam giua tram j va j+1)
      i : chi so cot (doan vo giua cot i va i+1)
      l : muc nut (0 .. 5)
    Dau ra:
      list 4 so hieu nut [(j, i), (j, i+1), (j+1, i+1), (j+1, i)] o muc l.
    """
    return [skin_node(j, i, l), skin_node(j, i + 1, l), skin_node(j + 1, i + 1, l), skin_node(j + 1, i, l)]

def web_face(j, k, r):
    """Mat thang dung (song song mat y-z) trong bung dam.
    Dau vao:
      j : chi so tram (mat nam giua tram j va j+1)
      k : chi so cot theo day cung (xi = xs[k])
      r : hang theo chieu cao (mat nam giua hang r va r+1)
    Dau ra:
      list 4 so hieu nut [(j, r), (j+1, r), (j+1, r+1), (j, r+1)] tai cot k.
    """
    return [inner_node(j, k, r), inner_node(j + 1, k, r), inner_node(j + 1, k, r + 1), inner_node(j, k, r + 1)]

def rib_face(j, k, r):
    """O luoi chinh cua rib trong mat phang mot tram.
    Dau vao:
      j : chi so tram
      k : chi so cot theo day cung (o nam giua cot k va k+1)
      r : hang theo chieu cao (o nam giua hang r va r+1)
    Dau ra:
      list 4 so hieu nut [(k, r), (k+1, r), (k+1, r+1), (k, r+1)] tai tram j.
    """
    return [inner_node(j, k, r), inner_node(j, k + 1, r), inner_node(j, k + 1, r + 1), inner_node(j, k, r + 1)]

def band_face(j, i0, i1, la, lb):
    """O dai rib chay doc mat trong vo, trong mat phang mot tram.
    Dau vao:
      j      : chi so tram
      i0, i1 : hai cot ke nhau tren duong bao
      la, lb : hai muc nut gioi han o (3-4 cho dai 1, 4-5 cho dai 2)
    Dau ra:
      list 4 so hieu nut [(i0, la), (i1, la), (i1, lb), (i0, lb)] tai tram j (lay qua level_node).
    """
    return [level_node(j, i0, la), level_node(j, i1, la), level_node(j, i1, lb), level_node(j, i0, lb)]

K1S, K2S = col(s1b), col(s2a)    # mep side cap phia trong hop (noi bat dau / ket thuc dai 1)

for j in range(NS - 1):
    zone_name = zone(abs((Y[j] + Y[j + 1])/2))

    # --- vo: 3 tang + tang mu dam / side cap (xep lop tu ngoai vao trong)
    for i in range(NC - 1):
        kind, spar = seg_region(i)
        tiers = skin_lam(zone_name, kind)
        for l in range(3):
            add_hex(1 if kind == 'skin' else 2, tiers[l], 11, skin_face(j, i, l), skin_face(j, i, l + 1))
        A, B = cap_lam(kind, spar)
        if A: add_hex(3 if kind == 'cap' else 4, A, 11, skin_face(j, i, 3), skin_face(j, i, 4))
        if B: add_hex(3, B, 11, skin_face(j, i, 4), skin_face(j, i, 5))

    # --- bung dam: thanh truoc / foam / thanh sau, tu mu duoi len mu tren
    for spar, ka, kb in ((1, K1A, K1B), (2, K2A, K2B)):
        for k in range(ka, kb):
            for r in range(N_H):
                if k == ka or k == kb - 1:      # thanh: xep lop theo phuong x
                    add_hex(4 + spar, web_wall(), 11, web_face(j, k, r), web_face(j, k + 1, r))
                else:                           # loi foam
                    add_hex(7, None, 0, web_face(j, k, r), web_face(j, k + 1, r))

    # --- rib: giua mat sau dam truoc va mat truoc dam sau, xep lop theo phuong y
    rib = rib_of_bay(j)
    if rib:
        a, b = rib
        lam = cut_lam(rib_lam(), Y[j] - a, Y[j + 1] - a)    # phan rib nam trong khoang nay
        for k in range(K1B, K2A):
            for r in range(N_H):                                   # luoi chinh
                add_hex(8, lam, 0, rib_face(j, k, r), rib_face(j + 1, k, r))
            for i0, i1 in ((M - k, M - k - 1), (M + k, M + k + 1)):  # mat tren, mat duoi
                add_hex(8, lam, 0, band_face(j, i0, i1, 4, 5), band_face(j + 1, i0, i1, 4, 5))      # dai 2
                if K1S <= k < K2S:
                    add_hex(8, lam, 0, band_face(j, i0, i1, 3, 4), band_face(j + 1, i0, i1, 3, 4))  # dai 1

    # --- mep sau: foam lap khe giua mat trong vo duoi va vo tren
    for k in range(K_FILL, M):
        bottom = [skin_node(j, M + k, 3), skin_node(j, M + k + 1, 3), skin_node(j + 1, M + k + 1, 3), skin_node(j + 1, M + k, 3)]
        top    = [skin_node(j, M - k, 3), skin_node(j, M - k - 1, 3), skin_node(j + 1, M - k - 1, 3), skin_node(j + 1, M - k, 3)]
        add_hex(9, None, 0, bottom, top)

# =====================================================================
# 9. B7 - KIEM TRA: THE TICH DUONG, KHOI LUONG THEO TYPE
# =====================================================================
RHO = {'UD': RHO_UD, 'F': RHO_F}
def density(lam):
    """Khoi luong rieng trung binh cua mot xep lop.
    Dau vao:
      lam : xep lop (list cac bo (vat lieu, chieu day, goc)); None = foam dong nhat
    Dau ra:
      khoi luong rieng trung binh theo chieu day (kg/m^3). Dung duoc vi ANSYS co gian
      cac lop theo chieu day that cua phan tu (ty le giu nguyen).
    """
    if lam is None: return RHO_F
    return sum(RHO[m]*t for m, t, _ in lam)/lam_t(lam)

mass_type, n_type, bad = {}, {}, []
for etype, lam, esys, nodes8 in elems:
    vols = tet_volumes(nodes8)
    if min(corner_jacobians(nodes8)) <= 0: bad.append((etype, np.mean([node_xyz[n - 1] for n in nodes8], axis=0)))
    mass_type[etype] = mass_type.get(etype, 0.0) + sum(vols)*density(lam)
    n_type[etype] = n_type.get(etype, 0) + 1
for etype, cen in bad[:10]:
    print(f'  Phan tu meo: TYPE {etype} tai x, y, z = {np.round(cen*1000, 2)} mm')
assert not bad, f'{len(bad)} phan tu co the tich am / bi meo'

# nut bung dam tai tram gan yt nhat (dat tai, doc do vong)
def station_web_nodes(yt, spar):
    """Cac nut mat cat bung dam tai tram gan mot vi tri y nhat.
    Dau vao:
      yt   : vi tri y can lay (m)
      spar : 1 = dam truoc, 2 = dam sau
    Dau ra:
      (y_tram, list so hieu nut): y cua tram gan yt nhat va tat ca nut inner_node cua bung dam
      (cot ka..kb, hang 0..N_H) tai tram do.
    """
    j =int(np.argmin(abs(Y - yt)))
    ka, kb = (K1A, K1B) if spar == 1 else (K2A, K2B)
    return Y[j], [inner_node(j, k, r) for k in range(ka, kb + 1) for r in range(N_H + 1)]

# =====================================================================
# 10. VE MAT CAT (kiem tra hinh hoc)
# =====================================================================
TYPE_COLOR = {1: '#2a78d6', 2: '#eda100', 3: '#cf5829', 4: '#1baf7a', 5: '#e87ba4',
              6: '#008300', 7: '#c3c2b7', 8: '#6250d6', 9: '#9fd3e6'}

def plot_section(yt):
    """Ve mat cat cac phan tu tai tram gan mot vi tri y nhat (kiem tra hinh hoc).
    Dau vao:
      yt : vi tri y can ve (m)
    Dau ra:
      ten file PNG da ghi (DN_SOLSH190_section_y<mm>.png), gom 5 khung: toan mat cat, dam truoc,
      dam sau, mep truoc, mep sau. Lay phan tu phia +y cua tram (tram cuoi: phia -y).
    """
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon, Patch

    j = int(np.argmin(abs(Y - yt)))
    yj = Y[j]
    side = 1 if j < NS - 1 else -1          # lay cac phan tu phia +y (tram cuoi: phia -y)
    polys = []                              # (TYPE, 4 dinh (x, z) theo mm)
    for etype, lam, esys, nodes8 in elems:
        X = np.array([node_xyz[n - 1] for n in nodes8])
        on = X[np.abs(X[:, 1] - yj) < 1e-9]
        if len(on) != 4 or np.sign(X[:, 1].mean() - yj) != side: continue
        xz = on[:, [0, 2]]*1000
        cen = xz.mean(axis=0)
        polys.append((etype, xz[np.argsort(np.arctan2(xz[:, 1] - cen[1], xz[:, 0] - cen[0]))]))

    # cac khung phong to: (tieu de, x tu..den, z tu..den) theo mm
    def spar_box(xi):
        xc, zt = (xle - xi*c)*1000, zu(xi)*c*1000
        return (xc + 25, xc - 25), (zt - 25, zt + 3)
    views = [('Toan mat cat', None, None),
             ('Dam truoc (nua tren)',) + spar_box(XI1),
             ('Dam sau (nua tren)',) + spar_box(XI2),
             ('Mep truoc', (xle*1000 + 2, xle*1000 - 30), (-20, 20)),
             ('Mep sau', (45, -3), (-10, 10))]

    fig = plt.figure(figsize=(14, 13))
    gs = fig.add_gridspec(3, 2, height_ratios=[1, 1.2, 1.2])
    axes = [fig.add_subplot(gs[0, :]), fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1]),
            fig.add_subplot(gs[2, 0]), fig.add_subplot(gs[2, 1])]
    for ax, (title, xlim, zlim) in zip(axes, views):
        for etype, pts in sorted(polys, key=lambda p: p[0] != 8):      # ve rib truoc (nam duoi)
            ax.add_patch(Polygon(pts, fc=TYPE_COLOR[etype], ec='#0b0b0b',
                                 lw=0.15 if xlim is None else 0.4, alpha=0.5 if etype == 8 else 1.0))
        ax.set_aspect('equal')
        ax.autoscale_view()
        if xlim is None:
            ax.set_xlim(max(ax.get_xlim()), min(ax.get_xlim()))        # mep truoc ben trai
        else:
            ax.set_xlim(*xlim); ax.set_ylim(*zlim)
        ax.set_title(f'{title}, y = {yj:.3f} m ({zone(abs(yj))})', fontsize=10)
        ax.set_xlabel('x (mm)'); ax.set_ylabel('z (mm)')
        ax.grid(True, color='#e5e4df', lw=0.5); ax.set_axisbelow(True)
    used = sorted(set(p[0] for p in polys))
    axes[0].legend(handles=[Patch(fc=TYPE_COLOR[t], label=f'TYPE {t}: {TYPE_NAME[t]}') for t in used],
                   loc='upper center', bbox_to_anchor=(0.5, -0.25), ncol=3, fontsize=8, frameon=False)
    fig.tight_layout()
    fname = f'DN_SOLSH190_section_y{round(yj*1000):04d}.png'
    fig.savefig(fname, dpi=200)
    plt.close(fig)
    return fname

if PLOT_SECTIONS:
    for yt in SECTION_Y:
        print('Da ve mat cat:', plot_section(yt))

# =====================================================================
# 11. GHI APDL
# =====================================================================
# cac nut dat tai / doc ket qua (lay truoc khi ghi de danh sach nut da day du)
LOAD_NODES = [(Fl, share, station_web_nodes(yl, spar)[1])
              for yl, Fl in LOADS for spar, share in ((1, FRONT_SHARE), (2, 1 - FRONT_SHARE))]
OUT_Y = [-1.2, -0.6, 0.0, 0.3, 0.6, 0.9, 1.2, 1.4]
OUT_NODES = [(station_web_nodes(yy, 1), station_web_nodes(yy, 2)[1]) for yy in OUT_Y]

SECS = {}      # xep lop -> so hieu section
def secid(lam):
    """So hieu section ANSYS cua mot xep lop.
    Dau vao:
      lam : xep lop (list cac bo (vat lieu, chieu day, goc))
    Dau ra:
      so hieu section (int); xep lop chua gap thi cap so moi va luu vao SECS.
    """
    key =tuple(lam)
    if key not in SECS: SECS[key] = len(SECS) + 1
    return SECS[key]
MATID = {'UD': 1, 'F': 2}

L = []
w = L.append
w('! =====================================================================')
w('! Mo hinh KHOI nhieu lop toan bo duoi ngang DN - sinh tu gen_apdl_for_DN_SOLSH190.py')
w('! NACA 0015, day cung 550 mm, sai -1.5..1.5 m, ngam chat tai hai dau y = +-1.5 m')
w('! Don vi SI (m, kg, N, Pa).  x: huong ve phia truoc, y: doc sai, z: len')
w('! Vo = 3 tang (woven ngoai / loi / woven trong), mu dam = tang A + B, offset thang dung o vung dam')
w('! SOLSH190: lop 1 o mat I-J-K-L; chieu day lop duoc co gian theo chieu day that cua phan tu')
w('! SOLID185: foam bung dam, foam lap mep sau')
w('! Huong 0 do cua lop vo / bung dam: doc sai (LOCAL 11); rib: truc x tong the')
w('! =====================================================================')
w('FINISH')
w('/CLEAR,NOSTART')
w('/TITLE,DN horizontal tail - layered solid model (SOLSH190)')
w('/PREP7')
w('/NERR,200,10000')
for t in TYPE_NAME:
    if t in SOLID_TYPES:
        w(f'ET,{t},SOLID185')
        w(f'KEYOPT,{t},2,2           ! enhanced strain, tranh khoa cat')
    else:
        w(f'ET,{t},SOLSH190')
for t, nm in TYPE_NAME.items(): w(f'! TYPE {t}: {nm}')
w('!')
w('! --- Vat lieu 1: lop UD AS4/3501-6 (vi co nhu ply.m; nu23, G23 theo Foye nhu ply3D.m)')
w(f'MP,EX,1,{E1:.6e}'); w(f'MP,EY,1,{E2:.6e}'); w(f'MP,EZ,1,{E2:.6e}')
w(f'MP,PRXY,1,{nu12:.6f}'); w(f'MP,PRYZ,1,{nu23:.6f}'); w(f'MP,PRXZ,1,{nu12:.6f}')
w(f'MP,GXY,1,{G12:.6e}'); w(f'MP,GYZ,1,{G23:.6e}'); w(f'MP,GXZ,1,{G12:.6e}')
w(f'MP,DENS,1,{RHO_UD:.4f}')
w('! --- Vat lieu 2: PVC foam (PVC_Foam.m)')
w(f'MP,EX,2,{E_F:.6e}'); w(f'MP,PRXY,2,{NU_F}'); w(f'MP,DENS,2,{RHO_F}')
w(f'! Chieu day 1 lop UD = {T_UD*1e3:.5f} mm; woven = 2 lop UD +-45 (nhu code MATLAB)')
w('!')
w('! --- He toa do dinh huong: truc x cuc bo // truc y tong the (0 do doc sai)')
w('LOCAL,11,0,0,0,0,90')
w('CSYS,0')
w('!')
# gan so hieu section truoc khi ghi
elem_rows = [(etype, 0 if lam is None else secid(lam), esys, nodes8) for etype, lam, esys, nodes8 in elems]
w('! --- Section (SECDATA: lop 1 = mat duoi I-J-K-L cua phan tu)')
for lam, sid in sorted(SECS.items(), key=lambda kv: kv[1]):
    w(f'SECTYPE,{sid},SHELL')
    for m, t, th in lam:
        w(f'SECDATA,{t:.8f},{MATID[m]},{th:.1f},3')
w('!')
w('! --- Nut')
for n, (x, y, z) in enumerate(node_xyz, start=1):
    w(f'N,{n},{x:.7f},{y:.7f},{z:.7f}')
w('!')
w('! --- Phan tu')
cur = None
for etype, sid, esys, nodes8 in sorted(elem_rows, key=lambda e: e[:3]):
    if (etype, sid, esys) != cur:
        w(f'TYPE,{etype}')
        if sid: w(f'SECNUM,{sid}')
        else:   w('MAT,2')
        w(f'ESYS,{esys}')
        cur = (etype, sid, esys)
    w('E,' + ','.join(str(n) for n in nodes8))
w('ESYS,0')
w('MAT,1')
w('/VUP,1,Z')
w('/VIEW,1,-1,-1,1')
w('/AUTO,1')
w('EPLOT')
w('FINISH')
w('!')
w('! =================== 1. Phan tich tinh: tai khi dong + trong luong ===================')
w('/SOLU')
w('ANTYPE,STATIC')
w('IRLF,-1                 ! in "PRECISE MASS SUMMARY" va khoi luong theo TYPE trong output')
w(f'NSEL,S,LOC,Y,{FIX_Y-1e-5},{FIX_Y+1e-5}')
w(f'NSEL,A,LOC,Y,{-FIX_Y-1e-5},{-FIX_Y+1e-5}')
w('D,ALL,ALL')
w('NSEL,ALL')
w(f'ACEL,0,0,{G_ACC}            ! trong luong ban than theo -z')
w(f'! Luc tap trung tu aerodynamic_load.txt: {FRONT_SHARE:.0%} vao bung dam truoc, phan con lai vao bung dam sau')
w('! (chia deu cho moi nut cua mat cat bung dam tai tram do)')
for Fl, share, ns in LOAD_NODES:
    for n in ns: w(f'F,{n},FZ,{Fl*share/len(ns):.6f}')
w('SOLVE')
w('*GET,MTOT,ELEM,0,MTOT,X  ! tong khoi luong mo hinh (can IRLF,-1 truoc SOLVE)')
w('FINISH')
w('/POST1')
w('SET,LAST')
w(f'*CFOPEN,{RES},txt')
w('*VWRITE,MTOT')
w("('Tong khoi luong duoi ngang: ',F10.3,' kg')")
w('*VWRITE')
w("('Do vong UZ trung binh tai bung dam truoc / dam sau (mm)')")
for (ya, ns1), ns2 in OUT_NODES:
    for sparID, ns in ((1, ns1), (2, ns2)):
        w('UZS=0')
        for n in ns:
            w(f'*GET,UZN,NODE,{n},U,Z')
            w('UZS=UZS+UZN')
        w(f'UZ{sparID}=UZS/{len(ns)}*1000')
    w(f'YST={ya:.4f}')
    w('*VWRITE,YST,UZ1,UZ2')
    w("('  y = ',F8.3,' m   UZ dam truoc = ',F10.4,' mm   UZ dam sau = ',F10.4,' mm')")
w('*CFCLOS')
w('FINISH')
w('!')
w('! =================== 2. Phan tich dao dong rieng ===================')
w('/SOLU')
w('ANTYPE,MODAL,NEW')
w('FDELE,ALL,ALL')
w('ACEL,0,0,0')
w(f'NSEL,S,LOC,Y,{FIX_Y-1e-5},{FIX_Y+1e-5}')
w(f'NSEL,A,LOC,Y,{-FIX_Y-1e-5},{-FIX_Y+1e-5}')
w('D,ALL,ALL')
w('NSEL,ALL')
w(f'MODOPT,LANB,{NMODE}')
w(f'MXPAND,{NMODE}')
w('SOLVE')
w('FINISH')
w('/POST1')
w('SET,LIST')
w(f'*CFOPEN,{RES},txt,,APPEND')
w('*VWRITE')
w("('Tan so rieng (Hz)')")
w(f'*DO,II,1,{NMODE}')
w('*GET,FRQ,MODE,II,FREQ')
w('*VWRITE,II,FRQ')
w("('  Mode ',F4.0,'   f = ',F10.4,' Hz')")
w('*ENDDO')
w('*CFCLOS')
w('SET,1,1')
w('/VUP,1,Z')
w('/VIEW,1,-1,-1,1')
w('/AUTO,1')
w('PLDISP,1')
w('! Xem cac mode khac: SET,1,<mode>  roi  PLNSOL,U,SUM')

apdl_text = '\n'.join(L) + '\n'
out_paths = []
for d in OUT_DIRS:
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, OUT)
    with open(p, 'w', encoding='ascii', errors='replace') as fh:
        fh.write(apdl_text)
    out_paths.append(os.path.abspath(p))

# =====================================================================
# 12. TOM TAT
# =====================================================================
print(f'Cot theo day cung: {M+1}, tram doc sai: {NS}, nut: {len(node_xyz)}, phan tu: {len(elems)}, section: {len(SECS)}')
print(f'Foam lap mep sau tu xi = {xs[K_FILL]:.3f}')
tot = 0.0
for t in sorted(mass_type):
    print(f'  TYPE {t} {TYPE_NAME[t]:38s} {n_type[t]:7d} pt  {mass_type[t]:8.3f} kg')
    tot += mass_type[t]
print(f'  Tong khoi luong duoi ngang: {tot:.3f} kg')
groups = {'Vo (TYPE 1, 2)': (1, 2), 'Mu dam + side cap (3, 4)': (3, 4),
          'Bung dam (5, 6, 7)': (5, 6, 7), 'Rib (8)': (8,), 'Foam mep sau (9)': (9,)}
print('  ' + ', '.join(f'{g} {sum(mass_type.get(t, 0) for t in ts):.3f} kg' for g, ts in groups.items()))
for p in out_paths:
    print(f'Da ghi {p}')
