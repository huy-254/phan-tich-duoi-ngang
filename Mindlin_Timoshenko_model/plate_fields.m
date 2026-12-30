% Truong dong hoc Mindlin: U = u + z*betax, V = v + z*betay, W = w
function F = plate_fields(m, zone, d, y)
G = plate_interp(m, zone, d, y);
n = m.nn; Z = @(k) sparse(1:n, k:5:5*n, 1, n, 5*n);
W = Z(1); X = Z(2); Y = Z(3); U = Z(4); V = Z(5);
F.w = G.f*W;  F.bx = G.f*X; F.by = G.f*Y; F.u = G.f*U; F.v = G.f*V;
% Do cong va bien dang cat ngang
F.kx = G.x*X; F.ky = G.y*Y; F.kxy = G.y*X + G.x*Y;
F.gx = G.x*W + F.bx; F.gy = G.y*W + F.by;
F.wx = G.x*W; F.wy = G.y*W; F.wxx = G.xx*W; F.wxy = G.xy*W; F.wyy = G.yy*W;
F.ux = G.x*U; F.uy = G.y*U; F.vx = G.x*V; F.vy = G.y*V;
F.bxy = {G.x*X, G.y*X, G.x*Y, G.y*Y};
end
