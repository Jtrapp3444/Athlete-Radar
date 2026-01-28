# BASE MODEL: 4-Axis Radar System

## Quick Start (Recipe)

```
cd base/
matlab -batch "run"      % Compute model
matlab -batch "test"     % Validate results
matlab -batch "show"     % Generate plots
```

**Outputs:**
- `base_data.mat` - All computed values
- 3 radar chart figures

---

## How To Use This Folder

### Step 1: Ensure Data Exists
```
ls ../25-26\ NBA\ Stats\ -\ Sheet1.csv
# OR
ls ../nba_stats_2024_regular.csv
```

### Step 2: Run the Model
```matlab
run   % Loads data, computes 4 axes, fits model, saves results
```

### Step 3: Validate
```matlab
test  % Checks R², correlations, residuals - all should PASS
```

### Step 4: Visualize
```matlab
show  % Creates 3 radar charts: Top 5 Minutes, Top 5 Radar, Archetypes
```

### Step 5: Access Results
```matlab
load('base_data.mat', 'baseData');
% Now you have:
%   baseData.Player   - Player names
%   baseData.MP       - Minutes played
%   baseData.Off      - Offensive percentile (0-100)
%   baseData.Play     - Playmaking percentile
%   baseData.Def      - Defense percentile
%   baseData.Reb      - Rebounding percentile
%   baseData.Radar    - Overall radar score (avg of 4)
%   baseData.Residuals - What model missed
%   baseData.R2       - Model fit quality
%   baseData.n        - Sample size
```

---

## Overview

The Base Model predicts **minutes played** using four observable box score dimensions. It explains ~65% of variance (R² = 0.645) in NBA minutes allocation.

---

## Conceptual Foundation

### Why Minutes?

Minutes played is the purest measure of **coach trust**. Unlike points or rebounds, minutes are:
- Zero-sum (only 240 team minutes per game)
- Coach-allocated (not player-accumulated)
- The ultimate validation of player value

**Key insight**: If a player gets minutes, the coach values them. The question is: what drives that value?

### Why These Four Axes?

We selected dimensions that are:
1. **Observable** from standard box scores
2. **Independent** (low correlation with each other)
3. **Positively correlated** with minutes (coaches reward these)
4. **Permission-based** (volume metrics, not efficiency)

The four axes capture distinct aspects of basketball contribution:

| Axis | Formula | What It Measures |
|------|---------|------------------|
| Offensive | FGA + 0.44×FTA | Shot volume (permission to shoot) |
| Playmaking | AST - 0.5×TOV | Creation ability (net assists) |
| Defense | STL + BLK | Disruption (active defense) |
| Rebounding | DRB | Boards (defensive rebounds only) |

### Why These Formulas?

**Offensive = FGA + 0.44×FTA**
- FGA = field goal attempts (primary scoring permission)
- 0.44×FTA = "true shooting attempts" adjustment (free throws take ~0.44 possessions on average)
- This measures **offensive usage** - how much the offense runs through this player

**Playmaking = AST - 0.5×TOV**
- AST = assists (successful creation)
- -0.5×TOV = turnover penalty (half-weighted because some turnovers are "good risks")
- This measures **net creation** - playmaking minus mistakes

**Defense = STL + BLK**
- STL = steals (perimeter disruption)
- BLK = blocks (rim protection)
- This measures **active defense** - note: doesn't capture effort, positioning, or communication

**Rebounding = DRB**
- Only defensive rebounds (offensive rebounds are more position-dependent)
- This measures **board contribution** without position bias

---

## Computation Steps

### Step 1: Load and Filter Data

```matlab
% Load NBA stats
nba = readtable('nba_stats.csv');

% Filter: minimum 10 games AND 10 minutes per game
G = nba.G;
MP = nba.MP;
keep = G >= 10 & MP >= 10;
nba = nba(keep, :);
```

**Why filter?**
- Players with few games have unstable stats
- Players with low minutes are often garbage time (different dynamic)
- Filter ensures meaningful sample

### Step 2: Compute Per-Game Metrics

```matlab
G = nba.G;  % Games played

% Per-game rates
FGA = nba.FGA ./ G;
FTA = nba.FTA ./ G;
AST = nba.AST ./ G;
TOV = nba.TOV ./ G;
STL = nba.STL ./ G;
BLK = nba.BLK ./ G;
DRB = nba.DRB ./ G;
```

**Why per-game?**
- Normalizes for games played
- Makes players comparable regardless of injury/rest

### Step 3: Compute Raw Axis Values

```matlab
raw.Offensive = FGA + 0.44 * FTA;
raw.Playmaking = AST - 0.5 * TOV;
raw.Defense = STL + BLK;
raw.Rebounding = DRB;
```

### Step 4: ECDF Transform (Percentile Rank)

```matlab
function u = ecdf_transform(x)
    r = tiedrank(double(x));  % Rank with ties handled
    u = r / numel(x);         % Convert to 0-1 percentile
end

R1 = ecdf_transform(raw.Offensive) * 100;   % 0-100 scale
R2 = ecdf_transform(raw.Playmaking) * 100;
R3 = ecdf_transform(raw.Defense) * 100;
R4 = ecdf_transform(raw.Rebounding) * 100;
```

**Why ECDF (percentile rank)?**
- Converts all axes to same 0-100 scale
- Non-parametric (no assumptions about distribution)
- Handles outliers naturally
- A score of 75 means "better than 75% of players on this dimension"

### Step 5: Compute Radar Score

```matlab
Radar = (R1 + R2 + R3 + R4) / 4;
```

**Why simple average?**
- Equal weighting assumes all four dimensions matter equally
- This is a modeling choice - could be weighted differently
- Simple average is interpretable and robust

### Step 6: Fit Linear Model

```matlab
X = [R1, R2, R3, R4];  % Predictors
y = MP;                 % Target: minutes played

mdl = fitlm(X, y);
residuals = mdl.Residuals.Raw;
```

**What we learn:**
- R² tells us how much minutes are explained by box score
- Coefficients show which axes matter most
- Residuals reveal what the model MISSES

---

## Expected Results

| Metric | Expected Value |
|--------|----------------|
| Sample size | 300-400 players |
| Model R² | 55-70% |
| Radar ↔ MP correlation | r ≈ 0.75 |
| Residual σ | 4-5 minutes |

### Axis Correlations with Minutes

| Axis | Expected r |
|------|------------|
| Offensive | 0.75-0.85 (strongest) |
| Rebounding | 0.55-0.70 |
| Playmaking | 0.45-0.60 |
| Defense | 0.40-0.55 (weakest) |

**Interpretation**: Offensive volume is the strongest predictor because the best players get the most shots. Defense metrics are weakest because box score captures only a fraction of defensive value.

---

## Key Insights

### What the Model Captures

1. **Volume predicts minutes**: Players who do more get more time
2. **Multi-dimensional value**: Best players score well on multiple axes
3. **Position-neutral**: Same formula works for all positions

### What the Model Misses (Residuals)

Players with positive residuals (more minutes than predicted):
- **Leadership/IQ**: Can't measure from box score
- **Defensive effort**: Steals/blocks miss most defense
- **Spacing**: Gravity that creates for others
- **Coachability**: Trust and reliability

Players with negative residuals (fewer minutes than predicted):
- **Load management**: Stars resting
- **Injury**: Reduced minutes for health
- **Team depth**: Good player on stacked roster
- **Development**: Young player not ready

**Critical finding**: Residuals persist year-to-year (r ≈ 0.64). This is the "5th element" - intangibles that coaches see but box scores miss.

---

## Validation Checks

### Test 1: R² in Expected Range
```
IF R² between 55-75%: PASS
ELSE: Investigate data quality
```

### Test 2: Radar Correlates with Minutes
```
IF corr(Radar, MP) > 0.70: PASS
ELSE: Check axis calculations
```

### Test 3: Each Axis Contributes
```
FOR each axis:
    IF corr(axis, MP) > 0.30: PASS
    ELSE: Axis may be miscalculated
```

### Test 4: Residuals Centered
```
IF |mean(residuals)| < 0.1: PASS
ELSE: Model has systematic bias
```

---

## Visualization: Radar Charts

### The 4-Axis Radar Plot

Radar charts display player profiles as polygons where each vertex represents one axis.

```matlab
%% SETUP
nAxes = 4;
angles = linspace(0, 2*pi, nAxes + 1);  % 5 points (closes the polygon)
axisNames = {'Offensive', 'Playmaking', 'Defense', 'Rebounding'};

%% CREATE POLAR AXES
figure('Position', [100 100 600 450]);
pax = polaraxes('Position', [0.05 0.1 0.65 0.8]);
hold(pax, 'on');
```

### Display Transform: Cubic Scaling

Raw percentiles (0-100) are transformed for visual clarity:

```matlab
vals = [R1(i), R2(i), R3(i), R4(i), R1(i)] / 100;  % Normalize to 0-1
vals = vals .^ 3;  % Cubic transform
```

**Why cubic?**
- Linear display makes differences at high end hard to see
- Cubic emphasizes elite players (90th vs 99th percentile)
- Visual area better represents "impact"

| Percentile | Linear | Cubic |
|------------|--------|-------|
| 50 | 0.50 | 0.125 |
| 75 | 0.75 | 0.422 |
| 90 | 0.90 | 0.729 |
| 99 | 0.99 | 0.970 |

### League Average Benchmark

Always show league average as dotted line for reference:

```matlab
%% COMPUTE MINUTES-WEIGHTED LEAGUE AVERAGE
totalMP = sum(MP);
leagueAvg = [sum(R1.*MP)/totalMP, ...
             sum(R2.*MP)/totalMP, ...
             sum(R3.*MP)/totalMP, ...
             sum(R4.*MP)/totalMP];

%% PLOT BENCHMARK
avgVals = [leagueAvg, leagueAvg(1)] / 100;
avgVals = avgVals .^ 3;  % Same cubic transform
polarplot(pax, angles, avgVals, ':', 'LineWidth', 2, ...
    'Color', [0.4 0.4 0.4], 'DisplayName', 'League Avg');
```

**Why minutes-weighted?**
- Simple mean includes bench players equally
- Minutes-weighted represents "what starters look like"
- Better benchmark for evaluating key players

### Plotting Individual Players

```matlab
%% PLOT PLAYER
i = playerIndex;
vals = [data.Off(i), data.Play(i), data.Def(i), data.Reb(i), data.Off(i)] / 100;
vals = vals .^ 3;

polarplot(pax, angles, vals, '-o', 'LineWidth', 2, ...
    'Color', playerColor, 'MarkerFaceColor', playerColor, ...
    'DisplayName', playerName);
```

### Complete Radar Function

```matlab
function draw_radar4(idx, data, axisNames, titleStr, leagueAvg)
    nAxes = 4;
    angles = linspace(0, 2*pi, nAxes + 1);
    colors = lines(length(idx));  % Auto color palette

    pax = polaraxes('Position', [0.05 0.1 0.65 0.8]);
    hold(pax, 'on');

    % League average benchmark
    avgVals = [leagueAvg, leagueAvg(1)] / 100;
    avgVals = avgVals .^ 3;
    polarplot(pax, angles, avgVals, ':', 'LineWidth', 2, ...
        'Color', [0.4 0.4 0.4], 'DisplayName', 'League Avg');

    % Plot each player
    for k = 1:length(idx)
        i = idx(k);
        vals = [data.Off(i), data.Play(i), data.Def(i), data.Reb(i), data.Off(i)] / 100;
        vals = vals .^ 3;
        polarplot(pax, angles, vals, '-o', 'LineWidth', 2, ...
            'Color', colors(k,:), 'MarkerFaceColor', colors(k,:), ...
            'DisplayName', data.Player{i});
    end

    % Configure axes
    pax.ThetaTick = rad2deg(angles(1:end-1));
    pax.ThetaTickLabel = axisNames;
    pax.RLim = [0 1];
    pax.FontSize = 9;
    title(pax, titleStr, 'FontSize', 11, 'FontWeight', 'bold');
    legend(pax, 'Location', 'eastoutside');
end
```

### Interpreting Radar Charts

| Shape | Interpretation |
|-------|----------------|
| Large, balanced polygon | Elite all-around player |
| Spike on one axis | Specialist (scorer, playmaker, etc.) |
| Small polygon | Role player / limited minutes |
| Inside league avg | Below average on that dimension |
| Outside league avg | Above average on that dimension |

---

## Files Produced

| File | Description |
|------|-------------|
| `base_data.mat` | All computed values |
| Contains: Player, MP, Off, Play, Def, Reb, Radar, Residuals |

---

## Next Steps

The Base Model is the foundation. From here:

1. **Residual Analysis** (residual folder): Track residuals year-to-year to prove intangibles persist
2. **Adaptive Model** (adaptive folder): Blend base with prior intangibles when base model fails

---

## Notes for Replication

1. Column names vary by data source - use `safe_col()` function to handle
2. Some sources use totals, some per-game - always convert to per-game
3. ECDF transform is sensitive to sample - use consistent filtering
4. Year-to-year analysis requires player name matching (careful with accents, suffixes)

---

## Helper Functions

### safe_col: Handle Missing Columns

```matlab
function v = safe_col(T, name)
    if ismember(name, T.Properties.VariableNames)
        v = double(T.(name));
        v(isnan(v)) = 0;  % Replace NaN with 0
    else
        v = zeros(height(T), 1);  % Column missing = zeros
    end
end
```

**Why needed?**
- Different data sources use different column names
- Some columns may be missing (older data)
- Prevents crashes, allows graceful degradation

### safe_col_text: Handle Text Columns

```matlab
function v = safe_col_text(T, name)
    if ismember(name, T.Properties.VariableNames)
        v = T.(name);
        if iscell(v), v = string(v); end  % Convert cell to string
    else
        v = strings(height(T), 1);  % Missing = empty strings
    end
end
```

### clean_name: Truncate Long Names

```matlab
function pname = clean_name(p)
    pname = char(p);
    if contains(pname, '\'), pname = extractBefore(pname, '\'); end
    if length(pname) > 18, pname = pname(1:18); end
end
```

---

## Checklist for Replication

- [ ] Data file exists in parent directory
- [ ] Data has columns: G, MP, FGA, FTA, AST, TOV, STL, BLK, DRB, Player
- [ ] Run `run.m` - check for errors
- [ ] Run `test.m` - all tests should PASS
- [ ] Run `show.m` - 3 figures should appear
- [ ] Load `base_data.mat` and verify fields exist

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| "File not found" | Check data file path in run.m |
| "Column not found" | Check column names match data |
| R² too low (< 50%) | Check filter thresholds, data quality |
| R² too high (> 80%) | Possible data leakage or overfitting |
| Test fails | Read error message, check specific axis |

---

*Generated by neXT basketball analytics system*
