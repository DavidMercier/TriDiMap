function TriDiMap_exportRVE
gui = guidata(gcf);
if ~isfield(gui, 'ml') || ~isfield(gui.ml, 'result') || ...
        ~strcmp(get(gui.handles.pb_mlExportRVE_GUI, 'Enable'), 'on')
    errordlg('Plot valid ML clusters from a regular raster map before exporting an RVE.', ...
        '3D RVE export');
    return
end
labels = gui.ml.result.labels;
if ~gui.ml.key.raster || size(labels, 1) < 2 || size(labels, 2) < 2 || ...
        size(gui.ml.coordinates, 1) ~= numel(labels)
    errordlg('RVE export requires a complete regular raster with at least two positions along each axis.', ...
        '3D RVE export');
    return
end

lengthUnit = char(gui.config.strUnit_Length);
defaultThickness = num2str(gui.config.XStep);
answer = inputdlg( ...
    {sprintf('Assumed Z thickness for one layer (in %s):', lengthUnit)}, ...
    '3D RVE export', [1 55], {defaultThickness});
if isempty(answer)
    return
end
thickness = str2double(answer{1});
if ~isfinite(thickness) || thickness <= 0
    errordlg('The single-layer extrusion thickness must be finite and positive.', ...
        '3D RVE export');
    return
end

[name, folder] = uiputfile('*.zip', 'Export 3D RVE bundle', 'tridimap_rve.zip');
if isequal(name, 0)
    return
end
outputFile = fullfile(folder, name);
inputFile = [tempname, '.csv'];
cleanup = onCleanup(@() removeTemporaryFile(inputFile));
fid = fopen(inputFile, 'w');
if fid == -1
    error('TriDiMap:RVEExport', 'Cannot create temporary cluster map %s.', inputFile);
end
fprintf(fid, 'X,Y,Cluster\n');
values = [gui.ml.coordinates, double(labels(:))];
fprintf(fid, '%.17g,%.17g,%.0f\n', values');
fclose(fid);

pythonExecutable = getenv('TRIDIMAP_PYTHON_EXECUTABLE');
if isempty(pythonExecutable)
    pythonExecutable = 'python';
end
exporter = fullfile(fileparts(fileparts(fileparts(mfilename('fullpath')))), ...
    'python', 'rve_exporter.py');
methods = {'K-means', 'GMM', 'ISOMAP + K-means', 'SOM + K-means'};
features = {'H,E', 'H,E,KAMM', 'H/E,H^3/E^2', 'all mechanical and KAMM descriptors'};
method = methods{gui.config.mlMethod};
featureSet = features{gui.config.mlFeatures};
inputSource = 'raw';
if isfield(gui.ml.key, 'inputSource') && strcmp(gui.ml.key.inputSource, 'processed')
    inputSource = 'processed';
end
command = sprintf(['"%s" "%s" --input "%s" --output "%s" --thickness %.17g ' ...
    '--nz 1 --unit "%s" --method "%s" --features "%s" --input-source "%s"'], ...
    pythonExecutable, exporter, inputFile, outputFile, thickness, ...
    lengthUnit, method, featureSet, inputSource);
[status, output] = system(command);
if status ~= 0
    errordlg(sprintf('RVE export failed (exit code %d):\n%s', status, output), ...
        '3D RVE export');
    return
end
unassignedCount = sum(~isfinite(double(labels(:))) | double(labels(:)) == 0);
if unassignedCount > 0
    message = sprintf(['3D RVE exported to:\n%s\n\n' ...
        '%d unassigned cluster labels were filled using nearest-neighbor ' ...
        'interpolation for a complete mesh. See metadata.json in the bundle.'], ...
        outputFile, unassignedCount);
else
    message = sprintf('3D RVE exported to:\n%s', outputFile);
end
msgbox(message, '3D RVE export');
end

function removeTemporaryFile(filename)
if exist(filename, 'file') == 2
    delete(filename);
end
end
