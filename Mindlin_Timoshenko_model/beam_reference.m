% Ket qua mo hinh dam (main_DN) voi cung cac bai toan, lam cot doi chieu.
% Chay trong thu muc tam de main_DN khong ghi de ../equivalent_beam_DN.txt
here0 = fileparts(mfilename('fullpath')); addpath(here0, fileparts(here0));
tmp0 = tempname; mkdir(tmp0); cd(tmp0);
set(0,'DefaultFigureVisible','off');
main_DN;
close all;
out = fullfile(fileparts(which('beam_reference')), 'ansys');
% Ma tran Timoshenko va Bernoulli tu cung dac trung mat cat
[KT, MT] = TimoshenkoBeam(GDof, numberElements, elementLength, EI_x_elem, m_elem, GJ_elem, Im_elem, e, ...
    EI_z_elem, EI_xz_elem, e_z, avg(kGA_full), avg(rhoI_full));
[KB, MB] = BernoulliBeam(GDof, numberElements, elementLength, EI_x_elem, m_elem, GJ_elem, Im_elem, e, ...
    EI_z_elem, EI_xz_elem, e_z);
A = load(fullfile(out,'ansys_Mx.txt')); y = A(:,1); xm = (A(1,2)+A(1,3))/2; b = (A(1,2)-A(1,3))/2;
xea = interp1(y_full, x_EA_full, y);
smp = @(q) [interp1(y_full,q(1:5:end),y) + interp1(y_full,q(3:5:end),y).*(xm-xea), ...
            interp1(y_full,q(3:5:end),y), interp1(y_full,q(4:5:end),y)];     % [w giua hai dam, phi, u]
free = setdiff(1:GDof, 1:5);
f = zeros(GDof,2); f(end-3,1) = 100; f(end-2,2) = -100;
q = zeros(GDof,3); q(free,1:2) = KT(free,free)\f(free,:); q(activeDof,3) = KT(activeDof,activeDof)\force_mat(activeDof);
R = y; for k = 1:3, s = smp(q(:,k)); R = [R s(:,1:2)]; end %#ok<AGROW>
nm = 8; fT = zeros(1,nm); fB = fT; Bm = zeros(numel(y),3,nm);
[V, D] = eig(KT(activeDof,activeDof), MT(activeDof,activeDof)); [D, i] = sort(diag(D)); fT(:) = sqrt(D(1:nm))/2/pi;
for k = 1:nm, v = zeros(GDof,1); v(activeDof) = V(:,i(k)); s = smp(v); Bm(:,:,k) = [s(:,1) s(:,2)*b s(:,3)]; end
D = sort(eig(KB(activeDof,activeDof), MB(activeDof,activeDof))); fB(:) = sqrt(D(1:nm))/2/pi;
i0 = find(abs(y_coord-0.6) < 1e-9);
EIb = EI(i0); GJb = GJ(i0); EIzb = EI_z(i0); xE = x_E(i0); massb = sum(m_full*dy);
save(fullfile(out,'beam_ref.mat'), 'R','fT','fB','Bm','EIb','GJb','EIzb','xE','massb','-v7');
fprintf('Dam: EI %.0f GJ %.0f EIz %.0f x_E %.4f m %.3f\nTimo: ', EIb, GJb, EIzb, xE, massb); fprintf('%8.2f', fT);
fprintf('\nBern: '); fprintf('%8.2f', fB); fprintf('\n');
cd(fileparts(out));
