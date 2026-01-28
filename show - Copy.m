%% ADAPTIVE: Radar Plots (5-Axis with Intangibles)
%
% Run: show
%
clear; clc; close all;
reset(groot);

%% LOAD
if ~isfile('adaptive_data.mat'), run; end
load('adaptive_data.mat', 'adaptiveData');

figPos = [50 50 700 500];  % Visible position and size
axisNames = {'Offensive', 'Playmaking', 'Defense', 'Rebounding', 'Intangibles'};

%% SUBJECTS (same as base)
[~, mpSort] = sort(adaptiveData.MP, 'descend');
top5_mp = mpSort(1:5);

[~, radarSort] = sort(adaptiveData.RadarAdaptive, 'descend');
top5_radar = radarSort(1:5);

% High intangibles players
highInt = find(adaptiveData.Weight >= 0.5 & adaptiveData.Int > 60);
[~, s] = sort(adaptiveData.MP(highInt), 'descend');
top5_int = highInt(s(1:min(5, length(s))));

%% LEAGUE AVERAGE
totalMP = sum(adaptiveData.MP);
leagueAvg = [sum(adaptiveData.Off.*adaptiveData.MP)/totalMP, ...
             sum(adaptiveData.Play.*adaptiveData.MP)/totalMP, ...
             sum(adaptiveData.Def.*adaptiveData.MP)/totalMP, ...
             sum(adaptiveData.Reb.*adaptiveData.MP)/totalMP, ...
             sum(adaptiveData.Int.*adaptiveData.MP)/totalMP];

%% FIGURE 1: Top 5 by Minutes
figure('Position', figPos, 'Name', 'Adaptive: Top 5 by Minutes');
draw_radar5(top5_mp, adaptiveData, axisNames, 'ADAPTIVE: Top 5 by Minutes (5-Axis)', leagueAvg);

%% FIGURE 2: Top 5 by Adaptive Radar
figure('Position', figPos, 'Name', 'Adaptive: Top 5 by Radar');
draw_radar5(top5_radar, adaptiveData, axisNames, 'ADAPTIVE: Top 5 by Radar (5-Axis)', leagueAvg);

%% FIGURE 3: High Intangibles Players
if ~isempty(top5_int)
    figure('Position', figPos, 'Name', 'Adaptive: High Intangibles');
    draw_radar5(top5_int, adaptiveData, axisNames, 'ADAPTIVE: High Intangibles (5-Axis)', leagueAvg);
end

%% FIGURE 4: Weight Distribution
figure('Position', figPos, 'Name', 'Adaptive: Weight Distribution');
histogram(adaptiveData.Weight, 20, 'FaceColor', [0.4 0.6 0.8]);
xlabel('Intangibles Weight');
ylabel('Players');
title('ADAPTIVE: How Much Does Intangibles Matter?');
xline(0.25, '--r', 'Pure Base', 'LineWidth', 1.5);
xline(0.75, '--g', 'High Int', 'LineWidth', 1.5);
grid on;

fprintf('ADAPTIVE: 4 radar plots generated.\n');

%% FUNCTIONS
function draw_radar5(idx, data, axisNames, titleStr, leagueAvg)
    nAxes = 5;
    angles = linspace(0, 2*pi, nAxes + 1);
    colors = lines(length(idx));

    pax = polaraxes('Position', [0.05 0.1 0.65 0.8]);
    hold(pax, 'on');

    avgVals = [leagueAvg, leagueAvg(1)] / 100;
    avgVals = avgVals .^ 3;
    polarplot(pax, angles, avgVals, ':', 'LineWidth', 2, 'Color', [0.4 0.4 0.4], ...
        'DisplayName', 'League Avg');

    for k = 1:length(idx)
        i = idx(k);
        vals = [data.Off(i), data.Play(i), data.Def(i), data.Reb(i), data.Int(i), data.Off(i)] / 100;
        vals = vals .^ 3;
        label = sprintf('%s (w=%.1f)', clean_name(data.Player(i)), data.Weight(i));
        polarplot(pax, angles, vals, '-o', 'LineWidth', 2, 'Color', colors(k,:), ...
            'MarkerFaceColor', colors(k,:), 'DisplayName', label);
    end

    pax.ThetaTick = rad2deg(angles(1:end-1));
    pax.ThetaTickLabel = axisNames;
    pax.RLim = [0 1];
    pax.FontSize = 9;
    title(pax, titleStr, 'FontSize', 11, 'FontWeight', 'bold');
    lgd = legend(pax, 'Location', 'eastoutside');
    lgd.FontSize = 7;
end

function draw_simple4(idx, data, leagueAvg)
    nAxes = 4;
    angles = linspace(0, 2*pi, nAxes + 1);

    i = idx;
    vals = [data.Off(i), data.Play(i), data.Def(i), data.Reb(i), data.Off(i)] / 100;
    vals = vals .^ 3;

    avgVals = [leagueAvg, leagueAvg(1)] / 100;
    avgVals = avgVals .^ 3;

    pax = polaraxes;
    hold(pax, 'on');
    polarplot(pax, angles, avgVals, ':', 'LineWidth', 1.5, 'Color', [0.5 0.5 0.5]);
    polarplot(pax, angles, vals, '-o', 'LineWidth', 2, 'Color', [0.2 0.4 0.8], ...
        'MarkerFaceColor', [0.2 0.4 0.8]);
    pax.ThetaTick = rad2deg(angles(1:end-1));
    pax.ThetaTickLabel = {'Off', 'Play', 'Def', 'Reb'};
    pax.RLim = [0 1];
end

function draw_simple5(idx, data, leagueAvg)
    nAxes = 5;
    angles = linspace(0, 2*pi, nAxes + 1);

    i = idx;
    vals = [data.Off(i), data.Play(i), data.Def(i), data.Reb(i), data.Int(i), data.Off(i)] / 100;
    vals = vals .^ 3;

    avgVals = [leagueAvg, leagueAvg(1)] / 100;
    avgVals = avgVals .^ 3;

    pax = polaraxes;
    hold(pax, 'on');
    polarplot(pax, angles, avgVals, ':', 'LineWidth', 1.5, 'Color', [0.5 0.5 0.5]);
    polarplot(pax, angles, vals, '-o', 'LineWidth', 2, 'Color', [0.2 0.6 0.4], ...
        'MarkerFaceColor', [0.2 0.6 0.4]);
    pax.ThetaTick = rad2deg(angles(1:end-1));
    pax.ThetaTickLabel = {'Off', 'Play', 'Def', 'Reb', 'Int'};
    pax.RLim = [0 1];
end

function pname = clean_name(p)
    pname = char(p);
    if contains(pname, '\'), pname = extractBefore(pname, '\'); end
    if length(pname) > 15, pname = pname(1:15); end
end
