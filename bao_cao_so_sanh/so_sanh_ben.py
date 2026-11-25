# -*- coding: utf-8 -*-
"""
so_sanh_ben.py - So sanh chi so pha huy Tsai-Hill (nghich dao he so an toan) giua MATLAB va APDL SOLSH190.

Dau vao:
  ../ket_qua_MATLAB_so_sanh.mat               (xuat_ket_qua_MATLAB.m: f_TH_fiber, f_TH_core, gioi han ben)
  E:\\...\\APDL duoi ngang SOLSH190\\APDL_for_DN_SOLSH190.inp   (nut, phan tu, section)
  E:\\...\\APDL duoi ngang SOLSH190\\ben_ung_suat_lop.txt        (do_ben_SOLSH190.mac: ung suat tung lop)

Cach tinh phia SOLSH190:
  Moi phan tu, moi lop: ung suat S1 (doc soi), S2 (ngang soi), S12 (cat) o giua chieu day lop, tai tam phan tu.
  Chi so Tsai-Hill giong THstrength.m:
    f = sqrt((S1/X)^2 - S1*S2/X^2 + (S2/Y)^2 + (S12/S)^2)
    X = ben keo doc neu S1 > 0, ben nen doc neu S1 <= 0; Y tuong tu theo S2; S = ben cat.
  Lop carbon dung gioi han ben UD, lop foam dung gioi han ben foam (cung gia tri voi MATLAB).
  Gom theo chi tiet (TYPE, tren/duoi, dam truoc/sau) va theo tram |y| (luoi y cua MATLAB, buoc 0.02 m),
  lay gia tri lon nhat. Foam thanh dam (SOLID185) khong tinh.

Dau ra (thu muc nay): ben_Tsai_Hill.png, ket_qua_ben.json
"""
import os
import json
import numpy as np
import scipy.io
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

THIS_FOLDER = os.path.dirname(os.path.abspath(__file__))
PROJECT_FOLDER = os.path.dirname(THIS_FOLDER)
SOLSH190_FOLDER = r'E:\luan an\ve lai UAV - ANSYS\APDL duoi ngang SOLSH190'

CHORD = 0.55
LEADING_EDGE_X = 0.55
FRONT_SPAR_POSITION = 0.1618
REAR_SPAR_POSITION = 0.6909
DIVIDING_X = LEADING_EDGE_X - (FRONT_SPAR_POSITION + REAR_SPAR_POSITION) / 2 * CHORD   # x > DIVIDING_X: dam truoc
Y_CLAMP_ZONE = 1.45          # |y| >= 1.45 m: vung xep lop sat ngam (giong MATLAB)
FOAM_MATERIAL = 2            # so hieu vat lieu foam trong input APDL

plt.rcParams.update({
    'font.size': 9,
    'axes.spines.top': False,
    'axes.spines.right': False,
    'axes.grid': True,
    'grid.color': '#e5e4df',
    'grid.linewidth': 0.6,
    'legend.frameon': False,
})


# =============================================================================
# 1. Doc MATLAB
# =============================================================================
matlab_data = scipy.io.loadmat(os.path.join(PROJECT_FOLDER, 'ket_qua_MATLAB_so_sanh.mat'))
matlab_y = matlab_data['y_half'].ravel()
matlab_fiber = matlab_data['f_TH_fiber']
matlab_core = matlab_data['f_TH_core']
matlab_names = []
for name in matlab_data['ben_names'].ravel():
    matlab_names.append(str(np.squeeze(name)))
strength_UD = matlab_data['strength_UD'].ravel().astype(float)     # [keo doc, nen doc, keo ngang, nen ngang, cat] (Pa)
strength_core = matlab_data['strength_core'].ravel().astype(float) # MATLAB luu so nguyen int32: phai doi sang so thuc, tranh tran so khi binh phuong


def matlab_column(name):
    """Chi so cot cua mot chi tiet trong f_TH_fiber / f_TH_core."""
    return matlab_names.index(name)


# =============================================================================
# 2. Doc mo hinh APDL: nut, section (vat lieu tung lop), phan tu (TYPE, section, nut)
# =============================================================================
node_xyz = {}
section_materials = {}         # so section -> list vat lieu cua tung lop
element_type = {}
element_section = {}
element_nodes = {}
current_section_id = None
current_type = None
current_secnum = 0
for line in open(os.path.join(SOLSH190_FOLDER, 'APDL_for_DN_SOLSH190.inp'), encoding='ascii', errors='replace'):
    if line.startswith('N,'):
        parts = line.split(',')
        node_xyz[int(parts[1])] = (float(parts[2]), float(parts[3]), float(parts[4]))
    elif line.startswith('SECTYPE,'):
        current_section_id = int(line.split(',')[1])
        section_materials[current_section_id] = []
    elif line.startswith('SECDATA,'):
        section_materials[current_section_id].append(int(line.split(',')[2]))
    elif line.startswith('TYPE,'):
        current_type = int(line.split(',')[1])
    elif line.startswith('SECNUM,'):
        current_secnum = int(line.split(',')[1])
    elif line.startswith('MAT,'):
        current_secnum = 0
    elif line.startswith('E,'):
        element_number = len(element_type) + 1           # ANSYS danh so phan tu lien tiep tu 1
        nodes = []
        for value in line.split(',')[1:]:
            nodes.append(int(value))
        element_type[element_number] = current_type
        element_section[element_number] = current_secnum
        element_nodes[element_number] = nodes
    elif line.startswith('/SOLU'):
        break
print('So phan tu', len(element_type), 'so section', len(section_materials))


def element_centroid(element_number):
    points = []
    for node in element_nodes[element_number]:
        points.append(node_xyz[node])
    return np.mean(np.array(points), axis=0)


# =============================================================================
# 3. Doc ung suat tung lop va tinh Tsai-Hill
# =============================================================================
def tsai_hill(s1, s2, s12, strength):
    """Chi so Tsai-Hill (giong THstrength.m) cho cac mang ung suat s1, s2, s12 (Pa)."""
    longitudinal_strength = np.where(s1 > 0, strength[0], strength[1])
    transverse_strength = np.where(s2 > 0, strength[2], strength[3])
    value = (s1 / longitudinal_strength) ** 2 - s1 * s2 / longitudinal_strength ** 2 \
        + (s2 / transverse_strength) ** 2 + (s12 / strength[4]) ** 2
    return np.sqrt(np.maximum(value, 0.0))


stress_table = np.loadtxt(os.path.join(SOLSH190_FOLDER, 'ben_ung_suat_lop.txt'))
layer_numbers = stress_table[:, 0].astype(int)
element_numbers = stress_table[:, 1].astype(int)

# Gom ket qua theo (nhom chi tiet, loai vat lieu) -> {tram |y|: f lon nhat}
groups = {}


def group_name_of(element_number, centroid):
    """Ten chi tiet (trung voi ten ben MATLAB) cua mot phan tu SOLSH190."""
    kind = element_type[element_number]
    x, y, z = centroid
    if z >= 0:
        side = 'tren'
    else:
        side = 'duoi'
    if x > DIVIDING_X:
        spar = 'truoc'
    else:
        spar = 'sau'
    if kind == 1:
        return 'vo_' + side
    if kind == 2:
        return 'dai_gia_cuong_' + side
    if kind == 3:
        return 'mu_dam_' + spar + '_' + side
    if kind == 4:
        return 'side_cap_' + spar + '_' + side
    if kind == 5:
        return 'thanh_dam_truoc_' + side
    if kind == 6:
        return 'thanh_dam_sau_' + side
    if kind == 8:
        return 'rib'
    return None


centroid_cache = {}
fem_records = []               # (nhom, vat lieu, |y|, f, so phan tu, lop)
for row_index in range(len(stress_table)):
    element_number = element_numbers[row_index]
    layer = layer_numbers[row_index]
    materials = section_materials.get(element_section[element_number], [])
    if layer > len(materials):
        continue                                   # phan tu khong co lop nay
    if element_number not in centroid_cache:
        centroid_cache[element_number] = element_centroid(element_number)
    centroid = centroid_cache[element_number]
    name = group_name_of(element_number, centroid)
    if name is None:
        continue
    if materials[layer - 1] == FOAM_MATERIAL:
        material = 'foam'
        strength = strength_core
    else:
        material = 'soi'
        strength = strength_UD
    s1, s2, s12 = stress_table[row_index, 2:5]
    value = float(tsai_hill(np.array(s1), np.array(s2), np.array(s12), strength))
    fem_records.append((name, material, abs(centroid[1]), value, element_number, layer))
print('So cap (phan tu, lop) da tinh:', len(fem_records))

# Gia tri lon nhat theo tram y cua MATLAB (bin gan nhat)
fem_envelope = {}
fem_worst = {}
for name, material, abs_y, value, element_number, layer in fem_records:
    key = (name, material)
    if key not in fem_envelope:
        fem_envelope[key] = np.zeros(len(matlab_y))
    station = int(np.argmin(np.abs(matlab_y - abs_y)))
    if value > fem_envelope[key][station]:
        fem_envelope[key][station] = value
    if key not in fem_worst or value > fem_worst[key][0]:
        fem_worst[key] = (value, abs_y, element_number, layer)


def fem_curve(name, material='soi'):
    return fem_envelope.get((name, material), np.zeros(len(matlab_y)))


# =============================================================================
# 4. Hinh: chi so Tsai-Hill theo sai, lop soi
# =============================================================================
PANELS = [('Vỏ', 'vo'), ('Dải gia cường (vỏ vùng dầm)', 'dai_gia_cuong'),
          ('Mũ dầm trước', 'mu_dam_truoc'), ('Mũ dầm sau', 'mu_dam_sau'),
          ('Thành dầm trước', 'thanh_dam_truoc'), ('Thành dầm sau', 'thanh_dam_sau')]
COLOR_MATLAB = '#2a78d6'
COLOR_FEM = '#1baf7a'
fig, axes = plt.subplots(3, 2, figsize=(10, 9.0), sharex=True)
for panel_index in range(len(PANELS)):
    title, base_name = PANELS[panel_index]
    ax = axes.flat[panel_index]
    for side, line_style in (('tren', '-'), ('duoi', '--')):
        name = base_name + '_' + side
        if side == 'tren':
            side_text = 'trên'
        else:
            side_text = 'dưới'
        ax.plot(matlab_y, matlab_fiber[:, matlab_column(name)], color=COLOR_MATLAB, ls=line_style, lw=1.5,
                label=f'MATLAB – {side_text}')
        ax.plot(matlab_y, fem_curve(name), color=COLOR_FEM, ls=line_style, lw=1.2,
                label=f'SOLSH190 – {side_text}')
    ax.axvspan(Y_CLAMP_ZONE, 1.5, color='#888888', alpha=0.12, lw=0)
    ax.set_title(title, fontsize=10)
    ax.set_ylabel('Chỉ số Tsai–Hill f')
    if panel_index >= 4:
        ax.set_xlabel('|y| (m)')
    if panel_index == 0:
        ax.legend(fontsize=7, loc='upper left')
fig.suptitle('Chỉ số phá hủy Tsai–Hill lớn nhất theo các lớp sợi – tải thiết kế (vùng xám: xếp lớp sát ngàm)', fontsize=10)
fig.tight_layout()
fig.savefig(os.path.join(THIS_FOLDER, 'ben_Tsai_Hill.png'), dpi=170)
plt.close(fig)


# =============================================================================
# 5. Bang so lieu ra ket_qua_ben.json
# =============================================================================
TABLE_ROWS = [('Vỏ trên', 'vo_tren'), ('Vỏ dưới', 'vo_duoi'),
              ('Dải gia cường trên', 'dai_gia_cuong_tren'), ('Dải gia cường dưới', 'dai_gia_cuong_duoi'),
              ('Mũ dầm trước trên', 'mu_dam_truoc_tren'), ('Mũ dầm trước dưới', 'mu_dam_truoc_duoi'),
              ('Mũ dầm sau trên', 'mu_dam_sau_tren'), ('Mũ dầm sau dưới', 'mu_dam_sau_duoi'),
              ('Side cap trước trên', 'side_cap_truoc_tren'), ('Side cap trước dưới', 'side_cap_truoc_duoi'),
              ('Side cap sau trên', 'side_cap_sau_tren'), ('Side cap sau dưới', 'side_cap_sau_duoi'),
              ('Thành dầm trước trên', 'thanh_dam_truoc_tren'), ('Thành dầm trước dưới', 'thanh_dam_truoc_duoi'),
              ('Thành dầm sau trên', 'thanh_dam_sau_tren'), ('Thành dầm sau dưới', 'thanh_dam_sau_duoi')]
inside = matlab_y < Y_CLAMP_ZONE - 1e-9
mid_station = int(np.argmin(np.abs(matlab_y - 0.0)))
clean_station = int(np.argmin(np.abs(matlab_y - 0.6)))
table = []
for label, name in TABLE_ROWS:
    matlab_values = matlab_fiber[:, matlab_column(name)]
    fem_values = fem_curve(name)
    table.append({
        'label': label, 'name': name,
        'M_y0': float(matlab_values[mid_station]), 'F_y0': float(fem_values[mid_station]),
        'M_y06': float(matlab_values[clean_station]), 'F_y06': float(fem_values[clean_station]),
        'M_in': float(matlab_values[inside].max()), 'F_in': float(fem_values[inside].max()),
        'F_in_y': float(matlab_y[inside][int(np.argmax(fem_values[inside]))]),
        'M_all': float(matlab_values.max()), 'F_all': float(fem_values.max()),
        'F_all_y': float(matlab_y[int(np.argmax(fem_values))]),
    })
    print(f"{label:24s} y=0: M {matlab_values[mid_station]:.4f} F {fem_values[mid_station]:.4f} | "
          f"y=0.6: M {matlab_values[clean_station]:.4f} F {fem_values[clean_station]:.4f} | "
          f"max |y|<1.45: M {matlab_values[inside].max():.4f} F {fem_values[inside].max():.4f} | "
          f"max: M {matlab_values.max():.4f} F {fem_values.max():.4f} tai {matlab_y[int(np.argmax(fem_values))]:.2f}")

# Rib va foam: chi lay gia tri lon nhat
other = {}
rib_matlab = max(matlab_fiber[:, matlab_column('rib_mep_truoc')].max(), matlab_fiber[:, matlab_column('rib_mep_sau')].max())
other['rib_soi'] = {'M': float(rib_matlab), 'F': float(fem_worst.get(('rib', 'soi'), (0, 0))[0]),
                    'F_y': float(fem_worst.get(('rib', 'soi'), (0, 0))[1])}
skin_core_matlab = max(matlab_core[:, matlab_column('vo_tren')].max(), matlab_core[:, matlab_column('vo_duoi')].max())
skin_core_fem = max(fem_worst.get(('vo_tren', 'foam'), (0, 0))[0], fem_worst.get(('vo_duoi', 'foam'), (0, 0))[0])
other['vo_loi_foam'] = {'M': float(skin_core_matlab), 'F': float(skin_core_fem)}
rib_core_matlab = matlab_core[:, matlab_column('rib_mep_truoc')].max()
other['rib_loi_foam'] = {'M': float(rib_core_matlab), 'F': float(fem_worst.get(('rib', 'foam'), (0, 0))[0])}
print(other)

worst_overall = max(fem_worst.items(), key=lambda item: item[1][0])
print('Lon nhat SOLSH190:', worst_overall)
output = {'table': table, 'other': other,
          'worst_fem': {'group': worst_overall[0][0], 'material': worst_overall[0][1], 'f': worst_overall[1][0],
                        'abs_y': worst_overall[1][1], 'element': int(worst_overall[1][2]), 'layer': int(worst_overall[1][3])},
          'strength_UD_MPa': (strength_UD / 1e6).tolist(), 'strength_core_MPa': (strength_core / 1e6).tolist()}
with open(os.path.join(THIS_FOLDER, 'ket_qua_ben.json'), 'w', encoding='utf-8') as json_file:
    json.dump(output, json_file, indent=1, ensure_ascii=False)
print('xong')
