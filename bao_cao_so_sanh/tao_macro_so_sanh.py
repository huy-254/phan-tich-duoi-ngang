# -*- coding: utf-8 -*-
"""
tao_macro_so_sanh.py - Sinh cac macro APDL bo sung de so sanh MATLAB - SOLSH190 (duoi ngang).

Khong sua file .inp goc. Doc file .inp goc, roi ghi vao thu muc mo hinh SOLSH190:
  loads_design_SOLSH190.mac (trich nguyen cac lenh F cua input goc)
  post_sup_SOLSH190.mac     (giai lai tai thiet ke, modal NMODE_SUP mode, xuat chuyen vi nut thanh dam)
  run_all_SOLSH190.inp      (chay input goc roi chay bo sung)
Nut dung de doc chuyen vi (thanh dam) xac dinh bang ESEL theo TYPE trong APDL, khong can liet ke.

Chay:  py -3 tao_macro_so_sanh.py
"""
import os

FOLDER = r'E:\luan an\ve lai UAV - ANSYS\APDL duoi ngang SOLSH190'
INPUT_NAME = 'APDL_for_DN_SOLSH190'
NMODE_SUP = 30          # so mode cua lan modal bo sung (cac mode cuc bo cua vo xen giua cac mode dam)

POST_HEADER = ['/PAGE,99999999,256,99999999,240', '/HEADER,OFF,OFF,OFF,OFF,ON,OFF', '/FORMAT,10,G,16,8']


def prnsol_block(file_name):
    """Lenh ghi chuyen vi (UX, UY, UZ) cua cac nut thanh dam ra file text."""
    return ['CMSEL,S,WEBN', f'/OUTPUT,{file_name},txt', 'PRNSOL,U,COMP', '/OUTPUT', 'ALLSEL']


lines = open(os.path.join(FOLDER, INPUT_NAME + '.inp'), encoding='ascii', errors='replace').read().splitlines()

# Lenh F cua tai thiet ke nam giua 'ACEL,0,0,9.81' va 'SOLVE' dau tien sau do
start = None
for index in range(len(lines)):
    if lines[index].startswith('ACEL,0,0,9.81'):
        start = index
        break
end = start
while not lines[end].startswith('SOLVE'):
    end = end + 1
force_lines = []
for line in lines[start:end]:
    if line.startswith('F,'):
        force_lines.append(line)

with open(os.path.join(FOLDER, 'loads_design_SOLSH190.mac'), 'w') as output_file:
    output_file.write(f'! Trich nguyen {len(force_lines)} lenh F (tai khi dong) cua {INPUT_NAME}.inp - tao boi tao_macro_so_sanh.py\n')
    output_file.write('\n'.join(force_lines) + '\n')

post = ['! post_sup_SOLSH190.mac - chay sau APDL_for_DN_SOLSH190.inp (tao boi tao_macro_so_sanh.py)',
        'FINISH',
        '/FILNAME,DN_SOLSH190_sup',
        '/PREP7',
        'ESEL,S,TYPE,,5,7', 'NSLE,S', 'CM,WEBN,NODE', 'ALLSEL',
        'FINISH',
        '! ---- 1. Tinh: tai thiet ke (lenh F cua input goc) + trong luong, cung dieu kien ngam',
        '/SOLU', 'ANTYPE,STATIC,NEW', 'FDELE,ALL,ALL', 'ACEL,0,0,9.81',
        '/INPUT,loads_design_SOLSH190,mac', 'SOLVE', 'FINISH',
        '/POST1', 'SET,LAST'] + POST_HEADER + prnsol_block('sup_SOLSH190_static_design') + ['FINISH',
        f'! ---- 2. Modal {NMODE_SUP} mode',
        '/SOLU', 'ANTYPE,MODAL,NEW', 'FDELE,ALL,ALL', 'ACEL,0,0,0',
        f'MODOPT,LANB,{NMODE_SUP}', f'MXPAND,{NMODE_SUP}', 'SOLVE', 'FINISH',
        '/POST1'] + POST_HEADER + [
        f'/OUTPUT,sup_SOLSH190_freq{NMODE_SUP},txt', 'SET,LIST', '/OUTPUT',
        f'*DO,II,1,{NMODE_SUP}', 'SET,1,II'] + prnsol_block(f'sup_SOLSH190_m{NMODE_SUP}_mode%II%') + ['*ENDDO', 'FINISH']

with open(os.path.join(FOLDER, 'post_sup_SOLSH190.mac'), 'w') as output_file:
    output_file.write('\n'.join(post) + '\n')
with open(os.path.join(FOLDER, 'run_all_SOLSH190.inp'), 'w') as output_file:
    output_file.write(f'/BATCH\n/INPUT,{INPUT_NAME},inp\n/INPUT,post_sup_SOLSH190,mac\n')

# Anh dang dao dong 3D (chi doc file ket qua DN_SOLSH190_sup.rst, khong giai lai).
# Chay rieng:  ANSYS231.exe -b -np 1 -j anh_mode -i anh_mode_SOLSH190.mac -o anh_mode.out
# ANSYS ghi anh_mode000.png, anh_mode001.png, ... (mode 1, 2, ...)
NMODE_IMAGE = 6         # so mode SOLSH190 duoi 300 Hz
image_macro = ['/BATCH', '/POST1', 'FILE,DN_SOLSH190_sup,rst',
               '/RGB,INDEX,100,100,100,0', '/RGB,INDEX,0,0,0,15',      # nen trang, chu den
               '/SHOW,PNG', '/GFILE,1400', 'PNGR,COMP,1,-1',
               '/VUP,1,Z', '/VIEW,1,-0.709,-0.497,0.5', '/AUTO,1', '/TRIAD,OFF', '/PLOPTS,DATE,0', '/PLOPTS,WP,0',
               '/EDGE,1,0', '/GLINE,1,-1']
for mode_number in range(1, NMODE_IMAGE + 1):
    image_macro.append(f'SET,1,{mode_number}')
    image_macro.append(f'/TITLE,SOLSH190 - Mode {mode_number}')
    image_macro.append('PLNSOL,U,SUM,2')
image_macro = image_macro + ['/SHOW,CLOSE', 'FINISH']
with open(os.path.join(FOLDER, 'anh_mode_SOLSH190.mac'), 'w') as output_file:
    output_file.write('\n'.join(image_macro) + '\n')

# Ung suat tung lop cho tinh ben (tai thiet ke).
# SOLSH190 mac dinh chi luu ket qua mat duoi lop dau va mat tren lop cuoi; KEYOPT(8) = 1 de luu moi lop,
# vi vay phai giai lai bai toan tinh. Mo lai database cua lan chay bo sung (co san luoi, section, ngam).
# Chay rieng:  ANSYS231.exe -b -np 8 -j ben -i do_ben_SOLSH190.mac -o ben.out
# Ket qua: ben_ung_suat_lop.txt, moi dong: so lop, so phan tu, S1 (doc soi), S2 (ngang soi), S12 (cat) (Pa),
# o giua chieu day lop (SHELL,MID), trung binh tai tam phan tu, he toa do lop (RSYS,LSYS).
#          ben_kiem_tra_PRESOL.txt: PRESOL cua vai phan tu de doi chieu voi ETABLE.
LAYERED_TYPES = [1, 2, 3, 4, 5, 6, 8]       # cac TYPE SOLSH190 (7, 9 la foam SOLID185)
N_LAYER_MAX = 12                            # so lop nhieu nhat cua mot section trong input
strength_macro = ['/BATCH', 'RESUME,DN_SOLSH190_sup,db', '/FILNAME,DN_SOLSH190_ben', '/PREP7']
for element_type in LAYERED_TYPES:
    strength_macro.append(f'KEYOPT,{element_type},8,1')
strength_macro = strength_macro + [
    'FINISH',
    '/SOLU', 'ANTYPE,STATIC,NEW', 'FDELE,ALL,ALL', 'ACEL,0,0,9.81',
    '/INPUT,loads_design_SOLSH190,mac', 'SOLVE', 'FINISH',
    '/POST1', 'SET,LAST', 'RSYS,LSYS', 'SHELL,MID',
    'ESEL,NONE']
for element_type in LAYERED_TYPES:
    strength_macro.append(f'ESEL,A,TYPE,,{element_type}')
strength_macro = strength_macro + [
    '*GET,EMAX,ELEM,0,NUM,MAXD',
    '*DEL,EID,,NOPR', '*DEL,ESTAT,,NOPR', '*DEL,SX1,,NOPR', '*DEL,SY1,,NOPR', '*DEL,SXY1,,NOPR',
    '*DIM,EID,ARRAY,EMAX', '*DIM,ESTAT,ARRAY,EMAX',
    '*DIM,SX1,ARRAY,EMAX', '*DIM,SY1,ARRAY,EMAX', '*DIM,SXY1,ARRAY,EMAX',
    '*VFILL,EID,RAMP,1,1',
    '*VGET,ESTAT,ELEM,1,ESEL',
    '*CFOPEN,ben_ung_suat_lop,txt',
    f'*DO,LL,1,{N_LAYER_MAX}',
    'LAYER,LL',
    'ETABLE,ESX,S,X', 'ETABLE,ESY,S,Y', 'ETABLE,ESXY,S,XY',
    '*VGET,SX1,ELEM,1,ETAB,ESX', '*VGET,SY1,ELEM,1,ETAB,ESY', '*VGET,SXY1,ELEM,1,ETAB,ESXY',
    '*VMASK,ESTAT',
    '*VWRITE,LL,EID(1),SX1(1),SY1(1),SXY1(1)',
    '(F4.0,F9.0,3E15.6)',
    '*ENDDO',
    '*CFCLOS',
    '! Doi chieu: PRESOL lop 1 va lop 2 cua 3 phan tu dau tien moi TYPE 1, 3, 5',
    '/PAGE,99999999,256,99999999,240', '/HEADER,OFF,OFF,OFF,OFF,ON,OFF', '/FORMAT,10,G,16,8',
    '/OUTPUT,ben_kiem_tra_PRESOL,txt']
for element_type in (1, 3, 5):
    strength_macro = strength_macro + [
        f'ESEL,S,TYPE,,{element_type}', '*GET,E0,ELEM,0,NUM,MIN', 'ESEL,S,ELEM,,E0,E0+2',
        'LAYER,1', 'PRESOL,S,COMP', 'LAYER,2', 'PRESOL,S,COMP']
strength_macro = strength_macro + ['/OUTPUT', 'ALLSEL', 'FINISH']
with open(os.path.join(FOLDER, 'do_ben_SOLSH190.mac'), 'w') as output_file:
    output_file.write('\n'.join(strength_macro) + '\n')
print(f'Da ghi macro: {len(force_lines)} lenh F, modal bo sung {NMODE_SUP} mode, anh {NMODE_IMAGE} mode, tinh ben')
