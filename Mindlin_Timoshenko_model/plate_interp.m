% Ma tran noi suy ham dang va cac dao ham theo x, y tai cac diem (d, y)
function G = plate_interp(m, zone, d, y)
zone = zone(:); d = d(:); y = y(:); nq = numel(y);
g = m.g;
% Bien truoc, bien sau cua vung va do doc cua chung theo y
xa = zeros(nq,1); xb = xa; h = 1e-3; xa1 = xa; xb1 = xa;
for k = 1:m.nz
    i = zone == k;
    xa(i) = g.xle(y(i)) - g.b{k}(y(i));    xa1(i) = g.xle(y(i)+h) - g.b{k}(y(i)+h);
    xb(i) = g.xle(y(i)) - g.b{k+1}(y(i));  xb1(i) = g.xle(y(i)+h) - g.b{k+1}(y(i)+h);
end
da = (xa1 - xa)/h; db = (xb1 - xb)/h;
% Doi (x, y) sang toa do phan tu (r, s)
x = g.xle(y) - d;
r = 2*(x - xa)./(xb - xa) - 1;
el = min(max(discretize(y, m.ye), 1), numel(m.ye)-1);
y0 = m.ye(el); y1 = m.ye(el+1); y0 = y0(:); y1 = y1(:);
s = 2*(y - y0)./(y1 - y0) - 1;
xr = (xb - xa)/2; xs = (da + db)/2 + r.*(db - da)/2; xrs = (db - da)/2;
sy = 2./(y1 - y0);
[A, A1, A2] = lagrange(m.rx, r); [B, B1, B2] = lagrange(m.ry, s);
B1 = B1.*sy; B2 = B2.*sy.^2;
npx = m.px + 1; npy = m.py + 1;
I = repmat((1:nq)', 1, npx*npy); J = zeros(nq, npx*npy);
V = zeros(nq, npx*npy, 6); q = 0;
for b = 1:npy
    for a = 1:npx
        q = q + 1;
        J(:,q) = ((el-1)*m.py + b - 1)*m.nx + (zone-1)*m.px + a;
        f = A(:,a).*B(:,b); fr = A1(:,a).*B(:,b); fs = A(:,a).*B1(:,b);
        frr = A2(:,a).*B(:,b); frs = A1(:,a).*B1(:,b); fss = A(:,a).*B2(:,b);
        % Dao ham trong he (x, y), co xet canh phan tu xien
        fx = fr./xr; fxs = frs./xr - fr.*xrs./xr.^2; fxx = frr./xr.^2;
        V(:,q,:) = cat(3, f, fx, fs - xs.*fx, fxx, fxs - xs.*fxx, ...
            fss - 2*xs.*fxs + xs.^2.*fxx);
    end
end
name = {'f','x','y','xx','xy','yy'};
for k = 1:6
    G.(name{k}) = sparse(I(:), J(:), reshape(V(:,:,k),[],1), nq, m.nn);
end
end

function [L, L1, L2] = lagrange(xn, x)
n = numel(xn); V = xn(:).^(0:n-1); C = inv(V);
P = x(:).^(0:n-1); k = 0:n-1;
P1 = [zeros(numel(x),1) P(:,1:n-1)].*k;
P2 = [zeros(numel(x),1) P1(:,1:n-1)].*k;
L = P*C; L1 = P1*C; L2 = P2*C;
end
