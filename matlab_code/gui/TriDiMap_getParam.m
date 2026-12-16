%% Copyright 2014 MERCIER David
function TriDiMap_getParam
%% Function to get parameters from the GUI
gui = guidata(gcf);
h = gui.handles;

gui.config.dataType = get(h.pm_set_file, 'Value');
gui.config.N_XStep_default = str2num(get(h.value_numXindents_GUI, 'String'));
gui.config.N_YStep_default = str2num(get(h.value_numYindents_GUI, 'String'));
gui.config.XStep = str2num(get(h.value_deltaXindents_GUI, 'String'));
gui.config.YStep = str2num(get(h.value_deltaYindents_GUI, 'String'));

gui.config.MinXCrop = str2num(get(h.value_MinXCrop_GUI, 'String'));
gui.config.MaxXCrop = str2num(get(h.value_MaxXCrop_GUI, 'String'));
gui.config.MinYCrop = str2num(get(h.value_MinYCrop_GUI, 'String'));
gui.config.MaxYCrop = str2num(get(h.value_MaxYCrop_GUI, 'String'));

selectedColormap = char(get_value_popupmenu(h.colormap_GUI, listColormap));
gui.config.grayscalePlots = strcmp(selectedColormap, 'Grayscale (all plots)');
if ~gui.config.grayscalePlots
    gui.config.colorMap = selectedColormap;
end
gui.config.flipColor = get(h.cb_flipColormap_GUI, 'Value');

if strcmp(get(h.binarization_GUI, 'String'), 'BINARIZATION')
    set([h.cb_log_plot_GUI, h.cb_MinMax_plot_GUI], 'Enable', 'on');
    gui.config.property = get(h.property_GUI, 'Value');
    styles = listPlot;
    if gui.config.property == 10
        styles = styles(1:7);
        if get(h.pm_pixData_GUI, 'Value') > numel(styles)
            set(h.pm_pixData_GUI, 'Value', 1);
        end
    end
    set(h.pm_pixData_GUI, 'String', styles);
    if gui.config.property == 10
        set(h.pm_surfShading_GUI, 'String', listSurf);
        if get(h.pm_pixData_GUI, 'Value') == 7 && get(h.pm_surfShading_GUI, 'Value') > 2
            set(h.pm_surfShading_GUI, 'Value', 1);
        end
    end
    set(get(h.bg2_property_GUI_1_2, 'Children'), 'Enable', 'on');
    set([h.pm_pixData_GUI, h.cb_pixNaN_GUI], 'TooltipString', '');
    set([h.pm_mlMetric_GUI, h.pm_mlOrder_GUI, h.pm_mlNeighbours_GUI, h.pm_ehSource_GUI], 'Visible', 'off');
    set(h.pm_clusterEnvelope_GUI, 'Position', [0.02 0.45 0.80 0.10], ...
        'String', {'No envelopes / legend', 'Convex hull / legend', 'Ellipse fit / legend'});
    if gui.config.property == 10
        set(h.pm_mlMetric_GUI, 'Parent', h.bg_property_GUI_1_2, ...
            'Position', [0.02 0.68 0.48 0.10]);
        set(h.pm_mlOrder_GUI, 'Parent', h.bg_property_GUI_1_2, ...
            'Position', [0.52 0.68 0.46 0.10]);
    else
        set(h.pm_mlMetric_GUI, 'Parent', h.bg_property_GUI_3, ...
            'Position', [0.02 0.43 0.80 0.12]);
        set(h.pm_mlOrder_GUI, 'Parent', h.bg2_property_GUI_3, ...
            'Position', [0.02 0.38 0.94 0.12]);
    end
    mapFields = {'pm_pixData_GUI', 'pm_surfShading_GUI', 'cb_meshOption_GUI', ...
        'cb_pixNaN_GUI', 'title_NaNratio_GUI', 'value_NaNratio_GUI', 'unit_NaNratio_GUI', ...
        'cb_interpMap_GUI', 'pm_interpMap_GUI', 'cb_smoothMap_GUI', 'pm_smoothMap_GUI', ...
        'cb_errorMap_GUI', 'pm_contourPlotMap_GUI', 'cb_textContourPlotMap_GUI'};
    kammY = [0.55, 0.55, 0.55, 0.43, 0.44, 0.44, 0.44, ...
        0.32, 0.32, 0.21, 0.21, 0.11, 0.01, 0.01];
    for ii = 1:numel(mapFields)
        control = h.(mapFields{ii});
        if ~isappdata(control, 'TriDiMapMapPosition')
            setappdata(control, 'TriDiMapMapPosition', get(control, 'Position'));
        end
        position = getappdata(control, 'TriDiMapMapPosition');
        if gui.config.property == 10
            position(2) = kammY(ii);
            position(4) = min(position(4), 0.10);
        end
        set(control, 'Position', position);
    end
    
    if gui.config.property == 3
        set(h.pm_sectPlot_GUI, 'Visible', 'on');
        set(h.pm_ehSource_GUI, 'Visible', 'on', 'Enable', 'on');
        gui.config.ehSource = get(h.pm_ehSource_GUI, 'Value');
        if isfield(gui.data, 'coordinates')
            set(h.pm_ehSource_GUI, 'Value', 1, 'Enable', 'off');
            gui.config.ehSource = 1;
        end
        gui.config.HVal_ThresLines = ...
            str2num(get(h.value_Hth_ValEH_GUI, 'String'));
        gui.config.EVal_ThresLines = ...
            str2num(get(h.value_Eth_ValEH_GUI, 'String'));
        gui.config.plotClusters = get(h.pm_sectPlot_GUI, 'Value');
        if gui.config.plotClusters == 1 || gui.config.plotClusters >= 3
            set(h.title_Hth_ValEH_GUI, 'Visible', 'off');
            set(h.value_Hth_ValEH_GUI, 'Visible', 'off');
            set(h.unit_Hth_ValEH_GUI, 'Visible', 'off');
            set(h.title_Eth_ValEH_GUI, 'Visible', 'off');
            set(h.value_Eth_ValEH_GUI, 'Visible', 'off');
            set(h.unit_Eth_ValEH_GUI, 'Visible', 'off');
            set(h.cb_thresPlot_GUI, 'Visible', 'off');
            set(h.cb_sectMVPlot_GUI, 'Visible', 'off');
            set(h.cb_plotSectMap_GUI, 'Visible', 'off');
            set(h.title_K_GMM_GUI, 'Visible', 'off');
            set(h.value_K_GMM_GUI, 'Visible', 'off');
            set(h.pm_clusterEnvelope_GUI, 'Visible', 'off');
            gui.config.plotThresLines = 0;
            gui.config.plotSectMap = 0;
            if gui.config.plotClusters == 3
                gui.config.K_GMM_old = gui.config.K_GMM;
                gui.config.K_GMM = str2num(get(h.value_K_GMM_GUI, 'String'));
                if gui.config.K_GMM_old ~= gui.config.K_GMM
                    gui.config.flag_ClusterGauss = 0;
                end
                set(h.title_K_GMM_GUI, 'Visible', 'on');
                set(h.value_K_GMM_GUI, 'Visible', 'on');
                set(h.cb_plotSectMap_GUI, 'Visible', 'on');
                gui.config.plotSectMap = get(h.cb_plotSectMap_GUI, 'Value');
                set(h.pm_clusterEnvelope_GUI, 'Visible', 'on');
                set(h.pb_diffEHmapCluster_GUI, 'Visible', 'on');
            end
        elseif gui.config.plotClusters == 2
            set(h.title_Hth_ValEH_GUI, 'Visible', 'on');
            set(h.value_Hth_ValEH_GUI, 'Visible', 'on');
            set(h.unit_Hth_ValEH_GUI, 'Visible', 'on');
            set(h.title_Eth_ValEH_GUI, 'Visible', 'on');
            set(h.value_Eth_ValEH_GUI, 'Visible', 'on');
            set(h.unit_Eth_ValEH_GUI, 'Visible', 'on');
            set(h.cb_thresPlot_GUI, 'Visible', 'on');
            set(h.cb_sectMVPlot_GUI, 'Visible', 'on');
            set(h.cb_plotSectMap_GUI, 'Visible', 'on');
            set(h.title_K_GMM_GUI, 'Visible', 'off');
            set(h.value_K_GMM_GUI, 'Visible', 'off');
            set(h.pm_clusterEnvelope_GUI, 'Visible', 'off');
            gui.config.plotThresLines = get(h.cb_thresPlot_GUI, 'Value');
            gui.config.plotSectMap = get(h.cb_plotSectMap_GUI, 'Value');
            set(h.pb_diffEHmapCluster_GUI, 'Visible', 'off');
        end
        gui.config.phaseDensity = isfield(h, 'pm_phaseDensity_GUI') && ...
            get(h.pm_phaseDensity_GUI, 'Value') == 2;
        if gui.config.phaseDensity
            set(h.cb_plotSectMap_GUI, 'Value', 0, 'Enable', 'off');
            gui.config.plotSectMap = 0;
        else
            set(h.cb_plotSectMap_GUI, 'Enable', 'on');
        end
        mlControls = [h.pm_mlFeatures_GUI, h.pm_mlMethod_GUI, h.pm_mlOrder_GUI, ...
            h.pm_mlView_GUI, h.pb_mlExport_GUI, h.pb_mlExportRVE_GUI, h.pm_mlMetric_GUI];
        set(mlControls, 'Visible', 'off');
        set(h.pm_phaseDensity_GUI, 'Visible', 'on');
        if gui.config.plotClusters == 4
            set(mlControls, 'Visible', 'on');
            set(h.pm_phaseDensity_GUI, 'Visible', 'off');
            set(h.pb_diffEHmapCluster_GUI, 'Visible', 'off');
            set([h.title_K_GMM_GUI, h.value_K_GMM_GUI], 'Visible', 'on');
            set(h.pb_mlExport_GUI, 'Enable', 'off');
            set(h.pb_mlExportRVE_GUI, 'Enable', 'off');
            gui.config.mlFeatures = get(h.pm_mlFeatures_GUI, 'Value');
            gui.config.mlMethod = get(h.pm_mlMethod_GUI, 'Value');
            neighbourChoices = [5, 10, 20, 50];
            gui.config.mlNeighbours = neighbourChoices(get(h.pm_mlNeighbours_GUI, 'Value'));
            if gui.config.mlMethod == 3
                set(h.pm_mlNeighbours_GUI, 'Visible', 'on');
            end
            gui.config.mlOrder = get(h.pm_mlOrder_GUI, 'Value');
            gui.config.mlView = get(h.pm_mlView_GUI, 'Value');
            gui.config.mlEnvelope = get(h.pm_clusterEnvelope_GUI, 'Value');
            if ismember(gui.config.mlView, [1, 6])
                set(h.pm_clusterEnvelope_GUI, 'Visible', 'on', ...
                    'Position', [0.02 0.10 0.94 0.10], ...
                    'String', {'No envelopes / phase legend', ...
                    'Convex hull / phase legend', 'Ellipse fit / phase legend'});
            end
            gui.config.mlMetric = get(h.pm_mlMetric_GUI, 'Value');
            gui.config.mlK = str2double(get(h.value_K_GMM_GUI, 'String'));
            gui.config.phaseDensity = gui.config.mlView == 4;
        end
    elseif gui.config.property == 10
        set([get(h.bg_property_GUI_3, 'Children'); get(h.bg2_property_GUI_3, 'Children')], ...
            'Visible', 'off');
        set([h.pm_mlMetric_GUI, h.pm_mlOrder_GUI], 'Visible', 'on');
        set(h.pb_mlExport_GUI, 'Enable', 'off');
        set(h.pb_mlExportRVE_GUI, 'Enable', 'off');
        gui.config.mlOrder = get(h.pm_mlOrder_GUI, 'Value');
        gui.config.mlMetric = get(h.pm_mlMetric_GUI, 'Value');
        gui.config.plotSectMap = 0;
        gui.config.phaseDensity = false;
        set(h.cb_plotSectMap_GUI, 'Value', 0);
    elseif gui.config.property > 3
        gui.config.binSize = str2num(get(h.value_BinSizeHist_GUI, 'String'));
        gui.config.autobinSize  = get(h.cb_autoBinSizeHist_GUI, 'Value');
        gui.config.MinHistVal = str2num(get(h.value_MinValHist_GUI, 'String'));
        gui.config.MaxHistVal = str2num(get(h.value_MaxValHist_GUI, 'String'));
        if gui.config.MaxHistVal <= gui.config.MinHistVal
            disp('Wrong inputs for min and max values!');
            gui.config.MaxHistVal = 2*gui.config.MinHistVal;
            set(h.value_MaxValHist_GUI, 'String', num2str(gui.config.MaxHistVal));
        end
        gui.config.MinCDFVal = str2num(get(h.value_MinValCDF_GUI, 'String'));
        gui.config.MaxCDFVal = str2num(get(h.value_MaxValCDF_GUI, 'String'));
        %set(h.pm_sectPlot_GUI, 'Value', 1);
        set(h.cb_plotSectMap_GUI, 'Value', 0);
        gui.config.plotSectMap = 0;
    end
    if gui.config.property < 3
        set(gui.handles.title_z_values_prop_GUI, 'Visible', 'on');
        set(gui.handles.value_z_values_GUI, 'Visible', 'on');
        set(gui.handles.unit_z_values_GUI, 'Visible', 'on');
        %set(h.pm_sectPlot_GUI, 'Value', 1);
        set(h.cb_plotSectMap_GUI, 'Value', 0);
        gui.config.plotSectMap = 0;
    else
        set(gui.handles.title_z_values_prop_GUI, 'Visible', 'off');
        set(gui.handles.value_z_values_GUI, 'Visible', 'off');
        set(gui.handles.unit_z_values_GUI, 'Visible', 'off');
    end
    gui.config.rawData = get(h.pm_pixData_GUI, 'Value');
    gui.config.shadingData = get(h.pm_surfShading_GUI, 'Value');
    gui.config.meshHidden = get(h.cb_meshOption_GUI, 'Value');
    gui.config.zAxisRatioVal = str2num(get(h.value_zAxisRatio_GUI, 'String'));
    if gui.config.rawData == 2
        gui.config.contourPlot = get(h.pm_contourPlotMap_GUI, 'Value');
        set(h.pm_contourPlotMap_GUI, 'Visible', 'on');
        if gui.config.contourPlot > 1
            set(h.cb_textContourPlotMap_GUI, 'Visible', 'on');
        else
            set(h.cb_textContourPlotMap_GUI, 'Visible', 'off');
        end
    else
        gui.config.contourPlot = 0;
        set(h.pm_contourPlotMap_GUI, 'Visible', 'off');
        set(h.cb_textContourPlotMap_GUI, 'Visible', 'off');
    end
    if gui.config.rawData == 2 || gui.config.rawData == 3
        set(h.pm_surfShading_GUI, 'Visible', 'on');
    elseif gui.config.rawData == 7
        set(h.pm_surfShading_GUI, 'Visible', 'on');
        listSurfVal = listSurf;
        set(h.pm_surfShading_GUI, 'String', listSurfVal(1:2,:));
    else
        set(h.pm_surfShading_GUI, 'Visible', 'off');
    end
    if gui.config.rawData == 6
        set(h.cb_meshOption_GUI, 'Visible', 'on');
    else
        set(h.cb_meshOption_GUI, 'Visible', 'off');
    end
    if gui.config.rawData == 1
        set(h.title_zAxisRatio_GUI, 'Visible', 'off');
        set(h.value_zAxisRatio_GUI, 'Visible', 'off');
    else
        set(h.title_zAxisRatio_GUI, 'Visible', 'on');
        set(h.value_zAxisRatio_GUI, 'Visible', 'on');
    end
    if gui.config.rawData == 8
        set(h.title_sliceNum_GUI, 'Visible', 'on');
        set(h.value_sliceNum_GUI, 'Visible', 'on');
        set(h.title_sliceDepthMin_GUI, 'Visible', 'on');
        set(h.value_sliceDepthMin_GUI, 'Visible', 'on');
        set(h.title_sliceDepthMax_GUI, 'Visible', 'on');
        set(h.value_sliceDepthMax_GUI, 'Visible', 'on');
        set(h.title_alphaMap_GUI, 'Visible', 'on');
        set(h.value_alphaMap_GUI, 'Visible', 'on');
        set(h.pb_gif_GUI, 'Visible', 'on');
    else
        set(h.title_sliceNum_GUI, 'Visible', 'off');
        set(h.value_sliceNum_GUI, 'Visible', 'off');
        set(h.title_sliceDepthMin_GUI, 'Visible', 'off');
        set(h.value_sliceDepthMin_GUI, 'Visible', 'off');
        set(h.title_sliceDepthMax_GUI, 'Visible', 'off');
        set(h.value_sliceDepthMax_GUI, 'Visible', 'off');
        set(h.title_alphaMap_GUI, 'Visible', 'off');
        set(h.value_alphaMap_GUI, 'Visible', 'off');
        set(h.pb_gif_GUI, 'Visible', 'off');
    end
    gui.config.sliceNum = str2num(get(h.value_sliceNum_GUI, 'String'));
    gui.config.sliceDepthMin = str2num(get(h.value_sliceDepthMin_GUI, 'String'));
    gui.config.sliceDepthMax = str2num(get(h.value_sliceDepthMax_GUI, 'String'));
    gui.config.alpha = str2num(get(h.value_alphaMap_GUI, 'String'));
    if gui.config.alpha > 1 || gui.config.alpha < 0
        gui.config.alpha = 0.5;
        warning('Alpha value can''t be less than 0 and higher than 1!');
        set(h.value_alphaMap_GUI, 'String', num2str(gui.config.alpha));
    end
    gui.config.noNan = get(h.cb_pixNaN_GUI, 'Value');
    if ~gui.config.noNan
        set(h.cb_interpMap_GUI, 'Value', 0);
        set(h.cb_interpMap_GUI, 'Visible', 'off');
        set(h.pm_interpMap_GUI, 'Visible', 'off');
        set(h.cb_smoothMap_GUI, 'Value', 0);
        set(h.cb_smoothMap_GUI, 'Visible', 'off');
        set(h.pm_smoothMap_GUI, 'Visible', 'off');
        gui.config.binarizedGrid = 0;
        if ~isfield(gui.data, 'coordinates')
            disp('Interpolation and smoothing not active, because NaN values not removed/corrected !');
        end
    else
        set(h.cb_interpMap_GUI, 'Visible', 'on');
        set(h.pm_interpMap_GUI, 'Visible', 'on');
        set(h.cb_smoothMap_GUI, 'Visible', 'on');
        set(h.pm_smoothMap_GUI, 'Visible', 'on');
        set(h.cb_errorMap_GUI, 'Visible', 'on');
    end
    
    gui.config.interpBool = get(h.cb_interpMap_GUI, 'Value');
    if gui.config.interpBool == 0
        gui.config.interpFactVal = 1;
    end
    gui.config.interpFactStr = get_value_popupmenu(h.pm_interpMap_GUI, listInterp);
    gui.config.interpFact = get(h.pm_interpMap_GUI, 'Value');
    if gui.config.interpBool == 1
        if gui.config.interpFact == 1
            gui.config.interpFactVal = 2;
        elseif gui.config.interpFact == 2
            gui.config.interpFactVal = 4;
        elseif gui.config.interpFact == 3
            gui.config.interpFactVal = 8;
        elseif gui.config.interpFact == 4
            gui.config.interpFactVal = 16;
        end
        set(h.pm_interpMap_GUI, 'Visible', 'on');
    else
        set(h.pm_interpMap_GUI, 'Visible', 'off');
    end
    
    gui.config.smoothBool = get(h.cb_smoothMap_GUI, 'Value');
    gui.config.smoothFactStr = get_value_popupmenu(h.pm_smoothMap_GUI, listSmooth);
    gui.config.smoothFact = get(h.pm_smoothMap_GUI, 'Value');
    if gui.config.smoothBool
        set(h.cb_errorMap_GUI, 'Visible', 'on');
        set(h.pm_smoothMap_GUI, 'Visible', 'on');
    else
        set(h.cb_errorMap_GUI, 'Visible', 'off');
        set(h.cb_errorMap_GUI, 'Value', 0);
        set(h.pm_smoothMap_GUI, 'Visible', 'off');
    end
    
    if isempty(get(h.value_MinVal_GUI, 'String'))
        gui.config.minVal = NaN;
    else
        gui.config.minVal = str2num(get(h.value_MinVal_GUI, 'String'));
    end
    if isempty(get(h.value_MaxVal_GUI, 'String'))
        gui.config.maxVal = NaN;
    else
        gui.config.maxVal = str2num(get(h.value_MaxVal_GUI, 'String'));
    end
    
    gui.config.normalizationStep = get(h.cb_normMap_GUI, 'Value');
    gui.config.normalizationStepVal = get(h.pm_normMap_GUI, 'Value');
    if gui.config.normalizationStep
        set(h.pm_autoColorbar_GUI, 'Value', 1);
        set(h.cb_transMap_GUI, 'Visible', 'off');
        set(h.value_transMap_GUI, 'Visible', 'off');
    else
        set(h.cb_transMap_GUI, 'Visible', 'on');
        set(h.value_transMap_GUI, 'Visible', 'on');
    end
    gui.config.translationStep = get(h.cb_transMap_GUI, 'Value');
    gui.config.translationStepVal = str2num(get(h.value_transMap_GUI, 'String'));
    if gui.config.translationStep
        set(h.value_transMap_GUI, 'Visible', 'on');
        set(h.unit_transMap_GUI, 'Visible', 'on');
        set(h.cb_normMap_GUI, 'Visible', 'off');
        set(h.pm_normMap_GUI, 'Visible', 'off');
    else
        set(h.value_transMap_GUI, 'Visible', 'off');
        set(h.unit_transMap_GUI, 'Visible', 'off');
        set(h.cb_normMap_GUI, 'Visible', 'on');
        set(h.pm_normMap_GUI, 'Visible', 'on');
        set(h.cb_transMap_GUI, 'Value', 0);
    end
    if gui.config.normalizationStep
        set(h.pm_normMap_GUI, 'Visible', 'on');
    else
        set(h.pm_normMap_GUI, 'Visible', 'off');
        set(h.cb_normMap_GUI, 'Value', 0);
    end
    gui.config.scaleAxis = get(h.pm_autoColorbar_GUI, 'Value');
    gui.config.cmin = str2num(get(h.value_colorMin_GUI, 'String'));
    gui.config.cmax = str2num(get(h.value_colorMax_GUI, 'String'));
    gui.config.logZ = get(h.cb_log_plot_GUI, 'Value');
    gui.config.grid = get(h.cb_grid_plot_GUI, 'Value');
    gui.config.Markers = get(h.cb_markers_GUI, 'Value');
    gui.config.MinMax = get(h.cb_MinMax_plot_GUI, 'Value');
    if ~strcmp(gui.config.MatlabRelease, '(R2014b)')
        gui.config.minorTicks = get(h.cb_tickColorBar_GUI, 'Value');
    else
        gui.config.minorTicks = 0;
    end
    if get(h.pm_autoColorbar_GUI, 'Value') == 3
        if isfield(gui, 'resultsPDF') == 1
            if gui.config.property == 1 && isfield(gui.resultsPDF, 'E')
                set(h.value_colorNum_GUI, 'String', num2str(gui.resultsPDF.E.M));
            elseif gui.config.property == 2 && isfield(gui.resultsPDF, 'H')
                set(h.value_colorNum_GUI, 'String', num2str(gui.resultsPDF.H.M));
            end
            set(h.cb_normMap_GUI, 'Visible', 'off');
            set(h.cb_normMap_GUI, 'Value', 0);
            set(h.cb_transMap_GUI, 'Visible', 'off');
            set(h.cb_transMap_GUI, 'Value', 0);
        else
            set(h.pm_autoColorbar_GUI, 'Value', 1);
        end
    else
        set(h.cb_normMap_GUI, 'Visible', 'on');
        set(h.cb_transMap_GUI, 'Visible', 'on');
    end
    gui.config.intervalScaleBar = str2num(get(h.value_colorNum_GUI, 'String'));
else
    gui.config.rawData = 1;
    gui.config.noNan = 1;
    gui.config.criterionBinMap_E = str2num(get(h.value_criterionE_GUI, 'string'));
    gui.config.criterionBinMap_H = str2num(get(h.value_criterionH_GUI, 'string'));
    if isfield(h, 'pm_binPhaseCount_GUI')
        gui.config.binPhaseCount = get(h.pm_binPhaseCount_GUI, 'Value') + 1;
    else
        gui.config.binPhaseCount = 2;
    end
    gui.config.legendBinMap = 0;
    gui.config.legendStr = {'Ni', 'SiC'}; % {'Softest phase', 'Hardest phase'}
    gui.config.legendMatch = {'Match', 'No match'};
end

if strcmp(get(h.binarization_GUI, 'String'), 'BINARIZATION')
    gridControls = [h.value_numXindents_GUI, h.value_numYindents_GUI, ...
        h.value_deltaXindents_GUI, h.value_deltaYindents_GUI, ...
        h.value_MinXCrop_GUI, h.value_MaxXCrop_GUI, h.value_MinYCrop_GUI, h.value_MaxYCrop_GUI, ...
        h.pm_pixData_GUI, h.cb_pixNaN_GUI, h.cb_interpMap_GUI, h.pm_interpMap_GUI, ...
        h.cb_smoothMap_GUI, h.pm_smoothMap_GUI, h.cb_errorMap_GUI, ...
        h.cb_plotSectMap_GUI, h.pb_diffEHmapCluster_GUI, h.cb_MinMax_plot_GUI, ...
        h.ThreeDplot_GUI, h.binarization_GUI, h.unitLength_GUI];
    if isfield(gui.data, 'coordinates')
        set(gridControls, 'Enable', 'off');
        set([h.cb_pixNaN_GUI, h.cb_interpMap_GUI, h.cb_smoothMap_GUI, ...
            h.cb_errorMap_GUI, h.cb_plotSectMap_GUI], 'Value', 0);
        set(h.pm_pixData_GUI, 'Value', 1);
        set(h.unitProp_GUI, 'Enable', 'off');
        gui.config.rawData = 1;
        gui.config.noNan = 0;
        gui.config.interpBool = 0;
        gui.config.smoothBool = 0;
        if gui.config.property == 3 && gui.config.phaseDensity
            set(h.cb_MinMax_plot_GUI, 'Enable', 'on');
        else
            set(h.cb_MinMax_plot_GUI, 'Value', 0);
            gui.config.MinMax = 0;
        end
        gui.config.plotSectMap = 0;
        if get(h.pm_set_file, 'Value') ~= 5
            set([h.value_numXindents_GUI, h.value_numYindents_GUI, ...
                h.value_deltaXindents_GUI, h.value_deltaYindents_GUI], 'Enable', 'on');
        end
    else
        set(gridControls, 'Enable', 'on');
        if ~isfield(gui.data, 'originalProperties')
            set(h.unitProp_GUI, 'Enable', 'on');
        end
    end
    if gui.config.property == 3 && gui.config.phaseDensity
        set(h.cb_plotSectMap_GUI, 'Enable', 'off');
    end
    if gui.config.property == 3 && gui.config.plotClusters == 4 && gui.config.mlView == 2
        set([h.cb_log_plot_GUI, h.cb_MinMax_plot_GUI], 'Enable', 'off');
    end
    if gui.config.property == 3 && gui.config.plotClusters == 4 && gui.config.mlView == 6
        set(h.cb_log_plot_GUI, 'Enable', 'off');
    end
    if gui.config.property == 3 && gui.config.plotClusters == 4 && ismember(gui.config.mlView, [7, 8])
        set([h.cb_log_plot_GUI, h.cb_MinMax_plot_GUI], 'Enable', 'off');
    end
    if gui.config.property == 10
        set(h.pm_autoColorbar_GUI, 'String', {'Auto colorbar'; 'Manual'});
        if get(h.pm_autoColorbar_GUI, 'Value') > 2
            set(h.pm_autoColorbar_GUI, 'Value', 1);
            gui.config.scaleAxis = 1;
        end
        set([h.ThreeDplot_GUI, h.binarization_GUI], 'Enable', 'off');
        set([h.saveXLS_GUI, h.pb_get_values_GUI], 'Enable', 'off', ...
            'TooltipString', 'KAMM arrays are available in gui.kamm.maps. Select an E/H map for spreadsheet export or point picking.');
    else
        set(h.pm_autoColorbar_GUI, 'String', {'Auto colorbar'; 'Manual'; 'Colorbar from PDF fit'});
        set([h.saveXLS_GUI, h.pb_get_values_GUI], 'Enable', 'on', 'TooltipString', '');
    end
end
guidata(gcf, gui);

end