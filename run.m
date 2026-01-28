%% EYBL: 4-Axis Radar Model
%
% Run: run
%
% Builds radar model for EYBL (Elite Youth Basketball League) players
%
clear; clc; close all;

fprintf('═══════════════════════════════════════════════════════════════════════\n');
fprintf('  EYBL RADAR: 4-Axis Model\n');
fprintf('═══════════════════════════════════════════════════════════════════════\n\n');

%% SETTINGS
MIN_GAMES = 2;   % Minimum games played (EYBL season is shorter than NBA)
MIN_MPG = 5;     % Minimum minutes per game

%% BUILD DATABASE
allYears = struct();

fprintf('LOADING EYBL DATA:\n');
fprintf('─────────────────────────────────────────────────────────────────────\n');

eyblFile = 'data/eybl_stats_2025.csv';

opts = detectImportOptions(eyblFile);
opts.VariableNamingRule = 'preserve';
eybl = readtable(eyblFile, opts);

fprintf('  Loaded: %s (%d rows)\n', eyblFile, height(eybl));

G = safe_col(eybl, 'G');
MP = safe_col(eybl, 'MP');
keep = G >= MIN_GAMES & MP >= MIN_MPG;
eybl = eybl(keep, :);

fprintf('  Filtered: G >= %d, MPG >= %d → %d players\n', MIN_GAMES, MIN_MPG, height(eybl));

[R1, R2, R3, R4, Radar] = compute_radar(eybl);
Player = safe_col_text(eybl, 'Player');
MP = safe_col(eybl, 'MP');  % Re-extract from filtered

% Store as y2025 (current season)
allYears.y2025.year = 2025;
allYears.y2025.Player = Player;
allYears.y2025.Team = safe_col_text(eybl, 'Team');
allYears.y2025.MP = MP;
allYears.y2025.Off = R1;
allYears.y2025.Play = R2;
allYears.y2025.Def = R3;
allYears.y2025.Reb = R4;
allYears.y2025.Radar = Radar;
allYears.y2025.n = height(eybl);

% Fit model
X = [R1, R2, R3, R4];
mdl = fitlm(X, MP);
allYears.y2025.Residuals = mdl.Residuals.Raw;
allYears.y2025.R2 = mdl.Rsquared.Ordinary;

r = corr(Radar, MP);
fprintf('\n  2025: %3d players, Radar→MP r=%.3f, R²=%.1f%%\n', height(eybl), r, mdl.Rsquared.Ordinary*100);

%% SAVE
save('allYears.mat', 'allYears');
fprintf('\n  Saved: allYears.mat\n');

% Also save baseData for current year (backwards compatibility)
baseData.Player = Player;
baseData.MP = MP;
baseData.Off = R1;
baseData.Play = R2;
baseData.Def = R3;
baseData.Reb = R4;
baseData.Radar = Radar;
baseData.Residuals = allYears.y2025.Residuals;
baseData.R2 = mdl.Rsquared.Ordinary;
baseData.n = height(eybl);

save('base_data.mat', 'baseData');
fprintf('  Saved: base_data.mat\n');

%% SUMMARY
fprintf('\n═══════════════════════════════════════════════════════════════════════\n');
fprintf('  EYBL RADAR: 4-Axis Model Complete\n');
fprintf('═══════════════════════════════════════════════════════════════════════\n\n');

fprintf('AXES:\n');
fprintf('  1. Offensive   = ECDF(FGA + 0.44*FTA)\n');
fprintf('  2. Playmaking  = ECDF(AST - 0.5*TOV)\n');
fprintf('  3. Defense     = ECDF(STL + BLK)\n');
fprintf('  4. Rebounding  = ECDF(DRB)\n\n');

fprintf('PLAYERS: %d loaded from EYBL 2025 season\n', height(eybl));

%% FUNCTIONS
function [R1, R2, R3, R4, Radar] = compute_radar(nba)
    G = safe_col(nba, 'G');
    FGA = safe_col(nba, 'FGA') ./ G;
    FTA = safe_col(nba, 'FTA') ./ G;
    AST = safe_col(nba, 'AST') ./ G;
    TOV = safe_col(nba, 'TOV') ./ G;
    STL = safe_col(nba, 'STL') ./ G;
    BLK = safe_col(nba, 'BLK') ./ G;
    DRB = safe_col(nba, 'DRB') ./ G;

    raw_Off = FGA + 0.44 * FTA;
    raw_Play = AST - 0.5 * TOV;
    raw_Def = STL + BLK;
    raw_Reb = DRB;

    R1 = ecdf_transform(raw_Off) * 100;
    R2 = ecdf_transform(raw_Play) * 100;
    R3 = ecdf_transform(raw_Def) * 100;
    R4 = ecdf_transform(raw_Reb) * 100;
    Radar = (R1 + R2 + R3 + R4) / 4;
end

function u = ecdf_transform(x)
    r = tiedrank(double(x));
    u = r / numel(x);
end

function v = safe_col(T, name)
    if ismember(name, T.Properties.VariableNames)
        v = double(T.(name)); v(isnan(v)) = 0;
    else
        v = zeros(height(T), 1);
    end
end

function v = safe_col_text(T, name)
    if ismember(name, T.Properties.VariableNames)
        v = T.(name); if iscell(v), v = string(v); end
    else
        v = strings(height(T), 1);
    end
end
