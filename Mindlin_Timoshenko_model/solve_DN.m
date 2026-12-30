% Giai mo hinh tam. ne: so phan tu tren doan 0 .. 1.2 m; px, py: bac theo day cung, theo sai
% r.q: cot 1, 2 = cong xon (ngam y = -1.5 m), Mx, My = 100 N.m dat tai y = 1.5 m
%      cot 3    = ngam hai dau, tai thiet ke + trong luong
% r.f, r.V: dao dong rieng, ngam hai dau
function r = solve_DN(g, ne, px, py, nmode)
h = [linspace(0, 1.2, ne+1) linspace(1.2, g.y_tip-g.y_ramp, max(2,round(ne/5))+1) g.y_tip g.L];
h = uniquetol(h, 1e-9); ye = [-fliplr(h(2:end)) h];
m = plate_mesh(g, ye, px, py);
[K, M, r.mass] = assemble_plate(m);
root = 1:5*m.nx; tip = m.ndof-5*m.nx+1:m.ndof;
canti = setdiff(1:m.ndof, root); both = setdiff(canti, tip);
r.q = zeros(m.ndof, 3);
% Mo men dau mut phan bo thanh luc tai dung cac nut dau mut cua ANSYS (RBE3)
T = load('ansys/tip_nodes.txt'); d = min(max(g.chord - T(:,1), 1e-6), g.chord); z = T(:,2);
F = plate_fields(m, zone_of(g, d, g.L*ones(size(d))), d, g.L*ones(size(d)));
z0 = z - mean(z); x0 = T(:,1) - mean(T(:,1)); f = zeros(m.ndof, 3);
f(:,1) = -F.by'*(z0.*z)*100/sum(z0.^2);
f(:,2) = (F.bx'*(z0.*z) - F.w'*x0)*100/sum(x0.^2 + z0.^2);
r.q(canti,1:2) = K(canti,canti)\f(canti,1:2);
% Tai thiet ke: luc tap trung tai hai dam va trong luong
for s = 1:2
    y = g.load(:,1); d = g.spar(s).d0*ones(size(y));
    F = plate_fields(m, zone_of(g, d, y), d, y); f(:,3) = f(:,3) + F.w'*g.load(:,2)*g.share(s);
end
w1 = zeros(m.ndof,1); w1(1:5:end) = 1; f(:,3) = f(:,3) - g.grav*(M*w1);
r.q(both,3) = K(both,both)\f(both,3);
if nmode > 0
    [V, D] = eigs(K(both,both), M(both,both), nmode, 'smallestabs');
    [r.f, i] = sort(sqrt(diag(D))/2/pi); r.V = zeros(m.ndof, nmode); r.V(both,:) = V(:,i);
end
r.m = m;
end
