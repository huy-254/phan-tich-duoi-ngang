% Hinh hoc, vat lieu, xep lop cua duoi ngang (chu nhat, khong mui ten, y = -1.5 .. 1.5 m)
% He truc: x huong ve truoc, y doc sai, z len. d = khoang cach tu mep truoc ve sau
% Ma tran Q viet trong he (x, y): lop UD 0 do nam doc y nen goc trong laminate la pi/2
% split: diem chia them trong cac vung rong (m, tu mep truoc), chi de kiem tra hoi tu
function g = model_DN(split)
if nargin < 1, split = []; end
material_2D; PVC_Foam;
g.L = 1.5; g.chord = 0.55;
g.core_shear = true;            % ke bien dang cat cua loi foam
g.k_chord = 0;                  % do cung phu de ep cung mat cat (0 = khong ep)
g.jump_y = true;                % phat buoc nhay dw/dy giua cac phan tu doc sai
g.ramp = true;                  % vat loi foam sat dai gia cuong nhu hinh hoc SOLSH190
g.rho_ply = rho_UD; g.rho_f = rho_core; g.Gf = G12_core; g.tp = t_UD;
lam = @(th) laminate(E1_UD*ones(size(th)), E2_UD*ones(size(th)), th, t_UD*ones(size(th)), ...
    G12_UD*ones(size(th)), nju12_UD*ones(size(th)), 0)/(numel(th)*t_UD);
g.Q45 = lam([pi/4 -pi/4]);
g.Qu = lam(pi/2);
g.Qf = E1_core/(1-nju12_core^2)*[1 nju12_core 0; nju12_core 1 0; 0 0 (1-nju12_core)/2];
g.t_core = 0.005;               % loi foam cua vo
g.y_tip = 1.45; g.y_ramp = 0.0188;  % vung sat ngam va doan vat ngay truoc no

% Hai dam. cap: mu dam (0 = doc dam), side: side cap 4 woven, bung: moi thanh 4 woven
W = [pi/4 -pi/4]; U4 = zeros(1,4);
cap = {[W U4 W U4 W U4 W], [W U4 W U4 W]}; side = repmat(W,1,4);
S45 = inv(g.Q45); Ew = 1/S45(1,1); Gw = 1/S45(3,3);
xi = [0.1618 0.6909]; core = [0.014 0.016]; w_side = [0.011148 0.011225]; sgn = [1 -1];
c = g.chord; tw = 8*t_UD;
for s = 1:2
    iS = inv(lam(cap{s}));
    p.t_cap = numel(cap{s})*t_UD; p.t_side = numel(side)*t_UD;
    p.w = 2*tw + core(s); p.tw = 2*tw; p.core = core(s);
    p.E_cap = 1/iS(1,1); p.G_cap = 1/iS(3,3); p.E_side = Ew; p.G_side = Gw;
    p.w_side = w_side(s); p.E_web = Ew; p.G_web = Gw;
    p.D_web = g.Q45(1,1)*(p.w^3 - p.core^3)/12;
    dc = xi(s)*c; ds = dc + sgn(s)*(p.w + w_side(s))/2;
    p.d0 = dc; p.xc = @(y) dc + 0*y; p.xs = @(y) ds + 0*y; p.front = @(y) dc - p.w/2 + 0*y;
    g.spar(s) = p;
end
% Dai gia cuong 40/42 mm dat doi xung tren mu dam + side cap
m1 = xi(1)*c + w_side(1)/2; m2 = xi(2)*c - w_side(2)/2;
g.band = [m1-0.020 m1+0.020; m2-0.021 m2+0.021];
% Chieu dai doan vat loi canh dai gia cuong (mot phan tu cua luoi SOLSH190)
g.L_ramp = [g.band(1,1)*cos(pi*11/24), (g.band(2,1)-g.band(1,2))/16, (c-g.band(2,2))/10];
g.c = @(y) c + 0*y; g.xle = @(y) c + 0*y;
% Bien cac vung (phan tu) theo day cung: moi diem ma hinh hoc hoac do cung doi dot ngot deu la bien vung,
% gom mep dai gia cuong, duong dam va side cap, mep mu dam, hai dau doan vat loi, cho mep sau het du cho.
% Neu de diem gay nam ben trong phan tu bac cao thi nghiem hoi tu rat cham.
s1 = g.spar(1); s2 = g.spar(2); e1 = s1.d0 + s1.w/2; e2 = s2.d0 - s2.w/2;
x_te = fzero(@(x) 0.8*0.75*(0.2969*sqrt(x) - 0.126*x - 0.3516*x^2 + 0.2843*x^3 - 0.1015*x^4)*c - (4*t_UD + g.t_core), [0.8 0.99])*c;
e = [0 g.band(1,1)-g.L_ramp(1) g.band(1,1) e1-s1.w s1.xc(0) e1 s1.xs(0) e1+w_side(1) g.band(1,2) g.band(1,2)+g.L_ramp(2) ...
     g.band(2,1)-g.L_ramp(2) g.band(2,1) e2-w_side(2) s2.xs(0) e2 s2.xc(0) e2+s2.w g.band(2,2) g.band(2,2)+g.L_ramp(3) x_te c];
e = sort([e split]);
g.b = cell(1,numel(e)); for k = 1:numel(e), g.b{k} = @(y) e(k) + 0*y; end
g.panel = [g.band(1,2) g.band(2,1); g.band(2,2) c];   % vung vo tua giua hai dam va sau dam sau: giam do cung uon do loi foam cat
% Rib: 2woven/foam 10/2woven, tu mat sau dam truoc den mat truoc dam sau
g.rib.tf = 8*t_UD; g.rib.t = 0.010 + 8*t_UD; g.rib.E = Ew; g.rib.G = Gw;
g.rib.m = 8*t_UD*rho_UD + 0.010*rho_core;
d1 = xi(1)*c + g.spar(1).w/2; d2 = xi(2)*c - g.spar(2).w/2;
g.rib.y = [-1.5+g.rib.t/2 -1.2 0 1.2 1.5-g.rib.t/2];
for i = 1:5, g.rib.line{i} = [d1 g.rib.y(i); d2 g.rib.y(i)]; end
% Tai thiet ke [y F]: 80 % vao dam truoc, 20 % vao dam sau, cong trong luong ban than
g.load = load('aerodynamic_load.txt'); g.share = [0.8 0.2]; g.grav = 9.81;
end
