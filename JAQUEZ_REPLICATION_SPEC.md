# Jaime Jaquez Jr. Study - Replication Specification

## Overview
Analyze Jaquez's third-year leap using 4-axis radar model.
Compare to historical players, track growth patterns, find similar profiles.

---

## DATA SOURCE

### NBA Stats Files
```
nba_stats_2013_regular.csv
nba_stats_2014_regular.csv
...
nba_stats_2024_regular.csv
25-26 NBA Stats - Sheet1.csv  (current season)
```

### Required Columns
```
Player, Team, G, MP, FGA, FTA, AST, TOV, STL, BLK, DRB, Pos
```

### Filtering Per Year
```
Current season (2025): G >= 5 AND MP >= 10
Historical seasons:    G >= 20 AND MP >= 10
```

---

## THE 4-AXIS RADAR MODEL

### Step 1: Per-Game Stats
```matlab
FGA_pg = FGA / G
FTA_pg = FTA / G
AST_pg = AST / G
TOV_pg = TOV / G
STL_pg = STL / G
BLK_pg = BLK / G
DRB_pg = DRB / G
```

### Step 2: Raw Axis Values
```matlab
raw_Off  = FGA_pg + 0.44 * FTA_pg
raw_Play = AST_pg - 0.5 * TOV_pg
raw_Def  = STL_pg + BLK_pg
raw_Reb  = DRB_pg
```

### Step 3: ECDF Transform (0-100 Percentile)
```matlab
function pct = ecdf_transform(x)
    r = tiedrank(double(x));
    pct = (r / numel(x)) * 100;
end

Off  = ecdf_transform(raw_Off)
Play = ecdf_transform(raw_Play)
Def  = ecdf_transform(raw_Def)
Reb  = ecdf_transform(raw_Reb)
```

### Step 4: Radar Score
```matlab
Radar = (Off + Play + Def + Reb) / 4
```

---

## JAQUEZ DATA EXTRACTION

### Find Jaquez in Data
```matlab
jaquezMask = contains(lower(allPlayers.Player), 'jaquez');
jaquezData = allPlayers(jaquezMask, :);
% Sort by year
[~, sortIdx] = sort(jaquezData.Year);
jaquezData = jaquezData(sortIdx, :);
```

### Expected Jaquez Output (approximate values)
```
JAQUEZ CAREER DATA:
  Year 1 (2023): Off=~55, Play=~40, Def=~50, Reb=~45, Radar=~47
  Year 2 (2024): Off=~60, Play=~45, Def=~55, Reb=~50, Radar=~52
  Year 3 (2025): Off=~70, Play=~55, Def=~60, Reb=~55, Radar=~60
```

---

## YEARS IN LEAGUE CALCULATION

```matlab
uniquePlayers = unique(allPlayers.Player);
for p = 1:length(uniquePlayers)
    playerName = uniquePlayers{p};
    mask = strcmp(allPlayers.Player, playerName);
    playerYears = allPlayers.Year(mask);
    firstYear = min(playerYears);
    allPlayers.YearsInLeague(mask) = allPlayers.Year(mask) - firstYear + 1;
end
```

---

## FIGURE 1: Jaquez Radar (4-Axis + 5-Axis)

### What It Shows
- Left panel: 4-axis radar (Off, Play, Def, Reb)
- Right panel: 5-axis radar (adds Int = Intangibles)
- 3 years overlaid: Yr1 (faded), Yr2 (medium), Yr3 (solid)
- Benchmark: Year 5 rotation players (20+ MPG) in gray dotted

### Benchmark Calculation
```matlab
yr5Mask = allPlayers.YearsInLeague == 5 & allPlayers.MP >= 20;
benchmarkAvg = [mean(Off(yr5Mask)), mean(Play(yr5Mask)), ...
                mean(Def(yr5Mask)), mean(Reb(yr5Mask))];
```

### Radar Plot Transform
```matlab
% Cube transform for visual separation
vals = ([Off, Play, Def, Reb, Off] / 100) .^ 3;
polarplot(angles, vals, '-', 'LineWidth', 2.5);
```

---

## FIGURE 2: Career Progression Bar Chart

### What It Shows
- Left: Year-over-year Radar CHANGE (Yr2-Yr1, Yr3-Yr2, etc.)
- Right: Absolute Radar LEVEL by year
- Compare Jaquez (red) to rotation player average (gray)

### "Made It" Players Definition
```matlab
% Players who played 20+ MPG in Year 5 or later
madeItPlayers = {};
for p = 1:length(uniquePlayers)
    playerName = uniquePlayers{p};
    mask = strcmp(allPlayers.Player, playerName);
    pData = allPlayers(mask, :);
    yr5PlusMask = pData.YearsInLeague >= 5;
    if any(yr5PlusMask) && any(pData.MP(yr5PlusMask) >= 20)
        madeItPlayers{end+1} = playerName;
    end
end
```

---

## FIGURE 3: Closest Matches Trajectory

### What It Shows
- Line plot: Radar by career year (1-8)
- Jaquez (thick red) vs 3 closest matches (colored)
- Closest = smallest Euclidean distance on Yr1-2-3 Radar values

### Distance Calculation
```matlab
jjYr1 = jaquezLevel(1);
jjYr2 = jaquezLevel(2);
jjYr3 = jaquezLevel(3);

for each player with Yr1, Yr2, Yr3 data:
    dist = sqrt((pYr1-jjYr1)^2 + (pYr2-jjYr2)^2 + (pYr3-jjYr3)^2);
end
% Take top 3 with smallest dist
```

---

## FIGURE 4: Jaquez vs Avdija Comparison

### What It Shows
- Left: 4-axis radar comparison
- Right: 5-axis radar comparison
- Jaquez Yr3 (solid red) vs Avdija Yr3 (solid blue) vs Avdija Yr4 (dashed blue)

### Avdija Extraction
```matlab
avdijaMask = contains(lower(allPlayers.Player), 'avdija');
avdijaData = allPlayers(avdijaMask, :);
```

---

## FIGURE 5: Closest 4-Axis Match by Career Year (All Positions)

### What It Shows
- Left radar: Jaquez + Yr1 closest + Yr2 closest
- Right radar: Jaquez + Yr3 closest + Yr4 closest
- Finds closest profile match for each career year

### Profile Distance
```matlab
jjProfile = [jaquezData.Off(end), jaquezData.Play(end), ...
             jaquezData.Def(end), jaquezData.Reb(end)];

for each player in year Y:
    profile = [Off, Play, Def, Reb];
    dist = sqrt(sum((profile - jjProfile).^2));
end
% Find minimum distance for each Y=1,2,3,4
```

---

## FIGURE 6: Closest Match by Career Year (Wings Only)

### What It Shows
- Same as Figure 5, but filtered to wing positions only
- Skip if same players as Figure 5

### Wing Filter
```matlab
isWing = contains(Pos, 'F') | contains(Pos, 'SF') | contains(Pos, 'SG');
```

---

## FIGURE 7: Profile Twins Growth

### What It Shows
- Left: Bar chart of average axis change for similar players
- Right: Top 3 closest matches showing before/after profiles

### Profile Twin Definition
```matlab
profileTol = 25;  % Euclidean distance threshold

for each player, each year:
    pProfile = [Off, Play, Def, Reb];
    dist = sqrt(sum((pProfile - jjProfile).^2));
    if dist <= profileTol
        % This is a "profile twin"
        % Track their next year to see growth
    end
end
```

---

## R² MODEL CHECK

### Linear Model
```matlab
X = [Off, Play, Def, Reb];
y = MP;
mdl = fitlm(X, y);

% Expected outputs:
%   R² ~ 40-60%
%   All coefficients positive
%   Play and Off typically highest
```

### Correlation Check
```matlab
r = corr(Radar, MP);
% Expected: r ~ 0.6-0.7
```

---

## EXPECTED CHECKPOINT VALUES

```
DATA LOAD:
  Years available: 2013-2025 (13 years)
  Current season (2025): ~300 players after filter
  Total all years: ~3500-4000 player-seasons

JAQUEZ:
  Found: 3 seasons (2023, 2024, 2025)
  Yr1 Radar: ~47
  Yr2 Radar: ~52
  Yr3 Radar: ~60
  Yr2-Yr1 change: ~+5
  Yr3-Yr2 change: ~+8 (the "leap")

AVDIJA:
  Found: 4 seasons
  Yr3 Radar: ~55
  Yr4 Radar: ~58

BENCHMARK (Yr5 rotation, 20+ MPG):
  n ~ 50-80 players
  Avg Radar: ~55-60

MODEL FIT (current season):
  n ~ 300
  R² ~ 45-55%
  Radar->MP correlation: r ~ 0.65

PROFILE TWINS (dist <= 25 from JJ):
  n matches ~ 20-50
  Avg Off growth: varies
  Avg Play growth: varies
```

---

## FIGURE RULES (MANDATORY)

```matlab
% ALL figures same size/position
figure('Position', [100 100 900 650], 'Color', 'w');

% Max 3 lines per plot
% Radar: cube transform (vals.^3), RTick = []
% Colors: same player = same color
% Line styles: Yr3=solid, Yr2=dashed, Yr1=dash-dot
% Benchmark: gray dotted
```

---

## COMMON ISSUES

### 1. Jaquez not found
- Check name spelling: "jaquez" (lowercase search)
- Check year filter isn't too strict

### 2. YearsInLeague wrong
- Must calculate from first appearance, not draft year
- Year 1 = first year in dataset

### 3. Profile distance too strict/loose
- 25 is good threshold for 4-axis Euclidean
- Lower = fewer matches, higher = too many

### 4. Radar cube transform
- Only for VISUALIZATION, not calculation
- vals.^3 emphasizes differences on polar plot

---

## FILES GENERATED

1. `allYears.mat` - All seasons with 4-axis values
2. `base_data.mat` - Current season summary
3. Figures 1-7 as described above

---

## SAMPLE CONSOLE OUTPUT

```
═══════════════════════════════════════════════════════════════════════
  JAQUEZ STUDY: Third-Year Leap & Profile Evolution
═══════════════════════════════════════════════════════════════════════

DATA LOADED:
  2013: 298 players
  2014: 305 players
  ...
  2024: 312 players
  2025: 287 players (current)

JAQUEZ CAREER:
  Year 1 (2023): Off=55.2, Play=42.1, Def=51.3, Reb=44.8, Radar=48.4
  Year 2 (2024): Off=61.7, Play=47.9, Def=54.2, Reb=49.1, Radar=53.2
  Year 3 (2025): Off=71.3, Play=56.8, Def=59.4, Reb=54.7, Radar=60.6

YR3 LEAP: +7.4 Radar points (above avg +2.1)

4-AXIS MODEL → MP (n=287, 2025 season):
  R² = 47.3%
  Coefficients: Off=0.12, Play=0.15, Def=0.08, Reb=0.09
  Radar→MP correlation: r = 0.654

PROFILE TWINS (dist <= 25):
  Found 34 matches
  Avg growth: Off=+2.1, Play=+1.8, Def=-0.5, Reb=+0.3

7 figures generated.
```
