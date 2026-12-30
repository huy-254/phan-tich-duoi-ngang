% Chuong trinh chinh: giai mo hinh tam va so sanh voi ANSYS SOLSH190, luu results_DN.mat
% Can co san: ansys/*.txt (run_ansys.py) va ansys/beam_ref.mat (beam_reference.m)
clear; clc;
here = fileparts(mfilename('fullpath')); addpath(here, fileparts(here)); cd(here);
g = model_DN;
r = solve_DN(g, 8, 5, 3, 12);
m = r.m; nA = 12; nP = 12;

% Tan so va MAC. MAC: tai hai dam [w, phi*b, u]; MACs: tren toan mat bang [w, u] (trung binh vo tren va duoi)
fA = load('ansys/ansys_freq.txt')'; mA = load('ansys/ansys_mass.txt');
D = load('ansys/ansys_modes.txt'); Ws = load('ansys/ansys_modes_w.txt'); Us = load('ansys/ansys_modes_u.txt');
ds = min(max(g.chord - Ws(:,2), 1e-6), g.chord); F = plate_fields(m, zone_of(g, ds, Ws(:,1)), ds, Ws(:,1));
wS = F.w*r.V; uS = F.u*r.V;
mac = @(p,a) (p(:)'*a(:))^2/(p(:)'*p(:))/(a(:)'*a(:));
Bm = load('ansys/beam_ref.mat');
MAC = zeros(nP,nA); MACs = MAC; MACb = zeros(8,nA); SA = zeros(numel(unique(D(:,2))),3,nA); SP = zeros(size(SA,1),3,nP);
for j = 1:nA
    A = D(D(:,1)==j, 2:8); b = (A(1,2)-A(1,3))/2; y = A(:,1); yA = A(:,1:3);
    SA(:,:,j) = [(A(:,5)+A(:,7))/2, (A(:,5)-A(:,7))/2, (A(:,4)+A(:,6))/2];
    for i = 1:nP
        if j == 1
            [w, phi, u] = sample_spars(m, r.V(:,i), A(:,1), A(:,2), A(:,3)); SP(:,:,i) = [w phi*b u];
        end
        MAC(i,j) = mac(SP(:,:,i), SA(:,:,j)); MACs(i,j) = mac([wS(:,i); uS(:,i)], [Ws(:,2+j); Us(:,2+j)]);
        if i <= 8, MACb(i,j) = mac(Bm.Bm(:,:,i), SA(:,:,j)); end
    end
end
[~, pair] = max(MACs); [~, pairb] = max(MACb);          % mode tam / mode dam khop nhat voi tung mode ANSYS

% Cac bai toan tinh: Mx, My (cong xon), tai thiet ke (ngam hai dau)
name = {'Mx','My','design'}; wA = zeros(numel(y),3); pA = wA; wP = wA; pP = wA;
for k = 1:3
    A = load(['ansys/ansys_' name{k} '.txt']);
    wA(:,k) = (A(:,5)+A(:,7))/2; pA(:,k) = (A(:,5)-A(:,7))./(A(:,2)-A(:,3));
    [wP(:,k), pP(:,k)] = sample_spars(m, r.q(:,k), A(:,1), A(:,2), A(:,3));
end
fT = Bm.fT; fB = Bm.fB; B = Bm.R;

fprintf('Khoi luong: tam %.3f kg, ANSYS %.3f kg\n', r.mass.total, mA);
fprintf('Mode  ANSYS | tam #    Hz    lech  MAC dam MAC mat bang | dam #   Timo   lech   MAC   Bern\n');
for j = 1:nA
    i = pair(j); k = pairb(j);
    fprintf('%3d %8.2f | %3d %8.2f %+6.1f%% %6.3f %6.3f | %3d %8.2f %+6.1f%% %6.3f %8.2f\n', j, fA(j), i, r.f(i), ...
        100*(r.f(i)/fA(j)-1), MAC(i,j), MACs(i,j), k, fT(k), 100*(fT(k)/fA(j)-1), MACb(k,j), fB(k));
end
iy = [1 27 53 80 107 133 159]; iy = min(iy, numel(y));
for k = 1:3
    fprintf('%s: y | w (mm) ANSYS tam dam | phi (mrad) ANSYS tam dam\n', name{k});
    fprintf('%7.3f %9.4f %9.4f %9.4f | %9.4f %9.4f %9.4f\n', [y(iy) 1e3*[wA(iy,k) wP(iy,k) B(iy,2*k) pA(iy,k) pP(iy,k) B(iy,2*k+1)]]');
end

% Du lieu ve hinh: dang dao dong tren mat bang (tam, ANSYS), do vong theo day cung tai y = 0.6 m
yg = linspace(-g.L, g.L, 121); dg = linspace(0.005, 0.55, 41); [YG, DG] = meshgrid(yg, dg);
F = plate_fields(m, zone_of(g, DG(:), YG(:)), DG(:), YG(:)); XG = g.chord - DG;
Wm = reshape(full(F.w*r.V(:,pair)), [size(YG) nA]); Um = reshape(full(F.u*r.V(:,pair)), [size(YG) nA]);
WmA = zeros(size(Wm)); UmA = WmA;
for j = 1:nA
    WmA(:,:,j) = griddata(Ws(:,1), Ws(:,2), Ws(:,2+j), YG, XG); UmA(:,:,j) = griddata(Us(:,1), Us(:,2), Us(:,2+j), YG, XG);
end
d = linspace(0.005, 0.55, 200)'; ys = 0.6*ones(200,1);
F = plate_fields(m, zone_of(g, d, ys), d, ys); xs = g.chord - d; ws = full(F.w*r.q);
mass = r.mass; f = r.f; rib = g.rib.y; band = g.band; sp = [g.spar.d0; g.spar.w];
save('results_DN.mat', 'f','fA','mA','fT','fB','MAC','MACs','MACb','pair','pairb','SA','SP','y','yA','wA','pA','wP','pP','B', ...
    'mass','YG','XG','Wm','Um','WmA','UmA','xs','ws','rib','band','sp','-v7');
