%% xuat_ket_qua_MATLAB.m - Xuat ket qua mo hinh dam MATLAB (duoi ngang) de so sanh voi APDL
% Chay tu thu muc goc project:  matlab -batch "run('bao_cao_so_sanh/xuat_ket_qua_MATLAB.m')"
% Khong sua main_DN.m / cross_section_analysis_DN.m. Ket qua ghi vao thu muc goc project:
%   ket_qua_MATLAB_so_sanh.mat : tan so, vector rieng, do vong tai thiet ke, khoi luong theo thanh phan
%   ket_qua_MATLAB_so_sanh.txt : tom tat dang van ban
cd(fileparts(fileparts(mfilename('fullpath'))))   % thu muc goc project
main_DN

%% 0. Luu anh dang dao dong 3D ma main_DN da ve (bo tieu de, tieu de dat trong so_sanh.py)
image_folder = fullfile(pwd, 'bao_cao_so_sanh');
all_figures = findobj('Type', 'figure');
for figure_handle = all_figures'
    axes_handle = findobj(figure_handle, 'Type', 'axes');
    if isempty(axes_handle), continue, end
    title_text = axes_handle(1).Title.String;
    if iscell(title_text), title_text = title_text{1}; end
    token = regexp(title_text, 'Mode shape so (\d+)', 'tokens');
    if isempty(token), continue, end
    mode_number = str2double(token{1}{1});
    title(axes_handle(1), '')
    set(figure_handle, 'Position', [100 100 1100 800], 'Color', 'w');
    exportgraphics(figure_handle, fullfile(image_folder, sprintf('matlab_mode%d.png', mode_number)), 'Resolution', 150);
end
close all

%% 1. Them mode: main_DN chi tinh modeNumber_f = 5 mode, o day giai lai tren cung K, M
N_MODE_EXPORT = 10;
[V_export, lambda] = eig(stiffness(activeDof,activeDof), mass(activeDof,activeDof));
[lambda, order] = sort(diag(lambda));
V_export = V_export(:, order(1:N_MODE_EXPORT));
Df = sqrt(lambda(1:N_MODE_EXPORT))/2/pi;
Vf = zeros(GDof, N_MODE_EXPORT);
Vf(activeDof,:) = V_export;
mode_energy = zeros(3, N_MODE_EXPORT);   % ty le dong nang [uon dung; xoan; uon ngang]
for kk = 1:N_MODE_EXPORT
    for g = 1:3
        id = dof_group{g};
        mode_energy(g,kk) = Vf(id,kk)'*mass(id,id)*Vf(id,kk);
    end
    mode_energy(:,kk) = mode_energy(:,kk)/sum(mode_energy(:,kk));
end

%% 1b. Chi so pha huy Tsai-Hill (tinh trong cross_section_analysis_DN.m, lan lap 2 co phan luc ngam)
% Moi hang: mot mat cat y_coord (nua phai, 0 -> 1.5 m). Moi cot: mot chi tiet.
% f_TH_fiber: lon nhat theo cac lop soi (carbon); f_TH_core: lop loi foam (0 neu chi tiet khong co loi).
% Vi tri lop loi trong xep lop MATLAB: vo lop 3 (chi khi |y| < 1.45 m), thanh dam lop 9, rib lop 5.
ben_names = {'vo_tren', 'vo_duoi', 'dai_gia_cuong_tren', 'dai_gia_cuong_duoi', ...
    'mu_dam_truoc_tren', 'mu_dam_truoc_duoi', 'mu_dam_sau_tren', 'mu_dam_sau_duoi', ...
    'side_cap_truoc_tren', 'side_cap_truoc_duoi', 'side_cap_sau_tren', 'side_cap_sau_duoi', ...
    'thanh_dam_truoc_tren', 'thanh_dam_truoc_duoi', 'thanh_dam_sau_tren', 'thanh_dam_sau_duoi', ...
    'rib_mep_truoc', 'rib_mep_sau'};
ben_arrays = {f_u_skin, f_l_skin, f_u_skin_reinf, f_l_skin_reinf, ...
    f_u_cap_1, f_l_cap_1, f_u_cap_2, f_l_cap_2, ...
    f_u_side_cap_1, f_l_side_cap_1, f_u_side_cap_2, f_l_side_cap_2, ...
    f_u_spar_1, f_l_spar_1, f_u_spar_2, f_l_spar_2, ...
    f_front_rib, f_rear_rib};
core_column = [3 3 0 0 0 0 0 0 0 0 0 0 9 9 9 9 5 5];
f_TH_fiber = zeros(n, numel(ben_arrays));
f_TH_core = zeros(n, numel(ben_arrays));
for k = 1:numel(ben_arrays)
    for ii = 1:n
        layer_values = ben_arrays{k}(ii,:);
        is_core = false(size(layer_values));
        has_core = core_column(k) > 0;
        if k <= 2 && y_coord(ii) >= 1.450
            has_core = false;              % vung sat ngam: vo 8 lop UD, khong co loi
        end
        if has_core
            is_core(core_column(k)) = true;
            f_TH_core(ii,k) = layer_values(core_column(k));
        end
        f_TH_fiber(ii,k) = max(layer_values(~is_core));
    end
end
y_half = y_coord;
% Gioi han ben (Pa): [keo doc, nen doc, keo ngang, nen ngang, cat]
strength_UD = [sL_tens_UD sL_compr_UD sT_tens_UD sT_compr_UD sLT_UD];
strength_core = [sL_tens_core sL_compr_core sT_tens_core sT_compr_core sLT_core];

%% 2. Khoi luong theo thanh phan (lap lai vong mat cat, lay cac so hang cua m_airfoil)
cmp_names = {'vo', 'mu_dam', 'side_cap', 'thanh_dam', 'rib'};
m_cmp = zeros(n, 5);
for ii = n:-1:1
    scale = c_length(ii);
    d_side_cap_1 = 0.011148/scale;
    d_side_cap_2 = 0.011225/scale;
    d_reinf_1 = .040/scale;
    d_reinf_2 = .042/scale;
    rib_spacing = rib_spacing_3(ii);
    cross_section_analysis_DN;
    sk = sum(rho_skin.*t_layer_skin)*(sum(elem_length_u)+sum(elem_length_l)) - ...
        sum(rho_skin.*t_layer_skin)/sum(t_layer_skin)*t_skin*(2*d_reinf_1+2*d_reinf_2)*scale + ...
        sum(rho_skin_reinf.*t_layer_skin_reinf)/sum(t_layer_skin_reinf)*t_skin_reinf*(2*d_reinf_1+2*d_reinf_2)*scale;
    cap = sum(rho_cap_1_u.*t_layer_cap_1_u)*d_cap_1 + sum(rho_cap_1_l.*t_layer_cap_1_l)*d_cap_1 + ...
        sum(rho_cap_2_u.*t_layer_cap_2_u)*d_cap_2 + sum(rho_cap_2_l.*t_layer_cap_2_l)*d_cap_2;
    sc = sum(rho_side_cap_1.*t_layer_side_cap_1)*d_side_cap_1*2 + sum(rho_side_cap_2.*t_layer_side_cap_2)*d_side_cap_2*2;
    wb = sum(rho_spar_1.*t_layer_spar_1)*h_foam_1 + sum(rho_spar_2.*t_layer_spar_2)*h_foam_2;
    rb = sum(rho_rib.*t_layer_rib)*(h_spar_1+h_spar_2)/2*(x_spar_2-x_spar_1)*scale*n_rib;
    m_cmp(ii,:) = [sk cap sc wb rb]*scale;
end
m_cmp_full = [flipud(m_cmp(2:end,:)); m_cmp];        % toan duoi ngang, trung nut y = 0
mass_cmp = sum(m_cmp_full*dy, 1);                    % cung quy tac tong nhu sum(m_full*dy)
mass_tot = sum(m_full*dy);

%% 3. Tinh: tai thiet ke (deflection cua coupled_beam)
defl_design = deflection;

%% 4. Ghi ket qua
xi_spar = [x_spar_1 x_spar_2];
save('ket_qua_MATLAB_so_sanh.mat', 'y_full', 'c_full', 'x_LE_full', 'x_E_full', 'xc_full', ...
    'Df', 'Vf', 'mode_energy', 'defl_design', 'mass_cmp', 'cmp_names', 'mass_tot', 'm_full', ...
    'xi_spar', 'EI_full', 'GJ_full', 'EI_z_full', 'dy', 'fix_loc', ...
    'ben_names', 'f_TH_fiber', 'f_TH_core', 'y_half', 'strength_UD', 'strength_core', 'E1_UD', 'E2_UD', 'G12_UD', 'nju12_UD');
group_name = ["uon dung", "xoan", "uon ngang"];
fid = fopen('ket_qua_MATLAB_so_sanh.txt', 'w');
fprintf(fid, 'Ket qua mo hinh dam MATLAB (main_DN + coupled_beam, Bernoulli), %s\n', datestr(now));
fprintf(fid, 'Tong khoi luong: %.3f kg\n', mass_tot);
for k = 1:5, fprintf(fid, '  %-10s %8.3f kg\n', cmp_names{k}, mass_cmp(k)); end
fprintf(fid, 'Tan so rieng (Hz)\n');
for k = 1:N_MODE_EXPORT
    [~, g] = max(mode_energy(:,k));
    fprintf(fid, '  Mode %2d  f = %9.4f Hz  %-10s  [uon dung %3.0f%%, xoan %3.0f%%, uon ngang %3.0f%%]\n', ...
        k, Df(k), group_name(g), 100*mode_energy(:,k));
end
w_d = defl_design(1:5:end);
fprintf(fid, 'Do vong w tai truc dan hoi, tai thiet ke (mm)\n');
for yy = [0 0.3 0.6 0.9 1.2]
    [~, j] = min(abs(y_full - yy));
    fprintf(fid, '  y = %5.2f  %10.4f\n', y_full(j), 1e3*w_d(j));
end
fclose(fid);
type('ket_qua_MATLAB_so_sanh.txt')
