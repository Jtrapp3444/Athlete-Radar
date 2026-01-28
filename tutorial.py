"""
EYBL Radar Model - Tutorial & Statistical Foundations

Run: source venv/bin/activate && python tutorial.py [section]

Sections:
  1 or ranking    - Ranking methodologies (ordinal, percentile, z-score)
  2 or axes       - The 4-axis model construction
  3 or regression - Linear regression and coefficients
  4 or profiles   - Player profile predictions
  5 or compare    - EYBL vs NBA comparison
  all             - Run all sections
"""

import csv
import sys
import numpy as np


# =============================================================================
# CORE FUNCTIONS
# =============================================================================

def percentile_rank(x):
    """
    Percentile Rank = Average Rank / N

    NOT the same as true ECDF (which is # ≤ x / N).
    Handles ties by averaging their ordinal positions.
    """
    x = np.array(x)
    n = len(x)
    if n == 0:
        return np.array([])
    order = x.argsort()
    ranks = np.empty_like(order, dtype=float)
    ranks[order] = np.arange(n)
    for i in range(n):
        val = x[i]
        mask = x == val
        ranks[i] = ranks[mask].mean()
    return (ranks + 1) / n


def linear_regression(X, y):
    """OLS regression: y = Xβ + ε"""
    X = np.column_stack([np.ones(len(y)), X])
    coeffs, _, _, _ = np.linalg.lstsq(X, y, rcond=None)
    y_pred = X @ coeffs
    residuals = y - y_pred
    ss_res = np.sum(residuals**2)
    ss_tot = np.sum((y - np.mean(y))**2)
    r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
    return r2, coeffs, residuals


# =============================================================================
# SECTION 1: RANKING METHODOLOGIES
# =============================================================================

def section_ranking():
    print("=" * 75)
    print("  SECTION 1: RANKING METHODOLOGIES")
    print("=" * 75)

    # Sample data with outliers
    points = np.array([2, 8, 10, 12, 14, 16, 18, 20, 45, 100])
    n = len(points)

    # Z-Score
    mean, std = np.mean(points), np.std(points, ddof=0)
    zscore = (points - mean) / std

    # Percentile Rank
    pct = percentile_rank(points) * 100

    print(f"\n  Sample: {[int(p) for p in points]}")
    print(f"  Mean = {mean:.1f}, Std = {std:.1f}")

    print(f"\n  {'Points':>6} │ {'Z-Score':>10} │ {'Pct Rank':>10}")
    print("  " + "─" * 35)
    for i in range(n):
        print(f"  {points[i]:>6} │ {zscore[i]:>+10.2f} │ {pct[i]:>10.0f}")

    print("""
  KEY INSIGHT:

  Z-Score preserves magnitude:
    • 100 pts is +2.75σ (extreme outlier)

  Percentile Rank is ordinal:
    • 100 pts is just "10th of 10" = 100th percentile
    • The +55 point jump from 45→100 becomes just one rank step

  We use Percentile Rank because:
    1. Outliers don't distort the scale
    2. Different axes become comparable (FGA vs STL)
    3. Bounded 0-100, easy to interpret
    """)


# =============================================================================
# SECTION 2: THE 4-AXIS MODEL
# =============================================================================

def section_axes():
    print("=" * 75)
    print("  SECTION 2: THE 4-AXIS MODEL")
    print("=" * 75)

    print("""
  THE FOUR AXES:

  ┌─────────────┬─────────────────────────┬──────────────────────────┐
  │ Axis        │ Formula                 │ What it measures         │
  ├─────────────┼─────────────────────────┼──────────────────────────┤
  │ Offensive   │ FGA + 0.44 × FTA        │ Shot volume / usage      │
  │ Playmaking  │ AST - 0.5 × TOV         │ Net creation ability     │
  │ Defense     │ STL + BLK               │ Active disruption        │
  │ Rebounding  │ DRB                     │ Defensive boards         │
  └─────────────┴─────────────────────────┴──────────────────────────┘

  WHY THESE FORMULAS:

  Offensive = FGA + 0.44 × FTA
    • FGA = field goal attempts (primary scoring permission)
    • 0.44 × FTA = free throws take ~0.44 possessions on average
    • Measures: "How much does the offense run through this player?"

  Playmaking = AST - 0.5 × TOV
    • AST = assists (successful creation)
    • -0.5 × TOV = turnover penalty (half-weighted, some are "good risks")
    • Measures: "Net creation ability"

  Defense = STL + BLK
    • STL = steals (perimeter disruption)
    • BLK = blocks (rim protection)
    • Measures: "Active defense" (misses effort, positioning, communication)

  Rebounding = DRB
    • Only defensive rebounds (offensive are position-dependent)
    • Measures: "Board contribution"

  COMPUTATION FLOW:

    Raw Stats (totals)
         ↓
    Per-Game Rates (÷ games played)
         ↓
    Axis Formulas (combine related stats)
         ↓
    Percentile Rank per Season (0-100)
         ↓
    Radar Score = average of 4 axes
    """)

    # Example calculation
    print("  EXAMPLE CALCULATION:")
    print("  " + "─" * 40)
    print("  Player: 10 games, 80 FGA, 30 FTA, 25 AST, 15 TOV")
    print()
    fga, fta, ast, tov, g = 80, 30, 25, 15, 10
    fga_pg = fga / g
    fta_pg = fta / g
    ast_pg = ast / g
    tov_pg = tov / g
    raw_off = fga_pg + 0.44 * fta_pg
    raw_play = ast_pg - 0.5 * tov_pg
    print(f"  Per-game: FGA={fga_pg:.1f}, FTA={fta_pg:.1f}, AST={ast_pg:.1f}, TOV={tov_pg:.1f}")
    print(f"  Raw Offensive  = {fga_pg:.1f} + 0.44×{fta_pg:.1f} = {raw_off:.2f}")
    print(f"  Raw Playmaking = {ast_pg:.1f} - 0.5×{tov_pg:.1f} = {raw_play:.2f}")
    print()
    print("  Then: Percentile Rank within season → 0-100 scale")
    print()


# =============================================================================
# SECTION 3: LINEAR REGRESSION
# =============================================================================

def section_regression():
    print("=" * 75)
    print("  SECTION 3: LINEAR REGRESSION")
    print("=" * 75)

    print("""
  THE MODEL:

    Minutes = β₀ + β₁×Off% + β₂×Play% + β₃×Def% + β₄×Reb% + ε

  From our EYBL data:

    Minutes = 5.4 + 0.175×Off% + 0.027×Play% + 0.020×Def% + 0.045×Reb%

  INTERPRETING COEFFICIENTS:

    β₀ = 5.4    Baseline minutes (when all axes = 0)
    β₁ = 0.175  +0.175 min per offensive percentile point
    β₂ = 0.027  +0.027 min per playmaking percentile point
    β₃ = 0.020  +0.020 min per defense percentile point
    β₄ = 0.045  +0.045 min per rebounding percentile point

  IMPACT OF 50th → 99th PERCENTILE:

    Offensive:   49 × 0.175 = +8.6 minutes
    Rebounding:  49 × 0.045 = +2.2 minutes
    Playmaking:  49 × 0.027 = +1.3 minutes
    Defense:     49 × 0.020 = +1.0 minutes

  R² = 0.833 (83.3%)

    The model explains 83.3% of the variance in minutes.
    The remaining 16.7% is unexplained (intangibles, coach preference, etc.)

  KEY INSIGHT:

    Offense coefficient (0.175) is 8.8× larger than Defense (0.020).
    In EYBL, scoring dominates minutes allocation.
    """)


# =============================================================================
# SECTION 4: PLAYER PROFILES
# =============================================================================

def section_profiles():
    print("=" * 75)
    print("  SECTION 4: PLAYER PROFILE PREDICTIONS")
    print("=" * 75)

    def predict(off, play, defense, reb):
        return 5.4 + 0.175*off + 0.027*play + 0.020*defense + 0.045*reb

    profiles = [
        ("Average (50/50/50/50)", 50, 50, 50, 50),
        ("Elite scorer (99/50/50/50)", 99, 50, 50, 50),
        ("Elite defender (50/50/99/50)", 50, 50, 99, 50),
        ("Elite rebounder (50/50/50/99)", 50, 50, 50, 99),
        ("Elite playmaker (50/99/50/50)", 50, 99, 50, 50),
        ("All-around star (90/90/90/90)", 90, 90, 90, 90),
        ("Offensive star (99/80/40/50)", 99, 80, 40, 50),
        ("Defensive anchor (40/50/99/90)", 40, 50, 99, 90),
    ]

    baseline = predict(50, 50, 50, 50)

    print(f"\n  {'Profile':<35} {'Off':>5} {'Play':>5} {'Def':>5} {'Reb':>5} │ {'Min':>6} {'Δ':>6}")
    print("  " + "─" * 75)

    for name, off, play, defense, reb in profiles:
        mp = predict(off, play, defense, reb)
        diff = mp - baseline
        diff_str = f"+{diff:.1f}" if diff > 0 else f"{diff:.1f}"
        print(f"  {name:<35} {off:>5} {play:>5} {defense:>5} {reb:>5} │ {mp:>6.1f} {diff_str:>6}")

    print("""
  OBSERVATIONS:

    • Elite scorer gets +8.6 min over average
    • Elite defender gets only +1.0 min over average
    • To match an elite scorer, a defender needs elite rebounding too
    • The all-around star (90/90/90/90) gets the most minutes
    """)


# =============================================================================
# SECTION 5: EYBL vs NBA
# =============================================================================

def section_compare():
    print("=" * 75)
    print("  SECTION 5: EYBL vs NBA COMPARISON")
    print("=" * 75)

    print("""
  ┌──────────────────────────┬────────────┬────────────────┐
  │ Metric                   │ EYBL       │ NBA (expected) │
  ├──────────────────────────┼────────────┼────────────────┤
  │ R²                       │ 83.3%      │ 55-70%         │
  │ Radar↔Minutes corr       │ 0.870      │ ~0.75          │
  │ Offense↔Minutes corr     │ 0.895      │ 0.75-0.85      │
  │ Defense↔Minutes corr     │ 0.618      │ 0.40-0.55      │
  │ Offense/Defense ratio    │ 8.8×       │ ~2-3×          │
  │ Residual σ               │ 3.0 min    │ 4-5 min        │
  └──────────────────────────┴────────────┴────────────────┘

  INTERPRETATION:

  EYBL (High School):
    • Box score stats explain 83% of minutes (very high)
    • Offense dominates 8.8× over defense
    • "Score points, get minutes" - one-dimensional
    • Less room for intangibles

  NBA:
    • Box score stats explain only 55-70% of minutes
    • Defense, leadership, IQ matter more
    • Multi-dimensional player valuation
    • Intangibles (spacing, coachability) explain more variance

  WHY THE DIFFERENCE:

    1. High school coaches may have simpler evaluation criteria
    2. NBA teams have advanced analytics beyond box score
    3. NBA values defense and team play more
    4. Youth basketball rewards individual production
    5. NBA minutes affected by load management, matchups, etc.
    """)


# =============================================================================
# MAIN
# =============================================================================

def main():
    sections = {
        '1': section_ranking,
        'ranking': section_ranking,
        '2': section_axes,
        'axes': section_axes,
        '3': section_regression,
        'regression': section_regression,
        '4': section_profiles,
        'profiles': section_profiles,
        '5': section_compare,
        'compare': section_compare,
    }

    if len(sys.argv) < 2:
        print(__doc__)
        print("  Available sections:")
        print("    1/ranking   - Ranking methodologies")
        print("    2/axes      - The 4-axis model")
        print("    3/regression - Linear regression")
        print("    4/profiles  - Player predictions")
        print("    5/compare   - EYBL vs NBA")
        print("    all         - Run all sections")
        return

    arg = sys.argv[1].lower()

    if arg == 'all':
        for func in [section_ranking, section_axes, section_regression,
                     section_profiles, section_compare]:
            func()
            print("\n")
    elif arg in sections:
        sections[arg]()
    else:
        print(f"Unknown section: {arg}")
        print("Use: 1, 2, 3, 4, 5, ranking, axes, regression, profiles, compare, or all")


if __name__ == '__main__':
    main()
