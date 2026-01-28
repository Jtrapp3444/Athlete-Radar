%% ADAPTIVE: 5-Axis Radar Model (All Years)
%
% Run: run
%
% Builds allYears database: Off, Play, Def, Reb for all available years
% Then computes Int (5th axis) using residual formulas
%
clear; clc; close all;

fprintf('═══════════════════════════════════════════════════════════════════════\n');
fprintf('  ADAPTIVE MODEL: 5-Axis Radar (All Years)\n');
fprintf('═══════════════════════════════════════════════════════════════════════\n\n');

%% SETTINGS
years = 2013:2024;  % Historical years

%% BUILD ALL YEARS DATABASE (identical to base)
allYears = struct();

fprintf('LOADING HISTORICAL DATA:\n');
fprintf('─────────────────────────────────────────────────────────────────────\n');

for y = years
    fn = sprintf('../nba_stats_%d_regular.csv', y);
    if ~isfile(fn), continue; end

    opts = detectImportOptions(fn);
    opts.VariableNamingRule = 'preserve';
    data = readtable(fn, opts);

    % Filter: G >= 10, MP >= 10
    G = safe_col(data, 'G');
    MP = safe_col(data, 'MP');
    keep = G >= 10 & MP >= 10;
    data = data(keep, :);

    % Compute 4 axes
    [R1, R2, R3, R4, Radar] = compute_radar(data);

    % Store
    yStr = sprintf('y%d', y);
    allYears.(yStr).year = y;
    allYears.(yStr).Player = safe_col_text(data, 'Player');
    allYears.(yStr).Team = safe_col_text(data, 'Team');
    allYears.(yStr).MP = safe_col(data, 'MP');
    allYears.(yStr).Off = R1;
    allYears.(yStr).Play = R2;
    allYears.(yStr).Def = R3;
    allYears.(yStr).Reb = R4;
    allYears.(yStr).Radar = Radar;
    allYears.(yStr).n = height(data);

    % Fit model for this year
    X = [R1, R2, R3, R4];
    mdl = fitlm(X, allYears.(yStr).MP);
    allYears.(yStr).Residuals = mdl.Residuals.Raw;
    allYears.(yStr).R2 = mdl.Rsquared.Ordinary;

    r = corr(Radar, allYears.(yStr).MP);
    fprintf('  %d: %3d players, Radar→MP r=%.3f\n', y, height(data), r);
end

%% LOAD CURRENT SEASON
fprintf('\nLOADING CURRENT SEASON:\n');
fprintf('─────────────────────────────────────────────────────────────────────\n');

nbaFile = '../25-26 NBA Stats - Sheet1.csv';
if ~isfile(nbaFile)
    nbaFile = '../nba_stats_2024_regular.csv';
    fprintf('  Fallback: %s\n', nbaFile);
end

opts = detectImportOptions(nbaFile);
opts.VariableNamingRule = 'preserve';
nba = readtable(nbaFile, opts);

G = safe_col(nba, 'G');
MP = safe_col(nba, 'MP');
keep = G >= 10 & MP >= 10;
nba = nba(keep, :);

[R1, R2, R3, R4, Radar] = compute_radar(nba);
Player = safe_col_text(nba, 'Player');
MP = safe_col(nba, 'MP');

% Store as y2025 (current season)
allYears.y2025.year = 2025;
allYears.y2025.Player = Player;
allYears.y2025.Team = safe_col_text(nba, 'Team');
allYears.y2025.MP = MP;
allYears.y2025.Off = R1;
allYears.y2025.Play = R2;
allYears.y2025.Def = R3;
allYears.y2025.Reb = R4;
allYears.y2025.Radar = Radar;
allYears.y2025.n = height(nba);

% Fit model
X = [R1, R2, R3, R4];
mdl = fitlm(X, MP);
currentResid = mdl.Residuals.Raw;
allYears.y2025.Residuals = currentResid;
allYears.y2025.R2 = mdl.Rsquared.Ordinary;

n = height(nba);
r = corr(Radar, MP);
fprintf('  2025: %3d players, Radar→MP r=%.3f, R²=%.1f%%\n', n, r, mdl.Rsquared.Ordinary*100);

%% COMPUTE INT (5th axis) - ADAPTIVE EXTENSION
fprintf('\n═══════════════════════════════════════════════════════════════════════\n');
fprintf('  COMPUTING INTANGIBLES (5th Axis)\n');
fprintf('═══════════════════════════════════════════════════════════════════════\n\n');

% Get prior year data (y2024)
priorYear = 'y2024';
if ~isfield(allYears, priorYear)
    fprintf('  WARNING: No prior year data, using neutral Int\n');
    Int = 50 * ones(n, 1);
    weight = zeros(n, 1);
    hasPrior = false(n, 1);
    signAgree = false(n, 1);
else
    priorData = allYears.(priorYear);

    % Match players: get prior residual for each current player
    priorResid = nan(n, 1);
    hasPrior = false(n, 1);

    for i = 1:n
        pCurrent = clean_name_for_match(Player(i));

        for j = 1:length(priorData.Player)
            pPrior = clean_name_for_match(priorData.Player(j));

            if strcmp(pCurrent, pPrior)
                priorResid(i) = priorData.Residuals(j);
                hasPrior(i) = true;
                break;
            end
        end
    end

    % Players without prior data get 0 residual (neutral)
    priorResid(isnan(priorResid)) = 0;

    fprintf('PRIOR DATA COVERAGE:\n');
    fprintf('  Players with prior year: %d (%.0f%%)\n', sum(hasPrior), sum(hasPrior)/n*100);
    fprintf('  Players without prior: %d (%.0f%%)\n\n', sum(~hasPrior), sum(~hasPrior)/n*100);

    % Compute adaptive weight
    sigmaCurrent = std(currentResid);
    sigmaPrior = std(priorResid(hasPrior));

    % Sign check: prior and current must agree in direction
    signAgree = (priorResid > 0 & currentResid > 0) | (priorResid < 0 & currentResid < 0);

    % 2-period weight average: (|prior|/σ_prior + |current|/σ_current) / 2
    weight = (abs(priorResid) / sigmaPrior + abs(currentResid) / sigmaCurrent) / 2;
    weight = min(1, weight);  % Cap at 1

    % Zero weight where: no prior OR signs disagree
    weight(~hasPrior) = 0;
    weight(~signAgree) = 0;

    fprintf('ADAPTIVE WEIGHTS:\n');
    fprintf('  Current σ: %.2f min, Prior σ: %.2f min\n', sigmaCurrent, sigmaPrior);
    fprintf('  Sign agreement: %d players (%.0f%%)\n', sum(signAgree & hasPrior), sum(signAgree & hasPrior)/sum(hasPrior)*100);
    fprintf('  Pure base (w = 0): %d players\n', sum(weight == 0));
    fprintf('  Mild blend (0 < w < 0.5): %d players\n', sum(weight > 0 & weight < 0.5));
    fprintf('  Strong blend (w >= 0.5): %d players\n\n', sum(weight >= 0.5));

    % Int = ECDF of current residual, scaled 0-100
    Int = ecdf_transform(currentResid) * 100;

    % Unconfirmed intangibles (weight = 0) get neutral value
    Int(weight == 0) = 50;
end

%% COMPUTE ADAPTIVE RADAR
Radar4 = Radar;
Radar5 = (R1 + R2 + R3 + R4 + Int) / 5;
RadarAdaptive = (1 - weight) .* Radar4 + weight .* Radar5;

%% VALIDATION
r4 = corr(Radar4, MP);
r5 = corr(Radar5, MP);
rA = corr(RadarAdaptive, MP);

fprintf('MODEL COMPARISON:\n');
fprintf('─────────────────────────────────────────────────────────────────────\n');
fprintf('  4-axis base → MP: r = %.3f (R² = %.1f%%)\n', r4, r4^2*100);
fprintf('  5-axis fixed → MP: r = %.3f (R² = %.1f%%)\n', r5, r5^2*100);
fprintf('  Adaptive blend → MP: r = %.3f (R² = %.1f%%)\n\n', rA, rA^2*100);

%% SAVE
save('allYears.mat', 'allYears');
fprintf('  Saved: allYears.mat\n');

% Save adaptiveData for current year
adaptiveData.Player = Player;
adaptiveData.MP = MP;
adaptiveData.Off = R1;
adaptiveData.Play = R2;
adaptiveData.Def = R3;
adaptiveData.Reb = R4;
adaptiveData.Int = Int;
adaptiveData.Weight = weight;
adaptiveData.HasPrior = hasPrior;
adaptiveData.SignAgree = signAgree;
adaptiveData.Radar4 = Radar4;
adaptiveData.Radar5 = Radar5;
adaptiveData.RadarAdaptive = RadarAdaptive;
adaptiveData.r4 = r4;
adaptiveData.rA = rA;
adaptiveData.n = n;

save('adaptive_data.mat', 'adaptiveData');
fprintf('  Saved: adaptive_data.mat\n');

%% SUMMARY
fprintf('\n═══════════════════════════════════════════════════════════════════════\n');
fprintf('  ADAPTIVE: 5-Axis Model Complete\n');
fprintf('═══════════════════════════════════════════════════════════════════════\n\n');

fprintf('AXES:\n');
fprintf('  1. Offensive   = ECDF(FGA + 0.44*FTA)\n');
fprintf('  2. Playmaking  = ECDF(AST - 0.5*TOV)\n');
fprintf('  3. Defense     = ECDF(STL + BLK)\n');
fprintf('  4. Rebounding  = ECDF(DRB)\n');
fprintf('  5. Intangibles = ECDF(current residual)\n\n');

fprintf('INT FORMULA:\n');
fprintf('  sign_agree = (prior > 0 & current > 0) | (prior < 0 & current < 0)\n');
fprintf('  weight = (|prior|/σ_prior + |current|/σ_current) / 2\n');
fprintf('  Int = ecdf(current_residual) * 100\n');
fprintf('  radar = (1-weight)*base + weight*five_axis\n\n');

fprintf('DATABASE: %d years loaded\n', numel(fieldnames(allYears)));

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

function pname = clean_name_for_match(p)
    pname = lower(char(p));
    if contains(pname, '\'), pname = extractBefore(pname, '\'); end
    pname = strtrim(pname);
end
