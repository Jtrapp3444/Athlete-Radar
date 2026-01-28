%% EYBL: Radar Plots (4-Axis)
%
% Run: show
%
clear; clc; close all;
reset(groot);

%% LOAD
if ~isfile('base_data.mat'), run; end
load('base_data.mat', 'baseData');
load('allYears.mat', 'allYears');

% Get Team from current year
if isfield(allYears, 'y2025')
    Team = allYears.y2025.Team;
elseif isfield(allYears, 'y2024')
    Team = allYears.y2024.Team;
else
    flds = fieldnames(allYears);
    Team = allYears.(flds{end}).Team;
end

figPos = [50 50 700 500];  % Visible position and size
axisNames = {'Offensive', 'Playmaking', 'Defense', 'Rebounding'};

%% SUBJECTS (same across all folders)
% Top 5 by minutes
[~, mpSort] = sort(baseData.MP, 'descend');
top5_mp = mpSort(1:5);

% Top 5 by radar
[~, radarSort] = sort(baseData.Radar, 'descend');
top5_radar = radarSort(1:5);

% Specific archetypes
[~, offSort] = sort(baseData.Off, 'descend');
[~, defSort] = sort(baseData.Def, 'descend');
archetypes = [offSort(1), defSort(1), radarSort(1)];

%% LEAGUE AVERAGE
totalMP = sum(baseData.MP);
leagueAvg = [sum(baseData.Off.*baseData.MP)/totalMP, ...
             sum(baseData.Play.*baseData.MP)/totalMP, ...
             sum(baseData.Def.*baseData.MP)/totalMP, ...
             sum(baseData.Reb.*baseData.MP)/totalMP];

%% FIGURE 1: Top 5 by Minutes
figure('Position', figPos, 'Name', 'EYBL: Top 5 by Minutes');
draw_radar4(top5_mp, baseData, axisNames, 'EYBL: Top 5 by Minutes (4-Axis)', leagueAvg);

%% FIGURE 2: Top 5 by Radar
figure('Position', figPos, 'Name', 'EYBL: Top 5 by Radar');
draw_radar4(top5_radar, baseData, axisNames, 'EYBL: Top 5 by Radar (4-Axis)', leagueAvg);

%% FIGURE 3: Archetypes
figure('Position', figPos, 'Name', 'EYBL: Archetypes');
draw_radar4(archetypes, baseData, axisNames, 'EYBL: Archetypes (4-Axis)', leagueAvg);

%% FIGURE 4: Team Differences Scatter
% Radar percentiles scaled by actual team production
teams = unique(Team);
nTeams = length(teams);

tOff = zeros(nTeams, 1); tPlay = zeros(nTeams, 1);
tDef = zeros(nTeams, 1); tReb = zeros(nTeams, 1);
tRadar = zeros(nTeams, 1); tName = cell(nTeams, 1);
tN = zeros(nTeams, 1);
% Also track actual team totals
tPTS = zeros(nTeams, 1); tAST = zeros(nTeams, 1);
tDEF = zeros(nTeams, 1); tRBD = zeros(nTeams, 1);

% Load raw for actual stats
eyblFile = 'data/eybl_stats_2025.csv';
opts = detectImportOptions(eyblFile); opts.VariableNamingRule = 'preserve';
raw = readtable(eyblFile, opts);
G = raw.G; MP = raw.MP; keep = G >= 2 & MP >= 5; raw = raw(keep, :);

for t = 1:nTeams
    mask = strcmp(Team, teams{t});
    idx = find(mask);
    if length(idx) < 3, continue; end

    mp = baseData.MP(idx);
    totalMP = sum(mp);

    tName{t} = teams{t};
    % Radar percentiles (0-100)
    tOff(t) = sum(baseData.Off(idx) .* mp) / totalMP;
    tPlay(t) = sum(baseData.Play(idx) .* mp) / totalMP;
    tDef(t) = sum(baseData.Def(idx) .* mp) / totalMP;
    tReb(t) = sum(baseData.Reb(idx) .* mp) / totalMP;
    tRadar(t) = (tOff(t) + tPlay(t) + tDef(t) + tReb(t)) / 4;

    % Actual team per-game totals
    rawMask = strcmp(raw.Team, teams{t});
    if any(rawMask)
        % PTS = 2*FG + 3P + FT
        fg = raw.FG(rawMask);
        ft = raw.FT(rawMask);
        % Access 3P column safely
        if ismember('3P', raw.Properties.VariableNames)
            threep = raw{rawMask, '3P'};
        else
            threep = zeros(sum(rawMask), 1);
        end
        tPTS(t) = sum(2*fg + threep + ft);
        tAST(t) = sum(raw.AST(rawMask));
        tDEF(t) = sum(raw.STL(rawMask)) + sum(raw.BLK(rawMask));
        tRBD(t) = sum(raw.TRB(rawMask));
    end
    tN(t) = length(idx);
end

valid = tN >= 3 & tPTS > 0;
tName = tName(valid); tOff = tOff(valid); tPlay = tPlay(valid);
tDef = tDef(valid); tReb = tReb(valid); tRadar = tRadar(valid);
tPTS = tPTS(valid); tAST = tAST(valid); tDEF = tDEF(valid); tRBD = tRBD(valid);
nTeams = sum(valid);

fprintf('  Team scatter: %d teams\n', nTeams);

if nTeams < 3
    fprintf('  Not enough teams for scatter plot\n');
else
    % Scale radar by actual production: (radar/100) * actual
    sOff = (tOff/100) .* tPTS;
    sPlay = (tPlay/100) .* tAST;
    sDef = (tDef/100) .* tDEF;
    sReb = (tReb/100) .* tRBD;

    figure('Position', [50 50 900 700], 'Name', 'EYBL: Team Differences', 'Color', 'w');

    % Offset for labels (2% of range)
    offX1 = 0.02 * (max(sOff) - min(sOff) + 1);
    offX2 = 0.02 * (max(sPlay) - min(sPlay) + 1);
    offY1 = 0.02 * (max(sDef) - min(sDef) + 1);
    offY2 = 0.02 * (max(sReb) - min(sReb) + 1);

    % Offense vs Defense
    subplot(2,2,1);
    scatter(sOff, sDef, 70, tRadar, 'filled', 'MarkerEdgeColor', 'k', 'LineWidth', 0.5);
    colormap(gca, parula);
    xlabel('Off (Radar x PTS)', 'FontWeight', 'bold');
    ylabel('Def (Radar x STL+BLK)', 'FontWeight', 'bold');
    title('Scoring vs Defense', 'FontSize', 11);
    hold on;
    for i = 1:nTeams
        text(sOff(i)+offX1, sDef(i), tName{i}, 'FontSize', 6, 'Color', [0.3 0.3 0.3]);
    end
    grid on; box on;

    % Playmaking vs Rebounding
    subplot(2,2,2);
    scatter(sPlay, sReb, 70, tRadar, 'filled', 'MarkerEdgeColor', 'k', 'LineWidth', 0.5);
    colormap(gca, parula);
    xlabel('Play (Radar x AST)', 'FontWeight', 'bold');
    ylabel('Reb (Radar x TRB)', 'FontWeight', 'bold');
    title('Playmaking vs Rebounding', 'FontSize', 11);
    hold on;
    for i = 1:nTeams
        text(sPlay(i)+offX2, sReb(i), tName{i}, 'FontSize', 6, 'Color', [0.3 0.3 0.3]);
    end
    grid on; box on;

    % Offense vs Playmaking
    subplot(2,2,3);
    scatter(sOff, sPlay, 70, tRadar, 'filled', 'MarkerEdgeColor', 'k', 'LineWidth', 0.5);
    colormap(gca, parula);
    xlabel('Off (Radar x PTS)', 'FontWeight', 'bold');
    ylabel('Play (Radar x AST)', 'FontWeight', 'bold');
    title('Scoring vs Playmaking', 'FontSize', 11);
    hold on;
    for i = 1:nTeams
        text(sOff(i)+offX1, sPlay(i), tName{i}, 'FontSize', 6, 'Color', [0.3 0.3 0.3]);
    end
    grid on; box on;

    % Defense vs Rebounding
    subplot(2,2,4);
    scatter(sDef, sReb, 70, tRadar, 'filled', 'MarkerEdgeColor', 'k', 'LineWidth', 0.5);
    colormap(gca, parula); cb = colorbar; cb.Label.String = 'Radar';
    xlabel('Def (Radar x STL+BLK)', 'FontWeight', 'bold');
    ylabel('Reb (Radar x TRB)', 'FontWeight', 'bold');
    title('Defense vs Rebounding', 'FontSize', 11);
    hold on;
    for i = 1:nTeams
        text(sDef(i)+offY1, sReb(i), tName{i}, 'FontSize', 6, 'Color', [0.3 0.3 0.3]);
    end
    grid on; box on;

    sgtitle('NBA TEAMS: Quality x Volume', 'FontSize', 14, 'FontWeight', 'bold');
    drawnow;
end

fprintf('EYBL: 4 plots generated.\n');

%% FUNCTIONS
function draw_radar4(idx, data, axisNames, titleStr, leagueAvg)
    nAxes = 4;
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
        vals = [data.Off(i), data.Play(i), data.Def(i), data.Reb(i), data.Off(i)] / 100;
        vals = vals .^ 3;
        polarplot(pax, angles, vals, '-o', 'LineWidth', 2, 'Color', colors(k,:), ...
            'MarkerFaceColor', colors(k,:), 'DisplayName', clean_name(data.Player(i)));
    end

    pax.ThetaTick = rad2deg(angles(1:end-1));
    pax.ThetaTickLabel = axisNames;
    pax.RLim = [0 1];
    pax.FontSize = 9;
    title(pax, titleStr, 'FontSize', 11, 'FontWeight', 'bold');
    lgd = legend(pax, 'Location', 'eastoutside');
    lgd.FontSize = 8;
end

function pname = clean_name(p)
    pname = char(p);
    if contains(pname, '\'), pname = extractBefore(pname, '\'); end
    if length(pname) > 18, pname = pname(1:18); end
end
