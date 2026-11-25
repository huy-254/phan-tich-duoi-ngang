# -*- coding: utf-8 -*-
"""
so_sanh.py - So sanh ket qua MATLAB (dam tuong duong) - APDL SOLSH190 cho duoi ngang.

Dau vao:
  ../ket_qua_MATLAB_so_sanh.mat                                  (tao boi xuat_ket_qua_MATLAB.m)
  E:\\...\\APDL duoi ngang SOLSH190\\sup_SOLSH190_*.txt          (tao boi post_sup_SOLSH190.mac)

Moi mo hinh duoc rut gon ve 3 dai luong tai thanh dam theo tung tram y:
  UZ_truoc, UZ_sau = do vong trung binh cac nut thanh dam truoc / sau
  UX               = chuyen vi theo day cung (trung binh cac nut hai thanh dam)
Voi MATLAB: UZ_truoc = w + phi*(x_E - XI1)*c, UZ_sau = w + phi*(x_E - XI2)*c, UX = u.

Dau ra (thu muc nay): cac hinh *.png va ket_qua_so_sanh.json.
"""
import os
import re
import json
import numpy as np
import scipy.io
import matplotlib
matplotlib.use('Agg')                 # ve hinh ra file, khong mo cua so
import matplotlib.pyplot as plt


# =============================================================================
# Thong so chung
# =============================================================================
THIS_FOLDER = os.path.dirname(os.path.abspath(__file__))
PROJECT_FOLDER = os.path.dirname(THIS_FOLDER)
SOLSH190_FOLDER = r'E:\luan an\ve lai UAV - ANSYS\APDL duoi ngang SOLSH190'

CHORD = 0.55                          # day cung (m), khong doi theo sai
LEADING_EDGE_X = 0.55                 # toa do x cua mep truoc (m)
FRONT_SPAR_POSITION = 0.1618          # vi tri dam truoc, phan day cung tinh tu mep truoc
REAR_SPAR_POSITION = 0.6909           # vi tri dam sau
SPAN_HALF = 1.5                       # ngam tai y = +-1.5 m
N_MATLAB_MODES = 10                   # so mode MATLAB dem di so sanh
N_FEM_MODES = 30                      # so mode SOLSH190 (lan modal bo sung)
F_MAX_COMPARE = 300.0                 # chi so sanh (MAC, ghep cap, hinh) cac mode co tan so duoi gia tri nay (Hz)

# Luoi y chung cho ca 2 mo hinh: -1.5 m den 1.5 m, buoc 0.025 m
Y_GRID = np.round(np.arange(-SPAN_HALF, SPAN_HALF + 0.0001, 0.025), 6)

MODELS = ['MATLAB', 'SOLSH190']
LINE_COLOR = {'MATLAB': '#2a78d6', 'SOLSH190': '#1baf7a'}
LINE_STYLE = {'MATLAB': '-', 'SOLSH190': ':'}
LINE_MARKER = {'MATLAB': None, 'SOLSH190': 'o'}

plt.rcParams.update({
    'font.size': 9,
    'axes.spines.top': False,
    'axes.spines.right': False,
    'axes.grid': True,
    'grid.color': '#e5e4df',
    'grid.linewidth': 0.6,
    'axes.edgecolor': '#888',
    'legend.frameon': False,
    'figure.dpi': 110,
})


# =============================================================================
# 1. Doc ket qua APDL
# =============================================================================
def read_apdl_model(input_file):
    """Doc file .inp cua APDL: toa do nut va danh sach phan tu theo TYPE."""
    node_xyz = {}
    elements_by_type = {}
    current_type = None
    for line in open(input_file, encoding='ascii', errors='replace'):
        if line.startswith('N,'):
            parts = line.split(',')
            node_xyz[int(parts[1])] = (float(parts[2]), float(parts[3]), float(parts[4]))
        elif line.startswith('TYPE,'):
            current_type = int(line.split(',')[1])
        elif line.startswith('E,'):
            element_nodes = []
            for value in line.split(',')[1:]:
                element_nodes.append(int(value))
            if current_type not in elements_by_type:
                elements_by_type[current_type] = []
            elements_by_type[current_type].append(element_nodes)
        elif line.startswith('/SOLU'):
            break
    return node_xyz, elements_by_type


def find_web_nodes_by_station(node_xyz, elements_by_type, web_types):
    """Gom cac nut thanh dam theo tram y, tach thanh nut dam truoc va nut dam sau."""
    web_nodes = set()
    for element_type in web_types:
        for element_nodes in elements_by_type[element_type]:
            for node in element_nodes:
                web_nodes.add(node)

    dividing_x = LEADING_EDGE_X - (FRONT_SPAR_POSITION + REAR_SPAR_POSITION) / 2 * CHORD
    front_by_y = {}
    rear_by_y = {}
    for node in sorted(web_nodes):
        x, y, z = node_xyz[node]
        y_key = round(y, 6)
        if y_key not in front_by_y:
            front_by_y[y_key] = []
            rear_by_y[y_key] = []
        if x > dividing_x:
            front_by_y[y_key].append(node)
        else:
            rear_by_y[y_key].append(node)

    y_stations = np.array(sorted(front_by_y.keys()))
    front_nodes = []
    rear_nodes = []
    for y_key in y_stations:
        front_nodes.append(np.array(front_by_y[y_key]))
        rear_nodes.append(np.array(rear_by_y[y_key]))
    return y_stations, front_nodes, rear_nodes


def read_prnsol_file(file_name):
    """Doc file ket qua cua lenh PRNSOL,U,COMP. Tra ve displacement[so nut] = (UX, UZ)."""
    number_pattern = re.compile(r'[-+]?\d*\.\d+(?:[Ee][-+]?\d+)?')
    displacement = {}
    for line in open(file_name):
        parts = line.split(None, 1)
        if len(parts) == 2 and parts[0].isdigit():
            values = number_pattern.findall(parts[1])
            if len(values) == 4:                       # UX, UY, UZ, USUM
                displacement[int(parts[0])] = (float(values[0]), float(values[2]))
    return displacement


def reduce_to_stations(file_name, stations):
    """Rut gon mot file PRNSOL ve ma tran 3 x so_tram: hang 1 UZ_truoc, hang 2 UZ_sau, hang 3 UX."""
    displacement = read_prnsol_file(file_name)
    y_stations, front_nodes, rear_nodes = stations
    result = np.zeros((3, len(y_stations)))
    for i in range(len(y_stations)):
        result[0, i] = np.mean([displacement[node][1] for node in front_nodes[i]])
        result[1, i] = np.mean([displacement[node][1] for node in rear_nodes[i]])
        result[2, i] = np.mean([displacement[node][0] for node in np.concatenate([front_nodes[i], rear_nodes[i]])])
    return result


def read_frequencies(file_name):
    """Doc tan so tu file ket qua cua lenh SET,LIST."""
    frequencies = []
    for line in open(file_name):
        parts = line.split()
        if len(parts) >= 5 and parts[0].isdigit():
            frequencies.append(float(parts[1]))
    return np.array(frequencies)


results = {}
node_xyz, elements_by_type = read_apdl_model(os.path.join(SOLSH190_FOLDER, 'APDL_for_DN_SOLSH190.inp'))
stations = find_web_nodes_by_station(node_xyz, elements_by_type, [5, 6, 7])
frequencies = read_frequencies(os.path.join(SOLSH190_FOLDER, f'sup_SOLSH190_freq{N_FEM_MODES}.txt'))
modes = []
for mode_number in range(1, len(frequencies) + 1):
    mode_file = os.path.join(SOLSH190_FOLDER, f'sup_SOLSH190_m{N_FEM_MODES}_mode{mode_number}.txt')
    modes.append(reduce_to_stations(mode_file, stations))
number_of_elements = 0
for element_type in elements_by_type:
    number_of_elements = number_of_elements + len(elements_by_type[element_type])
results['SOLSH190'] = {
    'y': stations[0],
    'f': frequencies,
    'modes': modes,
    'design': reduce_to_stations(os.path.join(SOLSH190_FOLDER, 'sup_SOLSH190_static_design.txt'), stations),
    'nnode': len(node_xyz),
    'nelem': number_of_elements,
}
print('SOLSH190 so tram', len(stations[0]), 'so mode', len(frequencies))


# =============================================================================
# 2. Doc ket qua MATLAB
# =============================================================================
matlab_data = scipy.io.loadmat(os.path.join(PROJECT_FOLDER, 'ket_qua_MATLAB_so_sanh.mat'))
matlab_y = matlab_data['y_full'].ravel()
matlab_chord = matlab_data['c_full'].ravel()
matlab_x_E = matlab_data['x_E_full'].ravel()


def beam_to_web(beam_vector):
    """Quy vector bac tu do cua dam [w, w', phi, u, u'] ve 3 dai luong tai thanh dam (giong APDL)."""
    w = beam_vector[0::5]
    phi = beam_vector[2::5]
    u = beam_vector[3::5]
    uz_front = w + phi * (matlab_x_E - FRONT_SPAR_POSITION) * matlab_chord
    uz_rear = w + phi * (matlab_x_E - REAR_SPAR_POSITION) * matlab_chord
    return np.vstack([uz_front, uz_rear, u])


matlab_mode_vectors = matlab_data['Vf']
matlab_modes = []
for k in range(N_MATLAB_MODES):
    matlab_modes.append(beam_to_web(matlab_mode_vectors[:, k]))
results['MATLAB'] = {
    'y': matlab_y,
    'f': matlab_data['Df'].ravel()[:N_MATLAB_MODES],
    'modes': matlab_modes,
    'design': beam_to_web(matlab_data['defl_design'].ravel()),
    'energy': matlab_data['mode_energy'],
}


def interpolate_on_grid(model_name, station_values):
    """Noi suy ma tran 3 x so_tram cua mot mo hinh len luoi chung Y_GRID."""
    rows_on_grid = []
    for row in station_values:
        rows_on_grid.append(np.interp(Y_GRID, results[model_name]['y'], row))
    return np.vstack(rows_on_grid)


# =============================================================================
# 3. MAC, kieu doi xung, ghep cap mode
# =============================================================================
def mac(vector_a, vector_b):
    """MAC = (a'b)^2 / ((a'a)(b'b))."""
    a = np.ravel(vector_a)
    b = np.ravel(vector_b)
    return float(np.dot(a, b) ** 2 / (np.dot(a, a) * np.dot(b, b)))


def symmetry_type(V):
    """'S' neu vector gan doi xung qua y = 0, 'A' neu gan phan doi xung."""
    mirrored = V[:, ::-1]
    symmetric_part = np.linalg.norm(V + mirrored)
    antisymmetric_part = np.linalg.norm(V - mirrored)
    if symmetric_part >= antisymmetric_part:
        return 'S'
    return 'A'


def kind_of_mode(V):
    """Phan loai so bo mot mode APDL theo do lon cac thanh phan (uon dung, xoan, uon ngang)."""
    bending = (V[0] + V[1]) / 2
    twisting = (V[0] - V[1]) / 2
    lateral = V[2]
    energy = np.array([np.sum(bending ** 2), np.sum(twisting ** 2) * 6, np.sum(lateral ** 2)])
    names = ['uon dung', 'xoan', 'uon ngang']
    return names[int(np.argmax(energy))]


basis = {}
for model_name in MODELS:
    basis[model_name] = []
    for k in range(len(results[model_name]['f'])):
        V = interpolate_on_grid(model_name, results[model_name]['modes'][k])
        basis[model_name].append({'f': float(results[model_name]['f'][k]), 'typ': symmetry_type(V), 'V': V, 'src': [k + 1]})
kind_names = ['uon dung', 'xoan', 'uon ngang']
for k in range(N_MATLAB_MODES):
    basis['MATLAB'][k]['kind'] = kind_names[int(np.argmax(results['MATLAB']['energy'][:, k]))]
for mode in basis['SOLSH190']:
    mode['kind'] = kind_of_mode(mode['V'])

# Chi giu cac mode duoi F_MAX_COMPARE. Tan so da sap xep tang dan nen so thu tu mode khong doi.
for model_name in MODELS:
    modes_below = []
    for mode in basis[model_name]:
        if mode['f'] < F_MAX_COMPARE:
            modes_below.append(mode)
    basis[model_name] = modes_below
    print(model_name, 'so mode duoi', F_MAX_COMPARE, 'Hz:', len(modes_below))


def match_modes(reference_modes, other_modes):
    """Moi mode tham chieu duoc ghep voi mode cung kieu doi xung co MAC lon nhat (moi mode dung mot lan, MAC > 0.5)."""
    used = set()
    matches = []
    for reference in reference_modes:
        best_mac = 0.0
        best_index = None
        for index in range(len(other_modes)):
            other = other_modes[index]
            if other['typ'] != reference['typ'] or index in used:
                continue
            value = mac(reference['V'], other['V'])
            if value > best_mac:
                best_mac = value
                best_index = index
        if best_index is not None and best_mac > 0.5:
            used.add(best_index)
            matches.append((best_mac, best_index))
        else:
            matches.append((best_mac, None))
    return matches


reference_modes = basis['MATLAB']
matches_solsh = match_modes(reference_modes, basis['SOLSH190'])
rows = []
for k in range(len(reference_modes)):
    reference = reference_modes[k]
    row = {'k': k + 1, 'kind': reference['kind'], 'typ': reference['typ'], 'f_M': reference['f']}
    match_mac, match_index = matches_solsh[k]
    if match_index is None:
        row['f_SO'] = None
    else:
        row['f_SO'] = basis['SOLSH190'][match_index]['f']
    row['mac_MSO'] = match_mac
    row['i_SO'] = match_index
    rows.append(row)
    print(row)


# =============================================================================
# 4. Hinh ma tran MAC
# =============================================================================
def mode_labels(modes):
    labels = []
    for mode in modes:
        labels.append(f"{mode['f']:.0f}{mode['typ']}")
    return labels


matrix = np.zeros((len(reference_modes), len(basis['SOLSH190'])))
for i in range(len(reference_modes)):
    for j in range(len(basis['SOLSH190'])):
        matrix[i, j] = mac(reference_modes[i]['V'], basis['SOLSH190'][j]['V'])
fig, ax = plt.subplots(figsize=(5.4, 3.5))
image = ax.imshow(matrix, cmap='Blues', vmin=0, vmax=1, origin='lower', aspect='auto')
ax.set_xticks(range(len(basis['SOLSH190'])))
fem_labels = []
for j in range(len(basis['SOLSH190'])):
    fem_labels.append(f"{j + 1}\n{basis['SOLSH190'][j]['f']:.0f}{basis['SOLSH190'][j]['typ']}")
ax.set_xticklabels(fem_labels, fontsize=8)
ax.set_yticks(range(len(reference_modes)))
ax.set_yticklabels(mode_labels(reference_modes), fontsize=8)
ax.set_xlabel('SOLSH190: số thứ tự mode và tần số (Hz)')
ax.set_ylabel('MATLAB: tần số (Hz) + kiểu (S/A)')
ax.grid(False)
for i in range(matrix.shape[0]):
    for j in range(matrix.shape[1]):
        if matrix[i, j] > 0.6:
            text_color = 'white'
        else:
            text_color = '#0b0b0b'
        ax.text(j, i, f'{matrix[i, j]:.2f}', ha='center', va='center', fontsize=8, color=text_color)
fig.colorbar(image, ax=ax, fraction=0.04, pad=0.02, label='MAC')
ax.set_title(f"Ma trận MAC: MATLAB ({len(reference_modes)} mode) – SOLSH190 ({len(basis['SOLSH190'])} mode), "
             f"f < {F_MAX_COMPARE:.0f} Hz", fontsize=10)
fig.tight_layout()
fig.savefig(os.path.join(THIS_FOLDER, 'mac_MATLAB_SOLSH190.png'), dpi=180)
plt.close(fig)


# =============================================================================
# 5. Hinh duong cong dang dao dong tung mode ghep (w, goc xoan, u theo sai)
# =============================================================================
def split_components(V, scale=1.0):
    """Tu ma tran 3 x so diem luoi tinh: do vong trung binh w, goc xoan (rad, > 0 khi mep truoc di len), u."""
    w = (V[0] + V[1]) / 2
    twist = (V[0] - V[1]) / ((REAR_SPAR_POSITION - FRONT_SPAR_POSITION) * CHORD)
    return scale * w, scale * twist, scale * V[2]


def least_squares_factor(vector, reference):
    """He so a sao cho a*vector gan reference nhat (cung dau, cung bien do)."""
    return np.dot(vector.ravel(), reference.ravel()) / np.dot(vector.ravel(), vector.ravel())


KIND_TEXT = {'uon dung': 'uốn đứng', 'xoan': 'xoắn', 'uon ngang': 'uốn ngang'}
SYMMETRY_TEXT = {'S': 'đối xứng', 'A': 'phản đối xứng'}
component_titles = ['Độ võng w', 'Góc xoắn', 'Chuyển vị ngang u']


def trim_white(image, pad=15):
    """Cat bo nen trang quanh vung co mau cua anh (giu lai phan hinh duoi ngang)."""
    rgb = image[..., :3]
    saturation = rgb.max(axis=2) - rgb.min(axis=2)
    rows_colored, columns_colored = np.where(saturation > 0.15)
    top = max(rows_colored.min() - pad, 0)
    bottom = rows_colored.max() + pad
    left = max(columns_colored.min() - pad, 0)
    right = columns_colored.max() + pad
    return image[top:bottom, left:right]


def ansys_image(fem_index):
    """Anh 3D mode SOLSH190 (anh_mode_SOLSH190.mac): bo khung va cot chu thich ben phai."""
    image = plt.imread(os.path.join(SOLSH190_FOLDER, f'anh_mode{fem_index:03d}.png'))
    width = image.shape[1]
    return trim_white(image[50:-60, 50:int(width * 0.74)])     # bo so '1' o goc tren va dong tieu de o goc duoi


def matlab_image(matlab_index):
    """Anh 3D mode MATLAB (xuat_ket_qua_MATLAB.m): bo thang mau ben phai."""
    image = plt.imread(os.path.join(THIS_FOLDER, f'matlab_mode{matlab_index + 1}.png'))
    width = image.shape[1]
    return trim_white(image[:, :int(width * 0.86)])


def mode_figure(file_name, title, matlab_index, fem_index, reference_V):
    """Mot hinh cho mot mode: hang tren anh 3D SOLSH190 va MATLAB, hang duoi 3 do thi theo sai."""
    fig = plt.figure(figsize=(10, 5.6))
    grid = fig.add_gridspec(2, 6, height_ratios=[1.0, 0.9], hspace=0.35, wspace=0.7)
    if matlab_index is None:
        ax = fig.add_subplot(grid[0, 1:5])
    else:
        ax = fig.add_subplot(grid[0, 0:3])
    ax.imshow(ansys_image(fem_index))
    ax.axis('off')
    ax.set_title(f"SOLSH190 – mode {fem_index + 1}, f = {basis['SOLSH190'][fem_index]['f']:.1f} Hz", fontsize=9)
    if matlab_index is not None:
        ax = fig.add_subplot(grid[0, 3:6])
        ax.imshow(matlab_image(matlab_index))
        ax.axis('off')
        ax.set_title(f"MATLAB – mode {matlab_index + 1}, f = {basis['MATLAB'][matlab_index]['f']:.1f} Hz", fontsize=9)

    normalize = 1 / np.max(np.abs(reference_V))
    curves = []
    if matlab_index is not None:
        curves.append(('MATLAB', matlab_index))
    curves.append(('SOLSH190', fem_index))
    for column in range(3):
        ax = fig.add_subplot(grid[1, 2 * column:2 * column + 2])
        for model_name, index in curves:
            V = basis[model_name][index]['V']
            scale = least_squares_factor(V, reference_V) * normalize
            components = split_components(V, scale)
            ax.plot(Y_GRID, components[column], color=LINE_COLOR[model_name], lw=1.5,
                    ls=LINE_STYLE[model_name], marker=LINE_MARKER[model_name], markevery=8, ms=3.5,
                    label=model_name)
        ax.set_title(component_titles[column], fontsize=9)
        ax.set_xlabel('y (m)')
        if column == 0:
            ax.legend(fontsize=7, loc='best')
    fig.suptitle(title, fontsize=10, fontweight='bold')
    fig.savefig(os.path.join(THIS_FOLDER, file_name), dpi=170, bbox_inches='tight')
    plt.close(fig)


fig_modes = []
for row in rows:
    matlab_index = row['k'] - 1
    reference_V = reference_modes[matlab_index]['V']
    title = f"Mode MATLAB {row['k']}: {KIND_TEXT[row['kind']]}, {SYMMETRY_TEXT[row['typ']]}"
    if row['i_SO'] is not None:
        title = title + (f"  |  SOLSH190 mode {row['i_SO'] + 1}  |  Δf = {100 * (row['f_SO'] / row['f_M'] - 1):+.1f}%"
                         f"  |  MAC = {row['mac_MSO']:.3f}")
    file_name = f"mode_{row['k']:02d}.png"
    mode_figure(file_name, title, matlab_index, row['i_SO'], reference_V)
    fig_modes.append({'file': file_name, 'matlab': row['k'], 'fem': row['i_SO']})

# Mode SOLSH190 duoi F_MAX_COMPARE khong ghep duoc voi mode MATLAB nao
matched_fem = [row['i_SO'] for row in rows]
for fem_index in range(len(basis['SOLSH190'])):
    if fem_index in matched_fem:
        continue
    fem_mode = basis['SOLSH190'][fem_index]
    title = f"Mode SOLSH190 {fem_index + 1} ({SYMMETRY_TEXT[fem_mode['typ']]}): không có mode MATLAB tương ứng dưới {F_MAX_COMPARE:.0f} Hz"
    file_name = f"mode_SOLSH190_{fem_index + 1:02d}.png"
    mode_figure(file_name, title, None, fem_index, fem_mode['V'])
    fig_modes.append({'file': file_name, 'matlab': None, 'fem': fem_index})


# =============================================================================
# 6. Hinh do vong tinh va goc xoan theo sai (tai thiet ke)
# =============================================================================
fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
for model_name in MODELS:
    values = results[model_name]['design']
    y = results[model_name]['y']
    right_half = y >= 0
    deflection_mm = (values[0] + values[1]) / 2 * 1000
    twist_degree = np.degrees((values[0] - values[1]) / ((REAR_SPAR_POSITION - FRONT_SPAR_POSITION) * CHORD))
    marker_step = max(1, right_half.sum() // 12)
    for ax, curve in ((axes[0], deflection_mm), (axes[1], twist_degree)):
        ax.plot(y[right_half], curve[right_half], color=LINE_COLOR[model_name], ls=LINE_STYLE[model_name],
                marker=LINE_MARKER[model_name], markevery=marker_step, ms=4, lw=1.6, label=model_name)
axes[0].set_ylabel('Độ võng trung bình hai thành dầm (mm)')
axes[1].set_ylabel('Góc xoắn (độ), > 0: mép trước đi lên')
for ax in axes:
    ax.set_xlabel('y (m)')
    ax.legend(fontsize=8)
fig.suptitle('Tải thiết kế (khí động, trọng lượng 1g) – nửa đuôi ngang phải, ngàm tại y = 1.5 m', fontsize=10)
fig.tight_layout()
fig.savefig(os.path.join(THIS_FOLDER, 'static_design.png'), dpi=180)
plt.close(fig)


# =============================================================================
# 7. Hinh cot tan so
# =============================================================================
fig, ax = plt.subplots(figsize=(5.4, 3.0))
bar_positions = np.arange(len(rows))
for model_name, offset, key, hatch in (('MATLAB', -0.19, 'f_M', None), ('SOLSH190', 0.19, 'f_SO', '....')):
    values = []
    for row in rows:
        if row[key] is None:
            values.append(np.nan)
        else:
            values.append(row[key])
    ax.bar(bar_positions + offset, values, 0.35, color=LINE_COLOR[model_name], label=model_name, hatch=hatch,
           edgecolor='white', lw=0)
ax.set_xticks(bar_positions)
ax.set_xticklabels([f"{row['k']}\n{row['typ']}" for row in rows], fontsize=7)
ax.set_xlabel('Mode MATLAB (S đối xứng / A phản đối xứng)')
ax.set_ylabel('Tần số (Hz)')
ax.legend(fontsize=8)
ax.set_title('Tần số riêng của các mode đã ghép cặp theo MAC', fontsize=10)
fig.tight_layout()
fig.savefig(os.path.join(THIS_FOLDER, 'tan_so.png'), dpi=180)
plt.close(fig)


# =============================================================================
# 8. Ghi bang so lieu ra ket_qua_so_sanh.json (tao_bao_cao.py doc file nay)
# =============================================================================
def deflection_at(model_name, y_position):
    """Do vong (mm) tai y_position: trung binh hai thanh dam, thanh dam truoc, thanh dam sau."""
    values = results[model_name]['design']
    y = results[model_name]['y']
    average = np.interp(y_position, y, (values[0] + values[1]) / 2 * 1000)
    front = np.interp(y_position, y, values[0] * 1000)
    rear = np.interp(y_position, y, values[1] * 1000)
    return float(average), float(front), float(rear)


static = {}
for y_position in [0.0, 0.3, 0.6, 0.9, 1.2]:
    static[f'{y_position:.1f}'] = {}
    for model_name in MODELS:
        static[f'{y_position:.1f}'][model_name] = deflection_at(model_name, y_position)

fem_modes = []
for mode in basis['SOLSH190']:
    fem_modes.append({'f': mode['f'], 'typ': mode['typ'], 'kind': mode['kind']})
output = {
    'rows': rows,
    'static': static,
    'fem_modes': fem_modes,
    'mesh': {'nnode': results['SOLSH190']['nnode'], 'nelem': results['SOLSH190']['nelem'], 'nst': len(results['SOLSH190']['y'])},
    'mode_figs': fig_modes,
}
with open(os.path.join(THIS_FOLDER, 'ket_qua_so_sanh.json'), 'w') as json_file:
    json.dump(output, json_file, indent=1, default=float)
print('xong')
