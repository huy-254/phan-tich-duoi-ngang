% Do vong trung binh, goc xoan va chuyen vi u tu hai diem tren dam truoc (x1) va dam sau (x2)
function [w, phi, u] = sample_spars(m, q, y, x1, x2)
g = m.g; d1 = g.xle(y) - x1; d2 = g.xle(y) - x2;
F1 = plate_fields(m, zone_of(g, d1, y), d1, y); F2 = plate_fields(m, zone_of(g, d2, y), d2, y);
w1 = F1.w*q; w2 = F2.w*q;
w = (w1 + w2)/2; phi = (w1 - w2)./(x1 - x2); u = (F1.u*q + F2.u*q)/2;
end
