%% SHOWCASE: Player Radars (5-Axis with Intangibles)
%
% Three figures:
% 1. BALANCED: 4-axis balance selection
% 2. INTANGIBLE BALANCED: 5-axis balance selection (Int in CV)
% 3. TOP INTANGIBLES: Ranked by Int × Radar
%
clear; clc; close all;
reset(groot);

%% LOAD DATA
if ~isfile('adaptive_data.mat')
    error('Run adaptive/run.m first');
end
load('adaptive_data.mat', 'adaptiveData');

% Load showcase players from base
if ~isfile('../base/showcase_players.mat')
    error('Run base/showcase_player.m first to save player list');
end
load('../base/showcase_players.mat', 'showcasePlayers');

% Use SAME data source as base/showcase_player.m (allYears)
if isfile('../radar_all_years_v2.mat')
    load('../radar_all_years_v2.mat', 'allYears');
elseif isfile('../radar_all_years.mat')
    load('../radar_all_years.mat', 'allYears');
else
    error('Need radar_all_years.mat - same as base/showcase_player.m');
end
hasHistory = true;

% Use SAME year selection as base/showcase_player.m
if isfield(allYears, 'y2025')
    baseYear = 'y2025';
elseif isfield(allYears, 'current')
    baseYear = 'current';
else
    baseYear = 'y2024';
end
yr = allYears.(baseYear);

% Extract 4-axis from allYears (SAME as base/showcase_player.m)
n = length(yr.Player);
Off = yr.Off;
Play = yr.Play;
Def = yr.Def;
Reb = yr.Reb;
MP = yr.MP;
Player = yr.Player;

% Add Int from adaptiveData via exact name matching
Int = 50 * ones(n, 1);  % Default neutral for unmatched
intMatched = 0;
for i = 1:n
    pName = lower(char(Player(i)));
    if contains(pName, '\'), pName = extractBefore(pName, '\'); end
    pName = strtrim(pName);

    for j = 1:length(adaptiveData.Player)
        aName = lower(char(adaptiveData.Player(j)));
        if contains(aName, '\'), aName = extractBefore(aName, '\'); end
        aName = strtrim(aName);
        if strcmp(pName, aName)
            Int(i) = adaptiveData.Int(j);
            intMatched = intMatched + 1;
            break;
        end
    end
end

% Radar scores
Radar4 = (Off + Play + Def + Reb) / 4;
Radar5 = (Off + Play + Def + Reb + Int) / 5;

%% NEW SCORING FORMULAS
% BalancedScore = Radar × (1 - CV)  -- rewards good AND consistent
% SpecialistScore = (max - mean_others) × CV  -- rewards spike AND variance

% Compute CV (coefficient of variation) for 4-axis (exclude Int)
CV4 = zeros(n, 1);
for i = 1:n
    axes4 = [Off(i), Play(i), Def(i), Reb(i)];
    CV4(i) = std(axes4) / max(mean(axes4), 1);
end
% Normalize CV to 0-1 (typical CV range ~0 to 0.5, cap at 0.6)
CV4_norm = min(CV4 / 0.6, 1);

% BalancedScore: high Radar × low variance
BalancedScore4 = (Radar4 / 100) .* (1 - CV4_norm);

% SpecialistScore: (max axis - mean of other 3) × variance
SpecialistScore4 = zeros(n, 1);
for i = 1:n
    axes4 = [Off(i), Play(i), Def(i), Reb(i)];
    [maxVal, ~] = max(axes4);
    othersMean = (sum(axes4) - maxVal) / 3;
    spike = maxVal - othersMean;
    SpecialistScore4(i) = spike * CV4_norm(i);
end

% 5-axis versions (include Int in CV calculation)
CV5 = zeros(n, 1);
for i = 1:n
    axes5 = [Off(i), Play(i), Def(i), Reb(i), Int(i)];
    CV5(i) = std(axes5) / max(mean(axes5), 1);
end
CV5_norm = min(CV5 / 0.6, 1);

BalancedScore5 = (Radar5 / 100) .* (1 - CV5_norm);

% For specialist, still use 4 physical axes (not Int) for spike detection
SpecialistScore5 = zeros(n, 1);
for i = 1:n
    axes4 = [Off(i), Play(i), Def(i), Reb(i)];
    [maxVal, ~] = max(axes4);
    othersMean = (sum(axes4) - maxVal) / 3;
    spike = maxVal - othersMean;
    SpecialistScore5(i) = spike * CV5_norm(i);
end

%% FIND EXACT BASE PLAYERS (robust name matching)
baseIdx = zeros(6, 1);

for k = 1:6
    targetRaw = char(showcasePlayers{k});

    % Clean target name
    targetName = targetRaw;
    if contains(targetName, '\')
        targetName = extractBefore(targetName, '\');
    end
    targetName = strtrim(targetName);

    % fprintf('Looking for [%d]: "%s"\n', k, targetName);  % Uncomment for debug

    % Build list of clean adaptive player names
    for i = 1:n
        pRaw = char(Player(i));
        pName = pRaw;
        if contains(pName, '\')
            pName = extractBefore(pName, '\');
        end
        pName = strtrim(pName);

        % Method 1: Exact match (case insensitive)
        if strcmpi(pName, targetName)
            baseIdx(k) = i;
            break;
        end
    end

    % Method 2: Prefix match (first 10 chars)
    if baseIdx(k) == 0
        prefix = lower(targetName);
        if length(prefix) > 10, prefix = prefix(1:10); end

        for i = 1:n
            pRaw = char(Player(i));
            pName = pRaw;
            if contains(pName, '\')
                pName = extractBefore(pName, '\');
            end
            pName = strtrim(lower(pName));

            if startsWith(pName, prefix)
                baseIdx(k) = i;
                break;
            end
        end
    end

    % Method 3: Contains both first and last name
    if baseIdx(k) == 0
        parts = strsplit(targetName, ' ');
        if length(parts) >= 2
            firstName = lower(parts{1});
            lastName = lower(parts{end});

            for i = 1:n
                pName = lower(char(Player(i)));
                if contains(pName, firstName) && contains(pName, lastName)
                    baseIdx(k) = i;
                    break;
                end
            end
        end
    end

end

%% COUNT AXES ABOVE AVERAGE (50) for specialist filter
% Specialists must have 2+ axes above league average to be "competent"
axesAbove50 = zeros(n, 1);
for i = 1:n
    axesAbove50(i) = sum([Off(i), Play(i), Def(i), Reb(i)] > 50);
end

%% SELECT PLAYERS: 5-AXIS (Int included in CV)
% Balanced: rotation players with HIGH BalancedScore (good AND consistent)
balCandidates5 = find(MP >= 20);
[~, balSort5] = sort(BalancedScore5(balCandidates5), 'descend');
balanced5 = balCandidates5(balSort5(1:min(3, length(balSort5))));

% Specialists: HIGH SpecialistScore + at least 2 axes above 50
specCandidates5 = find(MP >= 20 & axesAbove50 >= 2);
specCandidates5 = setdiff(specCandidates5, balanced5);
[~, specSort5] = sort(SpecialistScore5(specCandidates5), 'descend');
specialists5 = specCandidates5(specSort5(1:min(3, length(specSort5))));

idx5 = [balanced5(1), balanced5(2), balanced5(3), specialists5(1), specialists5(2), specialists5(3)];

%% SELECT PLAYERS: 4-AXIS (Int NOT in CV, for base comparison)
balCandidates4 = find(MP >= 20);
[~, balSort4] = sort(BalancedScore4(balCandidates4), 'descend');
balanced4 = balCandidates4(balSort4(1:min(3, length(balSort4))));

% Specialists: HIGH SpecialistScore + at least 2 axes above 50
specCandidates4 = find(MP >= 20 & axesAbove50 >= 2);
specCandidates4 = setdiff(specCandidates4, balanced4);
[~, specSort4] = sort(SpecialistScore4(specCandidates4), 'descend');
specialists4 = specCandidates4(specSort4(1:min(3, length(specSort4))));

idx4 = [balanced4(1), balanced4(2), balanced4(3), specialists4(1), specialists4(2), specialists4(3)];

%% PRINT SELECTED PLAYERS
fprintf('\nBALANCED (high Radar × low CV):\n');
for k = 1:3
    i = idx4(k);
    fprintf('  %s: R=%.0f, CV=%.2f\n', clean_name(Player(i)), Radar4(i), CV4_norm(i));
end
fprintf('\nSPECIALISTS (spike × CV, 2+ axes > 50):\n');
axNames = {'Off','Play','Def','Reb'};
for k = 4:6
    i = idx4(k);
    axes4 = [Off(i), Play(i), Def(i), Reb(i)];
    [maxVal, maxIdx] = max(axes4);
    fprintf('  %s: peak %s=%.0f, %d/4 above avg\n', clean_name(Player(i)), axNames{maxIdx}, maxVal, axesAbove50(i));
end

% baseIdx already contains matched players from base/showcase_players.mat

%% COMMON SETUP
axisNames = {'Off', 'Play', 'Def', 'Reb', 'Int'};
nAxes = 5;
angles = linspace(0, 2*pi, nAxes + 1);

totalMP = sum(MP);
leagueAvg = [sum(Off.*MP)/totalMP, sum(Play.*MP)/totalMP, ...
             sum(Def.*MP)/totalMP, sum(Reb.*MP)/totalMP, sum(Int.*MP)/totalMP];
avgVals = [leagueAvg, leagueAvg(1)] / 100;
avgVals = avgVals .^ 3;

% Colors: green shades for balanced, red/orange shades for specialists (same as base)
colors = {[0.15 0.55 0.15], [0.2 0.65 0.2], [0.3 0.75 0.3], ...
          [0.85 0.35 0.1], [0.9 0.25 0.1], [0.95 0.15 0.1]};

w = 0.26; h = 0.34;
% CRITICAL: Use ... to create 1x6 row vector, NOT 2x3 matrix!
% MATLAB linear indexing is column-major, so 2x3 would give wrong order.
positions = {[0.06, 0.55, w, h], [0.38, 0.55, w, h], [0.70, 0.55, w, h], ...
             [0.06, 0.10, w, h], [0.38, 0.10, w, h], [0.70, 0.10, w, h]};

% Determine available years (same logic as base - already set baseYear above)
if strcmp(baseYear, 'y2025')
    histYears = {'y2025', 'y2024', 'y2023'};
    titleYears = '24/25  --23/24  -.22/23';
elseif strcmp(baseYear, 'current')
    histYears = {'current', 'y2024', 'y2023'};
    titleYears = '24/25  --23/24  -.22/23';
else
    histYears = {'y2024', 'y2023', 'y2022'};
    titleYears = '23/24  --22/23  -.21/22';
end
histStyles = {'-', '--', '-.'};
histWidths = [2.5, 2.0, 1.5];
histFade = [1.0, 0.60, 0.40];

%% FIGURE 1: BALANCED
figure('Position', [50 50 900 600], 'Name', 'Adaptive Fig1: Balanced', 'Color', 'w');

for p = 1:6
    pax = polaraxes('Position', positions{p});
    hold(pax, 'on');

    % League average
    polarplot(pax, angles, avgVals, ':', 'LineWidth', 1.5, 'Color', [0.6 0.6 0.6]);

    i = baseIdx(p);
    if i == 0
        % Player not found - show empty with label
        pax.ThetaTick = rad2deg(angles(1:end-1));
        pax.ThetaTickLabel = axisNames;
        pax.RLim = [0 1];
        pax.FontSize = 9;
        title(pax, sprintf('NOT FOUND: %s', clean_name(showcasePlayers{p})), ...
            'FontSize', 9, 'FontWeight', 'bold', 'Color', [0.5 0.5 0.5]);
        continue;
    end

    baseColor = colors{p};

    % Current year (solid)
    vals = [Off(i), Play(i), Def(i), Reb(i), Int(i), Off(i)] / 100;
    vals = vals .^ 3;
    polarplot(pax, angles, vals, '-', 'LineWidth', 2.5, 'Color', baseColor);

    % Prior years from history (use first+last name matching)
    if hasHistory
        playerName = lower(char(Player(i)));
        if contains(playerName, '\'), playerName = extractBefore(playerName, '\'); end
        playerName = strtrim(playerName);
        nameParts = strsplit(playerName, ' ');
        if length(nameParts) >= 2
            firstName = nameParts{1};
            lastName = nameParts{end};
        else
            firstName = playerName;
            lastName = playerName;
        end

        for yIdx = 2:length(histYears)
            yStr = histYears{yIdx};
            if ~isfield(allYears, yStr), continue; end
            yr = allYears.(yStr);

            for j = 1:length(yr.Player)
                yrPlayer = lower(char(yr.Player(j)));
                if contains(yrPlayer, '\'), yrPlayer = extractBefore(yrPlayer, '\'); end
                if contains(yrPlayer, firstName) && contains(yrPlayer, lastName)
                    intVal = 50;  % No Int data for prior years
                    hvals = [yr.Off(j), yr.Play(j), yr.Def(j), yr.Reb(j), intVal, yr.Off(j)] / 100;
                    hvals = hvals .^ 3;
                    fadedColor = baseColor * histFade(yIdx) + (1 - histFade(yIdx)) * [1 1 1];
                    polarplot(pax, angles, hvals, histStyles{yIdx}, ...
                        'LineWidth', histWidths(yIdx), 'Color', fadedColor);
                    break;
                end
            end
        end
    end

    pax.ThetaTick = rad2deg(angles(1:end-1));
    pax.ThetaTickLabel = axisNames;
    pax.RLim = [0 1];
    pax.RTick = [];
    pax.FontSize = 10;
    pax.FontWeight = 'bold';
    pax.GridAlpha = 0.3;
    pax.GridColor = [0.4 0.4 0.4];
    title(pax, clean_name(Player(i)), 'FontSize', 11, 'FontWeight', 'bold');
end

annotation('textbox', [0.3, 0.95, 0.4, 0.05], 'String', 'BALANCED', ...
    'FontSize', 14, 'FontWeight', 'bold', 'EdgeColor', 'none', 'HorizontalAlignment', 'center');

%% FIGURE 2: INTANGIBLE BALANCED
figure('Position', [50 50 900 600], 'Name', 'Adaptive Fig2: Intangible Balanced', 'Color', 'w');

for p = 1:6
    pax = polaraxes('Position', positions{p});
    hold(pax, 'on');

    polarplot(pax, angles, avgVals, ':', 'LineWidth', 1.5, 'Color', [0.6 0.6 0.6]);

    i = idx5(p);
    baseColor = colors{p};

    % Current year
    vals = [Off(i), Play(i), Def(i), Reb(i), Int(i), Off(i)] / 100;
    vals = vals .^ 3;
    polarplot(pax, angles, vals, '-', 'LineWidth', 2.5, 'Color', baseColor);

    % Prior years (first+last name matching)
    if hasHistory
        playerName = lower(char(Player(i)));
        if contains(playerName, '\'), playerName = extractBefore(playerName, '\'); end
        playerName = strtrim(playerName);
        nameParts = strsplit(playerName, ' ');
        if length(nameParts) >= 2
            firstName = nameParts{1};
            lastName = nameParts{end};
        else
            firstName = playerName;
            lastName = playerName;
        end

        for yIdx = 2:length(histYears)
            yStr = histYears{yIdx};
            if ~isfield(allYears, yStr), continue; end
            yr = allYears.(yStr);

            for j = 1:length(yr.Player)
                yrPlayer = lower(char(yr.Player(j)));
                if contains(yrPlayer, '\'), yrPlayer = extractBefore(yrPlayer, '\'); end
                if contains(yrPlayer, firstName) && contains(yrPlayer, lastName)
                    hvals = [yr.Off(j), yr.Play(j), yr.Def(j), yr.Reb(j), 50, yr.Off(j)] / 100;
                    hvals = hvals .^ 3;
                    fadedColor = baseColor * histFade(yIdx) + (1 - histFade(yIdx)) * [1 1 1];
                    polarplot(pax, angles, hvals, histStyles{yIdx}, ...
                        'LineWidth', histWidths(yIdx), 'Color', fadedColor);
                    break;
                end
            end
        end
    end

    pax.ThetaTick = rad2deg(angles(1:end-1));
    pax.ThetaTickLabel = axisNames;
    pax.RLim = [0 1];
    pax.RTick = [];
    pax.FontSize = 10;
    pax.FontWeight = 'bold';
    pax.GridAlpha = 0.3;
    pax.GridColor = [0.4 0.4 0.4];
    title(pax, clean_name(Player(i)), 'FontSize', 11, 'FontWeight', 'bold');
end

annotation('textbox', [0.3, 0.95, 0.4, 0.05], 'String', 'INTANGIBLE BALANCED', ...
    'FontSize', 14, 'FontWeight', 'bold', 'EdgeColor', 'none', 'HorizontalAlignment', 'center');

%% FIGURE 3: TOP INTANGIBLES
% Ranking: Int × (Off + Play + Def + Reb) / 4
IntTimesRadar = (Int / 100) .* (Radar4 / 100);  % Both normalized 0-1
[~, intRadarSort] = sort(IntTimesRadar, 'descend');
top6_intRadar = intRadarSort(1:6);

fprintf('\nTOP INTANGIBLES × RADAR:\n');
for k = 1:6
    i = top6_intRadar(k);
    fprintf('  %s: Int=%.0f, R4=%.0f, score=%.3f\n', clean_name(Player(i)), Int(i), Radar4(i), IntTimesRadar(i));
end

figure('Position', [50 50 900 600], 'Name', 'Adaptive Fig3: Top Intangibles', 'Color', 'w');

% Purple gradient for intangibles-focused players
intColors = {[0.4 0.2 0.6], [0.5 0.3 0.7], [0.6 0.4 0.8], ...
             [0.5 0.3 0.7], [0.4 0.2 0.6], [0.3 0.1 0.5]};

for p = 1:6
    pax = polaraxes('Position', positions{p});
    hold(pax, 'on');

    % League average
    polarplot(pax, angles, avgVals, ':', 'LineWidth', 1.5, 'Color', [0.6 0.6 0.6]);

    i = top6_intRadar(p);
    baseColor = intColors{p};

    % Current year
    vals = [Off(i), Play(i), Def(i), Reb(i), Int(i), Off(i)] / 100;
    vals = vals .^ 3;
    polarplot(pax, angles, vals, '-', 'LineWidth', 2.5, 'Color', baseColor);

    % Prior years
    if hasHistory
        playerName = lower(char(Player(i)));
        if contains(playerName, '\'), playerName = extractBefore(playerName, '\'); end
        playerName = strtrim(playerName);
        nameParts = strsplit(playerName, ' ');
        if length(nameParts) >= 2
            firstName = nameParts{1};
            lastName = nameParts{end};
        else
            firstName = playerName;
            lastName = playerName;
        end

        for yIdx = 2:length(histYears)
            yStr = histYears{yIdx};
            if ~isfield(allYears, yStr), continue; end
            yr = allYears.(yStr);

            for j = 1:length(yr.Player)
                yrPlayer = lower(char(yr.Player(j)));
                if contains(yrPlayer, '\'), yrPlayer = extractBefore(yrPlayer, '\'); end
                if contains(yrPlayer, firstName) && contains(yrPlayer, lastName)
                    hvals = [yr.Off(j), yr.Play(j), yr.Def(j), yr.Reb(j), 50, yr.Off(j)] / 100;
                    hvals = hvals .^ 3;
                    fadedColor = baseColor * histFade(yIdx) + (1 - histFade(yIdx)) * [1 1 1];
                    polarplot(pax, angles, hvals, histStyles{yIdx}, ...
                        'LineWidth', histWidths(yIdx), 'Color', fadedColor);
                    break;
                end
            end
        end
    end

    pax.ThetaTick = rad2deg(angles(1:end-1));
    pax.ThetaTickLabel = axisNames;
    pax.RLim = [0 1];
    pax.RTick = [];
    pax.FontSize = 10;
    pax.FontWeight = 'bold';
    pax.GridAlpha = 0.3;
    pax.GridColor = [0.4 0.4 0.4];
    title(pax, sprintf('%s (Int=%.0f)', clean_name(Player(i)), Int(i)), 'FontSize', 10, 'FontWeight', 'bold');
end

annotation('textbox', [0.3, 0.95, 0.4, 0.05], 'String', 'TOP INTANGIBLES', ...
    'FontSize', 14, 'FontWeight', 'bold', 'EdgeColor', 'none', 'HorizontalAlignment', 'center');

fprintf('\n  3 adaptive figures generated.\n');

%% FUNCTION
function pname = clean_name(p)
    pname = char(p);
    if contains(pname, '\'), pname = extractBefore(pname, '\'); end
    if length(pname) > 16, pname = pname(1:16); end
end
