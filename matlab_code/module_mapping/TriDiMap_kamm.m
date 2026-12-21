function maps = TriDiMap_kamm(E, H, order)
validateattributes(E, {'numeric'}, {'real', 'nonempty'});
if ndims(E) > 3
    error('TriDiMap:MLInput', 'KAMM requires a 2D raster or 3D volume.');
end
validateattributes(H, {'numeric'}, {'real', 'size', size(E)});
if ~isscalar(order) || ~ismember(order, [1, 2])
    error('TriDiMap:MLInput', 'KAMM order must be 1 or 2.');
end
E = double(E);
H = double(H);
valid = isfinite(E) & isfinite(H) & E > 0 & H > 0;
if any(~valid(:))
    warning('TriDiMap:KAMMInvalidPairs', ...
        'Leaving %d nonfinite/nonpositive E-H positions unassigned.', sum(~valid(:)));
end
if ~any(valid(:))
    error('TriDiMap:MLInput', 'KAMM requires positive finite E-H pairs.');
end
if any(~isfinite(E(valid).*H(valid)))
    error('TriDiMap:MLInput', 'E*H overflows; check the input values and GPa units.');
end
scaleE = max(std(E(valid), 1), 1e-12);
scaleH = max(std(H(valid), 1), 1e-12);
names = {'KAMM', 'KAEM', 'KAPM', 'KAMM_RATIO', 'KAMM_NORMPROD'};
totals = zeros([size(E, 1), size(E, 2), size(E, 3), 5]);
count = double(valid); % The supplied KAMM definition includes the centre.
depthOffsets = 0;
if size(E, 3) > 1
    depthOffsets = -order:order;
end
for di = -order:order
    for dj = -order:order
        for dk = depthOffsets
            if abs(di) + abs(dj) + abs(dk) ~= order
                continue
            end
            rows = max(1, 1-di):min(size(E, 1), size(E, 1)-di);
            cols = max(1, 1-dj):min(size(E, 2), size(E, 2)-dj);
            depths = max(1, 1-dk):min(size(E, 3), size(E, 3)-dk);
            pair = valid(rows, cols, depths) & valid(rows+di, cols+dj, depths+dk);
            deltaE = E(rows, cols, depths) - E(rows+di, cols+dj, depths+dk);
            deltaH = H(rows, cols, depths) - H(rows+di, cols+dj, depths+dk);
            values = cat(4, abs(E(rows, cols, depths).*H(rows, cols, depths) - ...
                E(rows+di, cols+dj, depths+dk).*H(rows+di, cols+dj, depths+dk)), ...
                abs(deltaE), abs(deltaH), abs(deltaE./(deltaH + 1e-6)), ...
                (deltaE/scaleE).*(deltaH/scaleH));
            values(repmat(~pair, [1, 1, 1, 5])) = 0;
            totals(rows, cols, depths, :) = totals(rows, cols, depths, :) + values;
            count(rows, cols, depths) = count(rows, cols, depths) + pair;
        end
    end
end
for ii = 1:numel(names)
    map = totals(:, :, :, ii)./count;
    map(~valid) = NaN;
    maps.(names{ii}) = map;
end
maps.neighbourCount = count;
end
