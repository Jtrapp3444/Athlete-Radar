%% JAQUEZ DEBUG DUMP: Full Pipeline with Checkpoints
%
% Outputs EVERYTHING for replication testing
%
clear; clc; close all;

fprintf('═══════════════════════════════════════════════════════════════════════\n');
fprintf('  JAQUEZ DEBUG DUMP - Full Pipeline Checkpoints\n');
fprintf('═══════════════════════════════════════════════════════════════════════\n\n');

%% CHECKPOINT 1: Find Available Data Files
fprintf('CHECKPOINT 1: DATA FILES\n');
fprintf('─────────────────────────────────────────────────────────────────────\n');

dataFolder = '.';
availableYears = [];
for yr = 2010:2025
    fname = fullfile(dataFolder, sprintf('nba_stats_%d_regular.csv', yr));
    if isfile(fname)
        availableYears(end+1) = yr;
        fprintf('  Found: nba_stats_%d_regular.csv\n', yr);
    end
end

currentFile = fullfile(dataFolder, '25-26 NBA Stats - Sheet1.csv');
if isfile(currentFile)
    availableYears(end+1) = 2025;
    fprintf('  Found: 25-26 NBA Stats - Sheet1.csv (current)\n');
end
availableYears = unique(sort(availableYears));
fprintf('  Total years: %d\n\n', length(availableYears));

%% CHECKPOINT 2: Load and Process Each Year
fprintf('CHECKPOINT 2: LOAD ALL YEARS\n');
fprintf('─────────────────────────────────────────────────────────────────────\n');

allPlayers = table();

for y = 1:length(availableYears)
    yr = availableYears(y);

    if yr == 2025
        fname = fullfile(dataFolder, '25-26 NBA Stats - Sheet1.csv');
    else
        fname = fullfile(dataFolder, sprintf('nba_stats_%d_regular.csv', yr));
    end

    if ~isfile(fname), continue; end

    opts = detectImportOptions(fname);
    opts.VariableNamingRule = 'preserve';
    nba = readtable(fname, opts);

    % Filter
    G = nba.G; MP = nba.MP;
    if yr == 2025
        keep = G >= 5 & MP >= 10;
    else
        keep = G >= 20 & MP >= 10;
    end
    nba = nba(keep, :);

    if height(nba) < 10, continue; end

    % Compute axes
    G = nba.G;
    FGA = nba.FGA ./ G;
    FTA = nba.FTA ./ G;
    AST = nba.AST ./ G;
    TOV = nba.TOV ./ G;
    STL = nba.STL ./ G;
    BLK = nba.BLK ./ G;
    DRB = nba.DRB ./ G;

    raw_Off = FGA + 0.44 * FTA;
    raw_Play = AST - 0.5 * TOV;
    raw_Def = STL + BLK;
    raw_Reb = DRB;

    Off = ecdf_transform(raw_Off) * 100;
    Play = ecdf_transform(raw_Play) * 100;
    Def = ecdf_transform(raw_Def) * 100;
    Reb = ecdf_transform(raw_Reb) * 100;
    Radar = (Off + Play + Def + Reb) / 4;

    yrTable = table();
    yrTable.Player = nba.Player;
    yrTable.Year = repmat(yr, height(nba), 1);
    yrTable.MP = nba.MP;
    yrTable.Off = Off;
    yrTable.Play = Play;
    yrTable.Def = Def;
    yrTable.Reb = Reb;
    yrTable.Radar = Radar;

    allPlayers = [allPlayers; yrTable];

    fprintf('  %d: %3d players, Radar range [%.1f, %.1f]\n', yr, height(nba), min(Radar), max(Radar));
end

fprintf('  TOTAL: %d player-seasons\n\n', height(allPlayers));

%% CHECKPOINT 3: Find Jaquez
fprintf('CHECKPOINT 3: FIND JAQUEZ\n');
fprintf('─────────────────────────────────────────────────────────────────────\n');

jaquezMask = contains(lower(allPlayers.Player), 'jaquez');
jaquezData = allPlayers(jaquezMask, :);

fprintf('  Search term: "jaquez" (lowercase)\n');
fprintf('  Rows found: %d\n\n', height(jaquezData));

if height(jaquezData) > 0
    [~, sortIdx] = sort(jaquezData.Year);
    jaquezData = jaquezData(sortIdx, :);

    fprintf('  JAQUEZ DATA:\n');
    fprintf('  %-6s  %-5s  %-5s  %-5s  %-5s  %-5s  %-5s\n', 'Year', 'MP', 'Off', 'Play', 'Def', 'Reb', 'Radar');
    for i = 1:height(jaquezData)
        fprintf('  %-6d  %-5.1f  %-5.1f  %-5.1f  %-5.1f  %-5.1f  %-5.1f\n', ...
            jaquezData.Year(i), jaquezData.MP(i), jaquezData.Off(i), ...
            jaquezData.Play(i), jaquezData.Def(i), jaquezData.Reb(i), jaquezData.Radar(i));
    end
    fprintf('\n');

    % Year-over-year changes
    if height(jaquezData) >= 2
        fprintf('  YEAR-OVER-YEAR CHANGES:\n');
        for i = 2:height(jaquezData)
            delta = jaquezData.Radar(i) - jaquezData.Radar(i-1);
            fprintf('    Yr%d -> Yr%d: %+.1f Radar\n', i-1, i, delta);
        end
        fprintf('\n');
    end
else
    fprintf('  WARNING: Jaquez not found!\n\n');
end

%% CHECKPOINT 4: Calculate Years in League
fprintf('CHECKPOINT 4: YEARS IN LEAGUE\n');
fprintf('─────────────────────────────────────────────────────────────────────\n');

uniquePlayers = unique(allPlayers.Player);
allPlayers.YearsInLeague = zeros(height(allPlayers), 1);

for p = 1:length(uniquePlayers)
    playerName = uniquePlayers{p};
    mask = strcmp(allPlayers.Player, playerName);
    playerYears = allPlayers.Year(mask);
    firstYear = min(playerYears);
    allPlayers.YearsInLeague(mask) = allPlayers.Year(mask) - firstYear + 1;
end

fprintf('  Total unique players: %d\n', length(uniquePlayers));
fprintf('  YearsInLeague distribution:\n');
for y = 1:10
    n = sum(allPlayers.YearsInLeague == y);
    if n > 0
        fprintf('    Year %d: %d player-seasons\n', y, n);
    end
end
fprintf('\n');

%% CHECKPOINT 5: Benchmark (Year 5 Rotation Players)
fprintf('CHECKPOINT 5: BENCHMARK (Yr5, 20+ MPG)\n');
fprintf('─────────────────────────────────────────────────────────────────────\n');

yr5Mask = allPlayers.YearsInLeague == 5 & allPlayers.MP >= 20;
benchmarkData = allPlayers(yr5Mask, :);

fprintf('  Filter: YearsInLeague == 5 AND MP >= 20\n');
fprintf('  n = %d players\n\n', sum(yr5Mask));

if sum(yr5Mask) > 0
    benchmarkAvg = [mean(benchmarkData.Off), mean(benchmarkData.Play), ...
                    mean(benchmarkData.Def), mean(benchmarkData.Reb)];
    fprintf('  BENCHMARK AVERAGES:\n');
    fprintf('    Off:   %.1f\n', benchmarkAvg(1));
    fprintf('    Play:  %.1f\n', benchmarkAvg(2));
    fprintf('    Def:   %.1f\n', benchmarkAvg(3));
    fprintf('    Reb:   %.1f\n', benchmarkAvg(4));
    fprintf('    Radar: %.1f\n\n', mean(benchmarkData.Radar));
end

%% CHECKPOINT 6: Find Avdija
fprintf('CHECKPOINT 6: FIND AVDIJA\n');
fprintf('─────────────────────────────────────────────────────────────────────\n');

avdijaMask = contains(lower(allPlayers.Player), 'avdija');
avdijaData = allPlayers(avdijaMask, :);

fprintf('  Search term: "avdija" (lowercase)\n');
fprintf('  Rows found: %d\n\n', height(avdijaData));

if height(avdijaData) > 0
    [~, sortIdx] = sort(avdijaData.Year);
    avdijaData = avdijaData(sortIdx, :);

    fprintf('  AVDIJA DATA:\n');
    fprintf('  %-6s  %-5s  %-5s  %-5s  %-5s  %-5s  %-5s\n', 'Year', 'MP', 'Off', 'Play', 'Def', 'Reb', 'Radar');
    for i = 1:height(avdijaData)
        fprintf('  %-6d  %-5.1f  %-5.1f  %-5.1f  %-5.1f  %-5.1f  %-5.1f\n', ...
            avdijaData.Year(i), avdijaData.MP(i), avdijaData.Off(i), ...
            avdijaData.Play(i), avdijaData.Def(i), avdijaData.Reb(i), avdijaData.Radar(i));
    end
    fprintf('\n');
end

%% CHECKPOINT 7: Model Fit (Current Year)
fprintf('CHECKPOINT 7: MODEL FIT (Current Year)\n');
fprintf('─────────────────────────────────────────────────────────────────────\n');

currentYr = max(availableYears);
currentMask = allPlayers.Year == currentYr;
X = [allPlayers.Off(currentMask), allPlayers.Play(currentMask), ...
     allPlayers.Def(currentMask), allPlayers.Reb(currentMask)];
y = allPlayers.MP(currentMask);

fprintf('  Year: %d\n', currentYr);
fprintf('  n = %d players\n\n', sum(currentMask));

mdl = fitlm(X, y);

fprintf('  MODEL: MP = b0 + b1*Off + b2*Play + b3*Def + b4*Reb\n\n');
fprintf('  R² = %.4f (%.1f%%)\n', mdl.Rsquared.Ordinary, mdl.Rsquared.Ordinary*100);
fprintf('  RMSE = %.2f\n\n', mdl.RMSE);

fprintf('  COEFFICIENTS:\n');
fprintf('    b0 (Intercept) = %.6f\n', mdl.Coefficients.Estimate(1));
fprintf('    b1 (Off)       = %.6f\n', mdl.Coefficients.Estimate(2));
fprintf('    b2 (Play)      = %.6f\n', mdl.Coefficients.Estimate(3));
fprintf('    b3 (Def)       = %.6f\n', mdl.Coefficients.Estimate(4));
fprintf('    b4 (Reb)       = %.6f\n\n', mdl.Coefficients.Estimate(5));

Radar_current = (allPlayers.Off(currentMask) + allPlayers.Play(currentMask) + ...
                 allPlayers.Def(currentMask) + allPlayers.Reb(currentMask)) / 4;
r = corr(Radar_current, y);
fprintf('  CORRELATIONS:\n');
fprintf('    Radar -> MP: r = %.4f (r² = %.1f%%)\n', r, r^2*100);
fprintf('    Off -> MP:   r = %.4f\n', corr(allPlayers.Off(currentMask), y));
fprintf('    Play -> MP:  r = %.4f\n', corr(allPlayers.Play(currentMask), y));
fprintf('    Def -> MP:   r = %.4f\n', corr(allPlayers.Def(currentMask), y));
fprintf('    Reb -> MP:   r = %.4f\n\n', corr(allPlayers.Reb(currentMask), y));

%% CHECKPOINT 8: Profile Matching
fprintf('CHECKPOINT 8: PROFILE TWINS\n');
fprintf('─────────────────────────────────────────────────────────────────────\n');

if height(jaquezData) > 0
    jjProfile = [jaquezData.Off(end), jaquezData.Play(end), jaquezData.Def(end), jaquezData.Reb(end)];
    profileTol = 25;

    fprintf('  Jaquez current profile: [%.1f, %.1f, %.1f, %.1f]\n', jjProfile(1), jjProfile(2), jjProfile(3), jjProfile(4));
    fprintf('  Distance threshold: %.0f\n\n', profileTol);

    % Find matches
    matches = {};
    matchDist = [];
    for p = 1:length(uniquePlayers)
        playerName = uniquePlayers{p};
        if contains(lower(playerName), 'jaquez'), continue; end

        mask = strcmp(allPlayers.Player, playerName);
        pData = allPlayers(mask, :);

        for yr = 1:max(pData.YearsInLeague)
            yrMask = pData.YearsInLeague == yr;
            if sum(yrMask) ~= 1, continue; end

            pProfile = [pData.Off(yrMask), pData.Play(yrMask), pData.Def(yrMask), pData.Reb(yrMask)];
            dist = sqrt(sum((pProfile - jjProfile).^2));

            if dist <= profileTol
                matches{end+1} = sprintf('%s (Yr%d)', char(playerName), yr);
                matchDist(end+1) = dist;
            end
        end
    end

    fprintf('  PROFILE TWINS FOUND: %d\n', length(matches));

    if ~isempty(matches)
        [sortedDist, sortIdx] = sort(matchDist, 'ascend');
        fprintf('  TOP 10 CLOSEST:\n');
        for i = 1:min(10, length(matches))
            fprintf('    %2d. %s (dist=%.1f)\n', i, matches{sortIdx(i)}, sortedDist(i));
        end
    end
    fprintf('\n');
end

%% CHECKPOINT 9: Career Year Matches
fprintf('CHECKPOINT 9: CLOSEST BY CAREER YEAR\n');
fprintf('─────────────────────────────────────────────────────────────────────\n');

if height(jaquezData) > 0
    for careerYr = 1:4
        yrMask = allPlayers.YearsInLeague == careerYr & allPlayers.MP >= 15;
        yrData = allPlayers(yrMask, :);

        bestDist = inf;
        bestPlayer = '';
        bestProfile = [0 0 0 0];

        for i = 1:height(yrData)
            profile = [yrData.Off(i), yrData.Play(i), yrData.Def(i), yrData.Reb(i)];
            dist = sqrt(sum((profile - jjProfile).^2));
            playerName = char(yrData.Player(i));
            if contains(lower(playerName), 'jaquez'), continue; end
            if dist < bestDist
                bestDist = dist;
                bestPlayer = playerName;
                bestProfile = profile;
            end
        end

        if ~isempty(bestPlayer)
            if contains(bestPlayer, '\'), bestPlayer = extractBefore(bestPlayer, '\'); end
            fprintf('  Year %d: %s (dist=%.1f)\n', careerYr, bestPlayer, bestDist);
            fprintf('          Profile: [%.1f, %.1f, %.1f, %.1f]\n', bestProfile);
        end
    end
    fprintf('\n');
end

%% SUMMARY
fprintf('═══════════════════════════════════════════════════════════════════════\n');
fprintf('  SUMMARY FOR REPLICATION\n');
fprintf('═══════════════════════════════════════════════════════════════════════\n\n');

fprintf('COPY THESE VALUES TO COMPARE:\n\n');

fprintf('data_years = [%s];\n', strjoin(string(availableYears), ', '));
fprintf('n_total = %d;\n', height(allPlayers));
fprintf('n_unique_players = %d;\n', length(uniquePlayers));
fprintf('n_current_year = %d;\n', sum(currentMask));
fprintf('n_yr5_benchmark = %d;\n\n', sum(yr5Mask));

if height(jaquezData) > 0
    fprintf('jaquez_years = [%s];\n', strjoin(string(jaquezData.Year'), ', '));
    fprintf('jaquez_radar = [%s];\n', strjoin(compose('%.1f', jaquezData.Radar'), ', '));
    fprintf('jaquez_off = [%s];\n', strjoin(compose('%.1f', jaquezData.Off'), ', '));
    fprintf('jaquez_play = [%s];\n', strjoin(compose('%.1f', jaquezData.Play'), ', '));
    fprintf('jaquez_def = [%s];\n', strjoin(compose('%.1f', jaquezData.Def'), ', '));
    fprintf('jaquez_reb = [%s];\n\n', strjoin(compose('%.1f', jaquezData.Reb'), ', '));
end

fprintf('model_R2 = %.6f;\n', mdl.Rsquared.Ordinary);
fprintf('model_RMSE = %.4f;\n', mdl.RMSE);
fprintf('r_radar_mp = %.6f;\n', r);
fprintf('coefficients = [%.6f, %.6f, %.6f, %.6f, %.6f];\n\n', ...
    mdl.Coefficients.Estimate(1), mdl.Coefficients.Estimate(2), ...
    mdl.Coefficients.Estimate(3), mdl.Coefficients.Estimate(4), mdl.Coefficients.Estimate(5));

if sum(yr5Mask) > 0
    fprintf('benchmark_avg = [%.1f, %.1f, %.1f, %.1f];\n', benchmarkAvg);
end

%% SAVE
debug.allPlayers = allPlayers;
debug.jaquezData = jaquezData;
debug.avdijaData = avdijaData;
debug.mdl_R2 = mdl.Rsquared.Ordinary;
debug.mdl_coefficients = mdl.Coefficients.Estimate;
save('jaquez_debug.mat', 'debug');
fprintf('\n  Saved: jaquez_debug.mat\n');

%% FUNCTIONS
function u = ecdf_transform(x)
    r = tiedrank(double(x));
    u = r / numel(x);
end
