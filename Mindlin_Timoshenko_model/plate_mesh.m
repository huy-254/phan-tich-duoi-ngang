% Luoi phan tu bac cao: moi vung day cung x moi khoang sai ye la mot phan tu bac px x py
% 5 bac tu do moi nut: [w betax betay u v]
function m = plate_mesh(g, ye, px, py)
m.g = g; m.ye = ye; m.px = px; m.py = py;
m.nz = numel(g.b) - 1;
m.nx = m.nz*px + 1; m.ny = (numel(ye)-1)*py + 1;
m.nn = m.nx*m.ny; m.ndof = 5*m.nn;
m.rx = gll(px); m.ry = gll(py);
end

% Nut Gauss-Lobatto-Legendre
function x = gll(p)
c = legendre_coef(p);
x = [-1; sort(roots(polyder(c))); 1];
end

function c = legendre_coef(p)
a = 1; c = [1 0];
for n = 1:p-1
    [a, c] = deal(c, ((2*n+1)*[c 0] - n*[0 0 a])/(n+1));
end
end
