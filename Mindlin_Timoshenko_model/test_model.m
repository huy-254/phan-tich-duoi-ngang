% Cac kiem tra cua mo hinh tam. part = 1, 2, 3 chay rieng (co the song song), luu tests_DN_<part>.mat
%   1: chuyen dong vat ran; EI, GJ     2: hoi tu luoi     3: thu bo tung hieu ung
function test_model(part)
if nargin < 1, for part = 1:3, test_model(part); end, return, end
here = fileparts(mfilename('fullpath')); addpath(here, fileparts(here)); cd(here);
g = model_DN; pr = @(t, f) fprintf('%-34s%s\n', t, sprintf('%8.2f', f));
switch part
    case 1
        % Khong ngam: phai co dung 6 mode vat ran
        m = plate_mesh(g, [-1.5 -1.45 -1.2 -0.6 0 0.6 1.2 1.45 1.5], 4, 3);
        [K, M] = assemble_plate(m);
        e = sort(abs(real(eigs(K + 1e3*M, M, 9, 'smallestabs')) - 1e3));
        fprintf('Khong ngam, omega^2: '); fprintf('%.2g ', e); fprintf('\n');
        % EI, GJ tu bai toan Mx, My (|y| < 1 m) so voi ANSYS va mo hinh dam
        r = solve_DN(g, 8, 5, 3, 0); Bm = load('ansys/beam_ref.mat'); EI = [0 0 Bm.EIb]; GJ = [0 0 Bm.GJb];
        A = load('ansys/ansys_Mx.txt'); i = abs(A(:,1)) < 1; w = sample_spars(r.m, r.q(:,1), A(:,1), A(:,2), A(:,3));
        a = polyfit(A(i,1), (A(i,5)+A(i,7))/2, 2); c = polyfit(A(i,1), w(i), 2); EI(1:2) = 100./(2*[a(1) c(1)]);
        A = load('ansys/ansys_My.txt'); [~, p] = sample_spars(r.m, r.q(:,2), A(:,1), A(:,2), A(:,3));
        a = polyfit(A(i,1), (A(i,5)-A(i,7))./(A(i,2)-A(i,3)), 1); c = polyfit(A(i,1), p(i), 1); GJ(1:2) = 100./abs([a(1) c(1)]);
        fprintf('            ANSYS       tam       dam\nEI     %10.0f%10.0f%10.0f\nGJ     %10.0f%10.0f%10.0f\n', EI, GJ);
        save('tests_DN_1.mat', 'e', 'EI', 'GJ', '-v7');
    case 2
        grid = [8 4 3; 8 5 3; 14 5 3; 8 7 3]; fc = zeros(4,6);
        for i = 1:4
            r = solve_DN(g, grid(i,1), grid(i,2), grid(i,3), 8); fc(i,:) = r.f(1:6);
            pr(sprintf('Luoi ne px py = %d %d %d', grid(i,:)), fc(i,:));
        end
        save('tests_DN_2.mat', 'grid', 'fc', '-v7');
    case 3
        t = {'Ep cung mat cat theo day cung', 'Loi foam khong bien dang cat', 'Khong vat loi canh dai gia cuong', ...
             'Khong phat buoc nhay dw/dy, ne = 8', 'Khong phat buoc nhay dw/dy, ne = 16'}; fv = zeros(5,6);
        for i = 1:5
            g1 = g; ne = 8;
            switch i
                case 1, g1.k_chord = 1e6;
                case 2, g1.core_shear = false;
                case 3, g1.ramp = false;
                case 4, g1.jump_y = false;
                case 5, g1.jump_y = false; ne = 16;
            end
            r = solve_DN(g1, ne, 5, 3, 8); fv(i,:) = r.f(1:6); pr(t{i}, fv(i,:));
        end
        save('tests_DN_3.mat', 'fv', '-v7');
end
end
