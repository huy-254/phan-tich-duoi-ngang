% Hinh hoc vo tai (d, y): z = cao do mat giua vo, zx, zy = do doc, ca = cos goc nghieng
% t1 = be day moi lop mat, t2 = be day loi, T = tong; mat = vat lieu loi (1 foam, 2 woven, 3 UD doc sai)
function s = surface_DN(g, d, y)
s = mid(g, d, y); h = 1e-4;
sp = mid(g, d, y+h); sm = mid(g, d, y-h);
s.zy = (sp.z - sm.z)/(2*h);
end

function s = mid(g, d, y)
c = g.chord;
[t1, t2, s.mat, dT] = tiers(g, d, y); T0 = 2*t1 + t2;
% Tim diem d0 tren bien dang ngoai sao cho phap tuyen di qua mat giua vo tai d (chia doi)
lo = zeros(size(d)); hi = min(d + 0.01, c);
for it = 1:45
    m = (lo + hi)/2;
    [~, tn] = naca(m/c);
    up = m + T0/2.*tn./sqrt(1+tn.^2) > d;
    hi(up) = m(up); lo(~up) = m(~up);
end
d0 = (lo + hi)/2;
[z0, tn] = naca(d0/c); z0 = z0*c;
% Gan mep sau khong du cho cho ca chieu day vo: giam loi truoc, sau do giam lop mat
av = 0.8*z0; aft = d0/c > 0.5 & T0 > av;
t2(aft) = max(av(aft) - 2*t1(aft), 0.2*av(aft));
f = ones(size(d)); f(aft) = min(1, av(aft)./(2*t1(aft) + t2(aft))); dT(aft) = 0;
s.t1 = t1.*f; s.t2 = t2.*f; s.T = 2*s.t1 + s.t2;
s.ca = 1./sqrt(1 + tn.^2);
s.z = z0 - s.T/2.*s.ca;
s.z(aft) = z0(aft) - s.T(aft)/2;
s.zx = -tn + dT/2;
% gap: khe giua hai mat vo o vung mep sau, duoc lap bang foam
s.gap = 2*(z0 - s.T).*aft;
end

% Be day lop mat, loi; dT = dao ham be day theo d trong doan vat
function [t1, t2, mat, dT] = tiers(g, d, y)
tp = g.tp; ya = abs(y);
eta = min(max((ya - g.y_tip)/g.y_ramp + 1, 0), 1);      % 0: phan trong, 1: vung sat ngam
if ~g.ramp, eta = double(ya > g.y_tip); end
B = g.band; L = g.L_ramp;
in = (d >= B(1,1) & d <= B(1,2)) | (d >= B(2,1) & d <= B(2,2));
dist = inf(size(d)); sg = zeros(size(d)); len = ones(size(d));
i = d < B(1,1);               dist(i) = B(1,1) - d(i); sg(i) = -1; len(i) = L(1);
i = d > B(1,2) & d < B(2,1);  a = d(i) - B(1,2); b = B(2,1) - d(i);
dist(i) = min(a, b); sg(i) = 1 - 2*(b < a); len(i) = L(2);
i = d > B(2,2);               dist(i) = d(i) - B(2,2); sg(i) = 1; len(i) = L(3);
r = min(dist./len, 1); if ~g.ramp, r = ones(size(d)); end
r(in) = 0;                                              % 0: dai gia cuong, 1: vo thuong
full = g.t_core*(1-eta) + 4*tp*eta;
t1 = 2*tp*(1 + eta.*(1-r));
t2 = 4*tp + (full - 4*tp).*r;
dT = (full - 4*tp - 4*tp*eta).*sg./len.*(r > 0 & r < 1);
mat = 1 + (ya >= g.y_tip); mat(in) = 3;
end

% NACA 0015: tung do va do doc
function [z, t] = naca(x)
x = max(x, 1e-12);
z = 0.75*(0.2969*sqrt(x) - 0.126*x - 0.3516*x.^2 + 0.2843*x.^3 - 0.1015*x.^4);
t = 0.75*(0.14845./sqrt(x) - 0.126 - 0.7032*x + 0.8529*x.^2 - 0.406*x.^3);
end
