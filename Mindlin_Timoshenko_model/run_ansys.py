# -*- coding: utf-8 -*-
"""
run_ansys.py - Chay mo hinh SOLSH190 cua duoi ngang de lay so lieu doi chieu cho mo hinh tam.
Dung lai nguyen luoi cua ../APDL_for_DN_SOLSH190.inp (khong sua file goc). Cac bai toan:
  design : ngam y = +-1.5 m, tai thiet ke + trong luong
  mode k : ngam y = +-1.5 m, dao dong rieng
  Mx, My : cong xon, ngam y = -1.5 m, mo men 100 N.m dat tai y = +1.5 m qua RBE3
Ket qua rut gon ghi vao ansys/.   Chay: py -3 run_ansys.py [--post]   (--post: chi xu ly lai ket qua)
"""
import os, re, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'ansys')
WORK = r'E:\luan an\ve lai UAV - ANSYS\APDL duoi ngang SOLSH190\chan_doan_tam_Mindlin'
EXE = r'C:\Program Files\ANSYS Inc\v231\ansys\bin\winx64\ANSYS231.exe'
C, XI1, XI2, L, NMODE = 0.55, 0.1618, 0.6909, 1.5, 12
src = open(os.path.join(HERE, '..', 'APDL_for_DN_SOLSH190.inp')).read().split('\n')
i1 = next(i for i, l in enumerate(src) if '1. Phan tich tinh' in l)
model = src[:i1]
forces = [l for l in src[i1:] if l.startswith('F,')]
X, web, skin, typ = {}, set(), set(), 0
for l in model:
    p = l.split(',')
    if p[0] == 'N': X[int(p[1])] = tuple(map(float, p[2:5]))
    elif p[0] == 'TYPE': typ = int(p[1])
    elif p[0] == 'E':
        if typ in (5, 6, 7): web.update(map(int, p[1:]))
        elif typ in (1, 2): skin.update(map(int, p[1:]))
MASTER = max(X) + 1

def dump(name):
    return ['ESEL,S,TYPE,,1,7', 'NSLE,S', f'/OUTPUT,u_{name},txt', 'PRNSOL,U,COMP', '/OUTPUT', 'ALLSEL']
FMT = ['/PAGE,99999999,256,99999999,240', '/HEADER,OFF,OFF,OFF,OFF,ON,OFF', '/FORMAT,10,G,16,8']
FIX = [f'NSEL,S,LOC,Y,{-L-1e-5},{-L+1e-5}', f'NSEL,A,LOC,Y,{L-1e-5},{L+1e-5}', 'D,ALL,ALL', 'NSEL,ALL']
apdl = model + ['/SOLU', 'ANTYPE,STATIC', 'IRLF,-1'] + FIX + ['ACEL,0,0,9.81'] + forces + [
    'SOLVE', '*GET,MTOT,ELEM,0,MTOT,X', 'FINISH', '*CFOPEN,mass,txt', '*VWRITE,MTOT', '(F12.5)', '*CFCLOS',
    '/POST1', 'SET,LAST'] + FMT + dump('design') + [
    'FINISH', '/SOLU', 'ANTYPE,MODAL,NEW', 'FDELE,ALL,ALL', 'ACEL,0,0,0', f'MODOPT,LANB,{NMODE}', f'MXPAND,{NMODE}',
    'SOLVE', 'FINISH', '/POST1'] + FMT + ['*CFOPEN,freq,txt', f'*DO,II,1,{NMODE}', '*GET,FRQ,MODE,II,FREQ',
    '*VWRITE,FRQ', '(F14.5)', '*ENDDO', '*CFCLOS']
for k in range(1, NMODE + 1): apdl += [f'SET,1,{k}'] + dump(f'mode{k}')
apdl += ['FINISH', '/PREP7', f'N,{MASTER},{C*(1-(XI1+XI2)/2):.6f},{L},0', 'ET,20,MASS21', 'R,20,1e-6,1e-6,1e-6,1e-9,1e-9,1e-9',
    'TYPE,20', 'REAL,20', f'E,{MASTER}', f'NSEL,S,LOC,Y,{L-1e-5},{L+1e-5}', 'DDELE,ALL,ALL', f'NSEL,U,NODE,,{MASTER}',
    'CM,TIPS,NODE', 'NSEL,ALL', f'RBE3,{MASTER},ALL,TIPS', 'FINISH', '/SOLU', 'ANTYPE,STATIC,NEW',
    f'F,{MASTER},MX,100', 'SOLVE', f'FDELE,{MASTER},ALL', f'F,{MASTER},MY,100', 'SOLVE', 'FINISH', '/POST1'] + FMT
for k, n in ((1, 'Mx'), (2, 'My')): apdl += [f'SET,{k}'] + dump(n)
apdl += ['FINISH']

if '--post' not in sys.argv:
    os.makedirs(WORK, exist_ok=True)
    open(os.path.join(WORK, 'tam_DN.inp'), 'w').write('\n'.join(apdl) + '\n')
    subprocess.run([EXE, '-b', '-np', '8', '-j', 'tam_DN', '-i', 'tam_DN.inp', '-o', 'tam_DN.out'], cwd=WORK)

# --- Rut gon ket qua
num = re.compile(r'[-+]?\d*\.\d+(?:[Ee][-+]?\d+)?')
def read(name):
    U = {}
    for l in open(os.path.join(WORK, f'u_{name}.txt')):
        p = l.split(None, 1)
        if len(p) == 2 and p[0].isdigit():
            v = num.findall(p[1])
            if len(v) == 4: U[int(p[0])] = (float(v[0]), float(v[2]))
    return U
xm = C*(1 - (XI1 + XI2)/2); st = {}
for n in web:
    x, y, z = X[n]; st.setdefault(round(y, 6), ([], []))[0 if x > xm else 1].append(n)
ys = sorted(st)
# Nut mat ngoai (OML): |z| lon nhat tai moi (x, y); mep truoc co 1 nut
up = np.loadtxt(os.path.join(HERE, '..', 'upper_point_DN.dat'))[:, [0, 2]]; up = up[np.argsort(up[:, 0])]/up[:, 0].max()
oml = {}
for n in skin:
    x, y, z = X[n]; xi = min(max(1 - x/C, 0), 1)
    if abs(abs(z) - C*np.interp(np.sqrt(xi), np.sqrt(up[:, 0]), up[:, 1])) < 2e-6: oml.setdefault((round(y, 6), round(x, 6)), []).append(n)
keys = sorted(k for k, v in oml.items() if len(v) == 2)
def spar(U):
    m = lambda ns, c: np.mean([U[n][c] for n in ns])
    return np.array([[y, C*(1-XI1), C*(1-XI2), m(st[y][0], 0), m(st[y][0], 1), m(st[y][1], 0), m(st[y][1], 1)] for y in ys])
def surf(U): return np.array([np.mean([U[n] for n in oml[k]], axis=0) for k in keys])
save = lambda n, a, f='%.7e': np.savetxt(os.path.join(OUT, n), a, fmt=f)
modes, W, Us = [], [], []
sy = min(ys, key=lambda v: abs(v - 0.6)); sec = [n for n in skin if abs(X[n][1] - sy) < 1e-6]
for n in ('design', 'Mx', 'My'):
    U = read(n); save(f'ansys_{n}.txt', spar(U))
    if n == 'My': save('section_y0600_My.txt', np.array([[X[k][0], X[k][2], *U[k]] for k in sec]))
for k in range(1, NMODE + 1):
    U = read(f'mode{k}'); s = spar(U); modes.append(np.c_[np.full(len(s), k), s]); q = surf(U); W.append(q[:, 1]); Us.append(q[:, 0])
save('ansys_modes.txt', np.vstack(modes))
# Ty le chuyen dong nguoc chieu cua hai mat vo (0 = cung chieu, 1 = nguoc chieu hoan toan), theo UZ tren OML
opp = []
for k in range(1, NMODE + 1):
    U = read(f'mode{k}'); q = np.array([[U[a][1], U[b][1]] for a, b in (oml[v] for v in keys)])
    dif, avg = np.sum((q[:, 0]-q[:, 1])**2), np.sum((q[:, 0]+q[:, 1])**2); opp.append(dif/(dif+avg))
save('ansys_opposite.txt', np.array(opp), '%.4f'); print('ty le nguoc chieu', np.round(opp, 3))
K = np.array(keys); save('ansys_modes_w.txt', np.c_[K, np.array(W).T]); save('ansys_modes_u.txt', np.c_[K, np.array(Us).T])
save('ansys_freq.txt', np.loadtxt(os.path.join(WORK, 'freq.txt')), '%.5f')
save('ansys_mass.txt', np.atleast_1d(np.loadtxt(os.path.join(WORK, 'mass.txt'))), '%.5f')
save('tip_nodes.txt', np.array([[x, z] for x, y, z in X.values() if abs(y - L) < 1e-6]))
print('tram', len(ys), 'nut OML', len(keys), 'y mat cat', sy, 'tan so', np.loadtxt(os.path.join(OUT, 'ansys_freq.txt')))
