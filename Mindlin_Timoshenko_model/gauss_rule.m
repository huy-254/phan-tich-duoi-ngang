% Diem va trong so Gauss-Legendre tren [-1, 1]
function [x, w] = gauss_rule(n)
b = (1:n-1)./sqrt(4*(1:n-1).^2 - 1);
[V, D] = eig(diag(b,1) + diag(b,-1));
[x, i] = sort(diag(D)); w = 2*V(1,i)'.^2;
end
