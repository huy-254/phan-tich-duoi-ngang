% Lap ma tran do cung K, khoi luong M: vo + mu dam + bung dam + rib
function [K, M, mass] = assemble_plate(m)
g = m.g;
% Diem tich phan tren toan mat bang
[xg, wg] = gauss_rule(m.px + 3); [yg, wy] = gauss_rule(m.py + 2);
q = struct('z',[],'d',[],'y',[],'w',[]);
for e = 1:numel(m.ye)-1
    h = m.ye(e+1) - m.ye(e);
    for j = 1:numel(yg)
        y = m.ye(e) + h*(1 + yg(j))/2;
        for k = 1:m.nz
            a = g.b{k}(y); b = g.b{k+1}(y); s = (1 + xg)/2; ds = wg/2;
            % Vung mui: diem Gauss don ve mep truoc, noi do doc vo lon
            if k == 1, s0 = surface_DN(g, 1e-6, y); a = s0.T/2*1.0001; ds = 2*s.*ds; s = s.^2; end
            q.z = [q.z; k*ones(size(s))]; q.d = [q.d; a + (b-a)*s];
            q.y = [q.y; y*ones(size(s))]; q.w = [q.w; (b-a)*ds*h/2*wy(j)];
        end
    end
end
F = plate_fields(m, q.z, q.d, q.y);
S = surface_DN(g, q.d, q.y);
nq = numel(q.y); Dg = @(v) spdiags(v, 0, nq, nq);
% Dien tich that cua hai mat vo
ar = 2*q.w./S.ca;
K = sparse(m.ndof, m.ndof); M = K;

% Bien dang mang cua vo tai cao do +-z: e do uon/xoan tam, em do u, v; kl la do cong cuc bo cua vo
e = {Dg(S.ca.^2)*(Dg(S.z)*F.kx + Dg(S.zx)*F.gx), Dg(S.z)*F.ky + Dg(S.zy)*F.gy, ...
     Dg(S.ca)*(Dg(S.z)*F.kxy + Dg(S.zx)*F.gy + Dg(S.zy)*F.gx)};
em = {Dg(S.ca.^2)*F.ux, F.vy, Dg(S.ca)*(F.uy + F.vx)};
kl = {F.wxx, F.wyy, 2*F.wxy};
tin = S.T - 2*S.t1; foam = S.mat == 1; wov = S.mat == 2; ud = S.mat == 3;
% kd: he so giam do cung uon cuc bo cua vo sandwich do loi foam bien dang cat
kd = ones(nq,1);
for k = 1:size(g.panel,1)
    i = q.d > g.panel(k,1) & q.d < g.panel(k,2) & foam; b = diff(g.panel(k,:));
    Df = g.Q45(1,1)*(S.T(i).^3 - tin(i).^3)/12; Ss = g.Gf*(tin(i) + S.t1(i)).^2./tin(i);
    if g.core_shear, kd(i) = 1./(1 + 12*Df./(Ss.*b.^2)); end
end
for i = 1:3
    for j = 1:3
        Qc = g.Q45(i,j)*wov + g.Qu(i,j)*ud + g.Qf(i,j)*foam;
        A = g.Q45(i,j)*2*S.t1 + Qc.*tin;
        D = g.Q45(i,j)*(S.T.^3 - tin.^3)/12 + Qc.*tin.^3/12;
        K = K + e{i}'*Dg(ar.*A)*e{j} + em{i}'*Dg(ar.*A)*em{j} + kl{i}'*Dg(ar.*kd.*D)*kl{j};
    end
end

% Chi dung khi kiem tra: ep cung mat cat theo day cung
if g.k_chord > 0
    K = K + F.wxx'*Dg(ar*g.k_chord)*F.wxx;
end

% Mu dam cong them do cung cat va do cung uon cuc bo cho lop vo
for s = 1:2
    p = g.spar(s); df = q.d - p.front(q.y);
    ic = df >= 0 & df <= p.w;
    is = abs(q.d - p.xs(q.y)) <= p.w_side/2;
    t = p.t_cap*ic + p.t_side*is; Gt = p.G_cap*p.t_cap*ic + p.G_side*p.t_side*is;
    zc = S.z - S.T/2 - t/2;
    b = Dg(zc)*F.kxy + Dg(S.zx)*F.gy + Dg(S.zy)*F.gx; bm = F.uy + F.vx;
    K = K + b'*Dg(2*q.w.*Gt)*b + bm'*Dg(2*q.w.*Gt)*bm;
    Dj = g.Q45(1,1)*((S.T + t).^3 - S.T.^3)/12;
    K = K + F.wxx'*Dg(2*q.w.*Dj)*F.wxx + F.wyy'*Dg(2*q.w.*Dj)*F.wyy;
end

% Foam giua hai mat vo o mep sau chiu cat
Kf = Dg(q.w.*S.gap*g.Gf);
K = K + F.gx'*Kf*F.gx + F.gy'*Kf*F.gy;

% Khoi luong vo va quan tinh xoay
rt_s = g.rho_ply*2*S.t1 + (g.rho_ply*(~foam) + g.rho_f*foam).*tin;
ms = ar.*rt_s + q.w.*S.gap*g.rho_f; Is = ar.*rt_s.*S.z.^2;
M = M + F.w'*Dg(ms)*F.w + F.u'*Dg(ms)*F.u + F.v'*Dg(ms)*F.v + F.bx'*Dg(Is)*F.bx + F.by'*Dg(Is)*F.by;
mass.skin = sum(ms);

% Phat buoc nhay dw/dx giua cac vung de do doc lien tuc
for k = 2:m.nz
    [y, w] = span_points(m.ye, m.py + 2);
    d = g.b{k}(y); n = numel(y);
    FL = plate_fields(m, (k-1)*ones(n,1), d, y); FR = plate_fields(m, k*ones(n,1), d, y);
    J = FL.wx - FR.wx; kp = 1e3*g.Q45(1,1)*(4*g.tp + g.t_core)^3/12/0.02;
    K = K + J'*spdiags(kp*w, 0, n, n)*J;
end

% Tuong tu, phat buoc nhay dw/dy giua cac phan tu doc sai: w chi lien tuc C0, neu khong phat thi
% moi bien phan tu la mot ban le cho phan uon cuc bo cua vo va tan so giam mai khi chia min luoi
if g.jump_y
    [xg, wg] = gauss_rule(m.px + 3);
    for k = 1:m.nz
        a = g.b{k}(0); b = g.b{k+1}(0); [dd, yy] = ndgrid(a + (b-a)*(1+xg)/2, m.ye(2:end-1));
        w = repmat((b-a)*wg/2, 1, size(yy,2)); dd = dd(:); yy = yy(:); n = numel(dd); zn = k*ones(n,1);
        FL = plate_fields(m, zn, dd, yy-1e-9); FR = plate_fields(m, zn, dd, yy+1e-9);
        J = FL.wy - FR.wy; K = K + J'*spdiags(kp*w(:), 0, n, n)*J;
    end
end

% Hai dam: phan tu duong Timoshenko nhung trong tam; c = 1: mu chinh + bung dam, c = 2: mu phu
mass.spar = 0; mass.cap = 0; mass.rib = 0;
for s = 1:2
    p = g.spar(s); [y, w] = span_points(m.ye, m.py + 2); 
    for c = 1:2
        if c == 1, d = p.xc(y); t = p.t_cap; b = p.w; E = p.E_cap;
        else, d = p.xs(y); t = p.t_side; b = p.w_side; E = p.E_side; end
        S = surface_DN(g, d, y); x = g.xle(y) - d;
        % (tx, 1)/ls: vecto chi phuong cua truc dam
        tx = (g.xle(y+1e-3) - x - pick(p,c,y+1e-3))/1e-3; ls = sqrt(1 + tx.^2);
        L = line_fields(plate_fields(m, zone_of(g, d, y), d, y), tx./ls, 1./ls);
        zt = (S.zx.*tx + S.zy)./ls;
        z = S.z - S.T/2 - t/2; ws = w.*ls; n = numel(y); Dn = @(v) spdiags(v, 0, n, n);
        b1 = Dn(z)*L.k + Dn(zt)*L.g;
        EA = 2*E*t*b;
        K = K + b1'*Dn(ws*EA)*b1 + L.e'*Dn(ws*EA)*L.e;
        mu = 2*g.rho_ply*t*b*ones(n,1); I = mu.*z.^2; mass.cap = mass.cap + sum(ws.*mu);
        if c == 1
            % Bung dam: uon, keo nen, cat va uon ngang bung (chong meo mat cat)
            h = 2*(z - t/2); hq = 2*z;
            K = K + L.k'*Dn(ws*p.E_web*p.tw.*h.^3/12)*L.k + L.e'*Dn(ws*p.E_web*p.tw.*h)*L.e ...
                  + L.g'*Dn(ws*p.G_web*p.tw.*hq)*L.g + L.gn'*Dn(ws*12*p.D_web./hq)*L.gn;
            mw = (g.rho_ply*p.tw + g.rho_f*p.core)*h; mu = mu + mw; I = I + mw.*h.^2/12;
            mass.spar = mass.spar + sum(ws.*mw);
        end
        M = M + line_mass(L, ws, mu, I);
    end
end

% Rib: phan tu duong noi hai dam, chi co do cung huu han giua hai dam
for i = 1:numel(g.rib.line)
    P = g.rib.line{i}; [x0, w0] = gauss_rule(m.px + 3);
    % Tich phan rieng trong tung vung day cung; so diem co dinh cho ca rib se thieu khi px lon
    rk = cellfun(@(b) (b(P(1,2)) - P(1,1))/(P(2,1) - P(1,1)), g.b); rk = [0 rk(rk > 1e-6 & rk < 1-1e-6) 1];
    r = reshape(rk(1:end-1) + diff(rk).*(1 + x0)/2, [], 1); w = reshape(w0.*diff(rk), [], 1);
    y = P(1,2) + (P(2,2) - P(1,2))*r;
    a = g.xle(P(1,2)) - P(1,1); b = g.xle(P(2,2)) - P(2,1);
    d = g.xle(y) - (a + (b - a)*r); l = hypot(b - a, P(2,2) - P(1,2));
    zn = zone_of(g, d, y);
    L = line_fields(plate_fields(m, zn, d, y), (b-a)/l*ones(size(y)), (P(2,2)-P(1,2))/l*ones(size(y)));
    S = surface_DN(g, d, y); h = 2*(S.z - S.T/2); ws = w/2*l; n = numel(y); Dn = @(v) spdiags(v, 0, n, n);
    K = K + L.k'*Dn(ws.*h.^3/12*g.rib.E*g.rib.tf)*L.k + L.g'*Dn(ws.*h*g.rib.G*g.rib.tf)*L.g ...
          + L.e'*Dn(ws.*h*g.rib.E*g.rib.tf)*L.e;
    mu = g.rib.m*h; mass.rib = mass.rib + sum(ws.*mu);
    M = M + line_mass(L, ws, mu, mu.*h.^2/12);
end
K = (K + K')/2; M = (M + M')/2;
mass.total = mass.skin + mass.cap + mass.spar + mass.rib;
end

function d = pick(p, c, y)
if c == 1, d = p.xc(y); else, d = p.xs(y); end
end

% Diem Gauss doc sai
function [y, w] = span_points(ye, n)
[x, wg] = gauss_rule(n); h = diff(ye(:)');
y = reshape(ye(1:end-1) + h.*(1 + x)/2, [], 1); w = reshape(h.*wg/2, [], 1);
end

% Bien dang doc theo duong co phuong (tx, ty): k = do cong, g = cat doc, gn = cat ngang, e = keo nen
function L = line_fields(F, tx, ty)
n = numel(tx); D = @(v) spdiags(v, 0, n, n); B = F.bxy;
L.k = D(tx.^2)*B{1} + D(tx.*ty)*(B{2} + B{3}) + D(ty.^2)*B{4};
L.g = D(tx)*F.gx + D(ty)*F.gy;
L.gn = D(ty)*F.gx - D(tx)*F.gy;
L.e = D(tx.^2)*F.ux + D(tx.*ty)*(F.uy + F.vx) + D(ty.^2)*F.vy;
L.F = F;
end

function M = line_mass(L, ws, mu, I)
n = numel(ws); A = spdiags(ws.*mu, 0, n, n); B = spdiags(ws.*I, 0, n, n); F = L.F;
M = F.w'*A*F.w + F.u'*A*F.u + F.v'*A*F.v + F.bx'*B*F.bx + F.by'*B*F.by;
end
