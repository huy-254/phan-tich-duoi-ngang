% So thu tu vung day cung chua diem (d, y)
function k = zone_of(g, d, y)
k = ones(size(d));
for i = 2:numel(g.b)-1, k = k + (d > g.b{i}(y)); end
end
