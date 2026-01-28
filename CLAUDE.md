# CLAUDE.md

This file provides guidance to Claude Code when working with code in this repository.

## Team Context

**Marc** - Quantitative scientist and creator of the model. Technical discussions are appropriate.

**Jackson** - Professional basketball player and aspiring quant. Primary user for exploration.
- Keep explanations clear and accessible, not overly technical
- Do exactly what is asked, no more
- Ask clarifying questions rather than assuming
- Basketball context and intuition matter here

## Important: Python Only

**All development is in Python.** The MATLAB files (`run.m`, `show.m`, `test.m`) are legacy reference implementations only. Do not modify or run MATLAB code.

## Project Overview

Athlete-Radar is a Python-based basketball analytics system that builds a 5-axis radar model to visualize and compare EYBL (Elite Youth Basketball League) player performance using box score statistics.

**Current purpose:** The model acts as a **mirror** - it reflects player profiles based on observed production. It helps understand player types, not predict outcomes.

**Current phase:** Visualization development. Core model is complete and tested.

**Future objectives:**
- Prediction models (translation across levels, development trajectories, player value)
- Interactive visual interface

## Python Environment

**Always activate venv before running Python:**
```bash
source venv/bin/activate
```

To set up from scratch:
```bash
python3 -m venv venv
source venv/bin/activate
pip install numpy scikit-learn
```

## Project Structure

### Core Scripts (Python)

| Script | Purpose | Run |
|--------|---------|-----|
| `run.py` | Build the 5-axis model, save to `model_data.json` | `python run.py` |
| `show.py` | Generate 5-axis radar chart visualizations | `python show.py` |
| `test.py` | Validate model (7 tests) | `python test.py` |
| `tutorial.py` | Educational walkthrough of statistical foundations | `python tutorial.py all` |

### Exploratory Scripts (Python)

| Script | Purpose | Run |
|--------|---------|-----|
| `pca_explore.py` | PCA factor loadings exploration | `python pca_explore.py` |
| `pca_model.py` | PCA-based model (comparison to hand-crafted) | `python pca_model.py all` |

### Data Files

| File | Description |
|------|-------------|
| `data/eybl_stats_2025.csv` | Player stats (5 seasons, 814 players) |
| `model_data.json` | Model output from `run.py` (players, coefficients, correlations) |

### Legacy (Do Not Modify)

| File | Description |
|------|-------------|
| `run.m`, `show.m`, `test.m` | MATLAB reference implementations |
| `*.mat` | MATLAB data files |

## Data

**Source file:** `data/eybl_stats_2025.csv`

**Columns:** `Player`, `Team`, `Season`, `ClassYear`, `G`, `MP`, `FGA`, `FTA`, `AST`, `TOV`, `STL`, `BLK`, `DRB`, `3P`, `FG`, `FT`, `TRB`

**Seasons:** 2021-22, 2022-23, 2023-24, 2024-25, 2025-26

**Filtering:** G ≥ 2 (714 players after filter)

## The 5-Axis Model

**Data Flow:**
```
CSV → Filter (G≥2) → Group by Season → Per-game rates → Raw axis values → Percentile Rank (0-100) per season → 4-axis regression → Residual validation → 5-axis radar
```

**Axes:**
| Axis | Formula | Meaning |
|------|---------|---------|
| Offensive | PctRank(FGA + 0.44×FTA) | Shot volume/usage |
| Playmaking | PctRank(AST - 0.5×TOV) | Net creation |
| Defense | PctRank(STL + BLK) | Active disruption |
| Rebounding | PctRank(DRB) | Defensive boards |
| Intangibles | PctRank(residual) if validated, else 50 | What box score misses |

**Radar Scores:**
- **Radar4** = average of 4 base axes (0-100)
- **Radar5** = average of 5 axes (0-100)
- **RadarAdaptive** = `(1-weight)*Radar4 + weight*Radar5`

## Intangibles (5th Axis)

**Philosophy:** A residual alone is NOT an intangible—it could be noise. Intangibles require temporal validation.

**Validation Formula:**
```
sign_agree = (prior_residual > 0 AND current_residual > 0) OR
             (prior_residual < 0 AND current_residual < 0)
weight = (|prior|/σ_prior + |current|/σ_current) / 2, capped at 1
Int = PctRank(current_residual) if sign_agree, else 50 (neutral)
```

**Interpretation:**
- Players with consistent positive residuals across years have validated "intangible" value
- Players with inconsistent residuals get neutral Int=50 (no credit, no penalty)
- Weight controls how much the 5th axis influences the final radar score

## Current Model Performance

From `python run.py`:
- **R² = 18.8%** (4-axis regression explains 19% of minutes variance)
- **Radar4↔Minutes = 0.386**
- **Radar5↔Minutes = 0.400**
- **RadarAdaptive↔Minutes = 0.405** (improvement from intangibles)
- **All 7 tests pass**

Axis correlations with minutes:
- Offensive: 0.432
- Rebounding: 0.335
- Defense: 0.285
- Playmaking: 0.220
- Intangibles: 0.079

## Key Findings

**PCA Analysis** (`pca_explore.py`, `pca_model.py`):
- PC1 (48.5% variance) = general production, correlates +0.95 with Offensive axis
- PC2-4 capture real skill differentiation (big vs guard, efficiency, ball security)
- But PC2-4 don't predict minutes - only volume (PC1) matters at EYBL level
- Hand-crafted model (21.1% R²) slightly outperforms PCA model (18.7% R²)

**Interpretation:**
- EYBL coaches allocate minutes based on production volume, not player archetype
- Skill differentiation exists but doesn't drive minutes allocation
- The model is a valid mirror for understanding player types

## Workflow

**Build model:**
```bash
source venv/bin/activate
python run.py
```

**Validate model:**
```bash
python test.py
```

**Explore foundations:**
```bash
python tutorial.py all
```

**Explore PCA:**
```bash
python pca_explore.py
python pca_model.py all
```

## Visualization Philosophy

**Core principle:** These images are about ATTENTION.

- They must grab the user's attention
- Their content reflects the attention players receive from coaches, teammates, and opponents
- They will attract fans and scouts
- They must be created with attention (care and intention)

**Rules:**
1. **Maximum 3 configurations per view** - More than 3 players/charts dilutes engagement
2. **Averages as baseline** - League average shown as dotted gray line for context
3. **Cubic scaling** - Values raised to power of 3 (`val^3`) to make elite players visually pop

**Color Palette:**
- Balanced players: Green shades
- Specialists: Red/orange shades
- High Intangibles: Purple gradient
- League average: Gray dotted line

**Balance Definition:**
```
BalancedScore = Radar × (1 - CV)
CV = std(axes) / mean(axes)  # coefficient of variation
```
Rewards players who are good AND consistent across factors.

**Construction Standards:**
- Abbreviated axis labels: Off, Play, Def, Reb, Int
- Legend shows weight for validated intangibles: `"Player (w=0.X)"`
- White background, bold titles
- Figure size: 700×500 or 900×600
- Each player gets a distinct color

**Temporal Continuity (Historical Overlays):**

When showing player development across seasons:

| Year | Line Style | Width | Opacity | Purpose |
|------|------------|-------|---------|---------|
| Current | Solid | 2.5 | 100% | Primary focus |
| Prior | Dashed `--` | 2.0 | 60% | Recent context |
| 2 years ago | Dash-dot `-.` | 1.5 | 40% | Historical trend |

Color fading formula:
```
fadedColor = baseColor × fade + (1 - fade) × white
```

This maintains **continuity** (same player = same hue family) without sacrificing **symmetry** (consistent visual hierarchy across all players).

## Visualization Scripts

| Script | Purpose | Output |
|--------|---------|--------|
| `show.py` | Generate 5-axis radar charts | `figures/*.html` |

**Generated figures:**
- `top5_minutes.html` - Top 5 by playing time
- `top5_radar.html` - Top 5 by RadarAdaptive
- `archetypes.html` - Top offensive, defensive, overall
- `high_intangibles.html` - Players with validated high Int

## Statistical Notes

**Percentile Rank vs ECDF:**
- Code uses Percentile Rank = Average Rank / N (handles ties by averaging)
- Bounded 0-100, ordinal (magnitude-invariant), interpretable

**Position-agnostic:** All players ranked in one pool per season.

## Position Data

**Source:** Merged from `eybl_scraper` database (players + prospects tables) + KNN prediction for unlabeled players.

**Storage:** `data/eybl_positions_final.csv`
- `is_estimated`: 0 = known position (from source data), 1 = predicted by model

**Methodology:**
1. 461 players have known positions from external data
2. 253 players inferred via KNN classifier trained on labeled data
3. Features used: FGA, FTA, AST, TOV, STL, BLK, DRB, 3P, TRB
4. Distribution preserved: PG 33%, PF 22%, SF 19%, SG 14%, C 11%

**Educational visualization:** `figures/kmeans_education.html` shows cluster separation in 2D projections.

---

## NBA Model (Parallel Track)

The NBA model uses identical methodology to EYBL, enabling cross-league comparison.

### NBA Scripts

| Script | Purpose | Run |
|--------|---------|-----|
| `nba_run.py` | Build 4-axis model for NBA | `python nba_run.py` |
| `nba_show.py` | Generate NBA radar visualizations | `python nba_show.py` |
| `link_leagues.py` | Find EYBL→NBA player transitions | `python link_leagues.py` |

### NBA Data

**Location:** `data/nba/nba_stats_YYYY_regular.csv`

**Seasons:** 2012-13 to 2024-25 (13 seasons)

**Filtering:** G ≥ 10, MPG ≥ 10 (stricter than EYBL due to 82-game season)

**Output:** `nba_model_data.json`, `linked_players.json`

### NBA Model Performance

| Metric | EYBL | NBA |
|--------|------|-----|
| R² | 18.8% | **86.3%** |
| Radar↔MPG | 0.386 | **0.898** |
| Players | 714 | 5,700 |
| Seasons | 5 | 13 |

**Key insight:** NBA minutes are highly predictable from box scores (meritocratic). EYBL has more variance (development focus, coach preferences).

### Cross-League Linking

**Current matches:** 14 EYBL→NBA players identified via name matching.

**Valid matches:** Cooper Flagg, VJ Edgecombe, Gradey Dick, Jarace Walker, Matas Buzelis, etc.

**Known limitations:**
- Name collisions (different people with same name, e.g., "Andre Iguodala" in EYBL is not the NBA veteran)
- Need age/timeline validation for robust linking
- EYBL data is 2021-2026, so only recent draft classes overlap

**Translation effect:** Even elite EYBL players (90+ radar) drop in percentile rank at NBA level (typical: -10 to -20 points). This is expected—competition is stronger.

---

## Dual-Model Architecture

```
EYBL Track                     NBA Track
───────────                    ─────────
data/eybl_stats_2025.csv       data/nba/*.csv
         ↓                            ↓
    run.py                       nba_run.py
         ↓                            ↓
  model_data.json              nba_model_data.json
         ↓                            ↓
    show.py                      nba_show.py
         ↓                            ↓
  figures/*.html               figures/nba/*.html
         ╲                          ╱
          ╲──────────────────────────╱
                      ↓
             link_leagues.py
                      ↓
            linked_players.json
```

**Design principle:** Each league is self-contained (can run independently) but uses identical methodology for valid cross-league comparison.

**Future extensions:**
- College track (data exists in eybl_scraper database)
- Transition probability models (EYBL profile → NBA success)
- Development curve analysis (how do profiles change over career?)
