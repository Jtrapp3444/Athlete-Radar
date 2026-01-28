"""
Compare 4-Factor vs 5-Factor Models

Tests whether the 5-factor pentagon model from eybl_scraper
works better than our 4-factor radar model.

"Better" = higher correlation with minutes (MPG)
"""

import csv
import numpy as np

# =============================================================================
# SETTINGS
# =============================================================================

DATA_FILE = 'data/eybl_full_stats.csv'
MIN_GAMES = 3  # Match the 5-factor model's threshold


def percentile_rank(x):
    """Percentile Rank = Average Rank / N (0-100 scale)"""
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
    return (ranks + 1) / n * 100


def inverse_percentile_rank(x):
    """Inverse percentile (lower value = higher rank)"""
    return 100 - percentile_rank(x) + (100 / len(x))


def linear_regression(X, y):
    """OLS regression: y = Xb + e"""
    X = np.column_stack([np.ones(len(y)), X])
    coeffs, _, _, _ = np.linalg.lstsq(X, y, rcond=None)
    y_pred = X @ coeffs
    residuals = y - y_pred
    ss_res = np.sum(residuals**2)
    ss_tot = np.sum((y - np.mean(y))**2)
    r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
    return r2, coeffs


def main():
    print("=" * 75)
    print("  4-FACTOR vs 5-FACTOR MODEL COMPARISON")
    print("=" * 75)
    print()

    # Load data
    players = []
    with open(DATA_FILE, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                g = int(row['games_played'])
                mpg = float(row['boxscore_minutes_per_game'] or 0)

                if g < MIN_GAMES or mpg < 5:
                    continue

                # Get raw stats (handle missing values)
                def get_float(key, default=0.0):
                    val = row.get(key, '')
                    if val == '' or val is None:
                        return default
                    try:
                        return float(val)
                    except:
                        return default

                players.append({
                    'name': row['player_name'],
                    'team': row['team_name'],
                    'season': row['stats_season'],
                    'games': g,
                    'mpg': mpg,
                    # Per-game stats
                    'ppg': get_float('points_per_game'),
                    'fga': get_float('field_goals_attempted') / g if g > 0 else 0,
                    'fgm': get_float('field_goals_made') / g if g > 0 else 0,
                    'fg_pct': get_float('field_goal_percentage') * 100,  # Convert to 0-100
                    'fta': get_float('free_throws_attempted') / g if g > 0 else 0,
                    'three_pa': get_float('three_pointers_attempted') / g if g > 0 else 0,
                    'three_pct': get_float('three_point_percentage') * 100,
                    'orb': get_float('offensive_rebounds') / g if g > 0 else 0,
                    'drb': get_float('defensive_rebounds') / g if g > 0 else 0,
                    'ast': get_float('assists') / g if g > 0 else 0,
                    'tov': get_float('turnovers') / g if g > 0 else 0,
                    'stl': get_float('steals') / g if g > 0 else 0,
                    'blk': get_float('blocks') / g if g > 0 else 0,
                })
            except (ValueError, KeyError) as e:
                continue

    print(f"Loaded {len(players)} players (G >= {MIN_GAMES}, MPG >= 5)")
    print()

    # ==========================================================================
    # 4-FACTOR MODEL (Our current approach)
    # ==========================================================================
    print("4-FACTOR MODEL (Current):")
    print("-" * 75)
    print("  Axes: Offensive, Playmaking, Defense, Rebounding")
    print("  All axes weighted equally (25% each)")
    print()

    # Compute raw axis values
    for p in players:
        p['raw_off_4'] = p['fga'] + 0.44 * p['fta']
        p['raw_play_4'] = p['ast'] - 0.5 * p['tov']
        p['raw_def_4'] = p['stl'] + p['blk']
        p['raw_reb_4'] = p['drb']

    # Percentile rank (pooled across all seasons for simplicity)
    raw_off = np.array([p['raw_off_4'] for p in players])
    raw_play = np.array([p['raw_play_4'] for p in players])
    raw_def = np.array([p['raw_def_4'] for p in players])
    raw_reb = np.array([p['raw_reb_4'] for p in players])

    pct_off = percentile_rank(raw_off)
    pct_play = percentile_rank(raw_play)
    pct_def = percentile_rank(raw_def)
    pct_reb = percentile_rank(raw_reb)

    for i, p in enumerate(players):
        p['off_4'] = pct_off[i]
        p['play_4'] = pct_play[i]
        p['def_4'] = pct_def[i]
        p['reb_4'] = pct_reb[i]
        p['radar_4'] = (p['off_4'] + p['play_4'] + p['def_4'] + p['reb_4']) / 4

    # Correlations with MPG
    mpg = np.array([p['mpg'] for p in players])
    radar_4 = np.array([p['radar_4'] for p in players])

    r_radar_4 = np.corrcoef(radar_4, mpg)[0, 1]
    r_off_4 = np.corrcoef(pct_off, mpg)[0, 1]
    r_play_4 = np.corrcoef(pct_play, mpg)[0, 1]
    r_def_4 = np.corrcoef(pct_def, mpg)[0, 1]
    r_reb_4 = np.corrcoef(pct_reb, mpg)[0, 1]

    # R² from regression
    X_4 = np.column_stack([pct_off, pct_play, pct_def, pct_reb])
    r2_4, _ = linear_regression(X_4, mpg)

    print(f"  Radar <-> MPG: r = {r_radar_4:.4f}")
    print(f"  R² (regression): {r2_4*100:.2f}%")
    print()
    print(f"  Axis correlations with MPG:")
    print(f"    Offensive:   {r_off_4:.4f}")
    print(f"    Playmaking:  {r_play_4:.4f}")
    print(f"    Defense:     {r_def_4:.4f}")
    print(f"    Rebounding:  {r_reb_4:.4f}")
    print()

    # ==========================================================================
    # 5-FACTOR MODEL (Pentagon from eybl_scraper)
    # ==========================================================================
    print("5-FACTOR MODEL (Pentagon):")
    print("-" * 75)
    print("  Axes: Skill/Scoring(45%), Hustle(18%), Playmaking(17%), Spacing(10%), Defense(10%)")
    print()

    # Compute raw values for 5-factor
    # Game Score approximation: PTS + 0.4*FG - 0.7*FGA - 0.4*(FTA-FT) + 0.7*ORB + 0.3*DRB + STL + 0.7*AST + 0.7*BLK - 0.4*PF - TOV
    # Simplified: use PPG as main driver since we don't have PF

    for p in players:
        # DSI = (STL + BLK) per 40 minutes
        p['dsi'] = (p['stl'] + p['blk']) * (40 / p['mpg']) if p['mpg'] > 0 else 0

    # Percentile ranks for 5-factor components
    ppg_arr = np.array([p['ppg'] for p in players])
    fg_pct_arr = np.array([p['fg_pct'] for p in players])
    three_pct_arr = np.array([p['three_pct'] for p in players])
    three_pa_arr = np.array([p['three_pa'] for p in players])
    orb_arr = np.array([p['orb'] for p in players])
    blk_arr = np.array([p['blk'] for p in players])
    ast_arr = np.array([p['ast'] for p in players])
    tov_arr = np.array([p['tov'] for p in players])
    dsi_arr = np.array([p['dsi'] for p in players])

    pct_ppg = percentile_rank(ppg_arr)
    pct_fg = percentile_rank(fg_pct_arr)
    pct_3pct = percentile_rank(three_pct_arr)
    pct_3pa = percentile_rank(three_pa_arr)
    pct_orb = percentile_rank(orb_arr)
    pct_blk = percentile_rank(blk_arr)
    pct_ast = percentile_rank(ast_arr)
    pct_tov = inverse_percentile_rank(tov_arr)  # Lower is better
    pct_dsi = percentile_rank(dsi_arr)

    # Build 5 factors
    for i, p in enumerate(players):
        # 1. Skill/Scoring (45%): 60% PPG + 25% PPG + 15% FG%
        #    (They use Game Score but we'll use PPG as proxy)
        p['skill_5'] = 0.85 * pct_ppg[i] + 0.15 * pct_fg[i]

        # 2. Shooting/Spacing (10%): 55% 3P% + 45% 3PA
        p['spacing_5'] = 0.55 * pct_3pct[i] + 0.45 * pct_3pa[i]

        # 3. Around the Rim/Hustle (18%): 45% ORB + 35% BLK + 20% FG%
        p['hustle_5'] = 0.45 * pct_orb[i] + 0.35 * pct_blk[i] + 0.20 * pct_fg[i]

        # 4. Defense (10%): DSI
        p['def_5'] = pct_dsi[i]

        # 5. Playmaking (17%): 60% AST + 40% (low TOV)
        p['play_5'] = 0.60 * pct_ast[i] + 0.40 * pct_tov[i]

        # Weighted composite
        p['radar_5'] = (
            0.45 * p['skill_5'] +
            0.10 * p['spacing_5'] +
            0.18 * p['hustle_5'] +
            0.10 * p['def_5'] +
            0.17 * p['play_5']
        )

    # Correlations with MPG
    skill_5 = np.array([p['skill_5'] for p in players])
    spacing_5 = np.array([p['spacing_5'] for p in players])
    hustle_5 = np.array([p['hustle_5'] for p in players])
    def_5 = np.array([p['def_5'] for p in players])
    play_5 = np.array([p['play_5'] for p in players])
    radar_5 = np.array([p['radar_5'] for p in players])

    r_radar_5 = np.corrcoef(radar_5, mpg)[0, 1]
    r_skill_5 = np.corrcoef(skill_5, mpg)[0, 1]
    r_spacing_5 = np.corrcoef(spacing_5, mpg)[0, 1]
    r_hustle_5 = np.corrcoef(hustle_5, mpg)[0, 1]
    r_def_5 = np.corrcoef(def_5, mpg)[0, 1]
    r_play_5 = np.corrcoef(play_5, mpg)[0, 1]

    # R² from regression
    X_5 = np.column_stack([skill_5, spacing_5, hustle_5, def_5, play_5])
    r2_5, coeffs_5 = linear_regression(X_5, mpg)

    print(f"  Pentagon <-> MPG: r = {r_radar_5:.4f}")
    print(f"  R² (regression): {r2_5*100:.2f}%")
    print()
    print(f"  Factor correlations with MPG:")
    print(f"    Skill/Scoring (45%):  {r_skill_5:.4f}")
    print(f"    Hustle (18%):         {r_hustle_5:.4f}")
    print(f"    Playmaking (17%):     {r_play_5:.4f}")
    print(f"    Spacing (10%):        {r_spacing_5:.4f}")
    print(f"    Defense (10%):        {r_def_5:.4f}")
    print()

    # ==========================================================================
    # COMPARISON
    # ==========================================================================
    print("=" * 75)
    print("  COMPARISON SUMMARY")
    print("=" * 75)
    print()

    print(f"  {'Metric':<25} {'4-Factor':<15} {'5-Factor':<15} {'Winner':<10}")
    print(f"  {'-'*25} {'-'*15} {'-'*15} {'-'*10}")

    # Composite correlation
    winner_r = "5-Factor" if r_radar_5 > r_radar_4 else "4-Factor"
    print(f"  {'Composite <-> MPG (r)':<25} {r_radar_4:<15.4f} {r_radar_5:<15.4f} {winner_r:<10}")

    # R²
    winner_r2 = "5-Factor" if r2_5 > r2_4 else "4-Factor"
    print(f"  {'R² (regression)':<25} {r2_4*100:<14.2f}% {r2_5*100:<14.2f}% {winner_r2:<10}")

    print()

    # Interpretation
    diff_r = abs(r_radar_5 - r_radar_4)
    diff_r2 = abs(r2_5 - r2_4) * 100

    if diff_r < 0.02 and diff_r2 < 2:
        print("  VERDICT: Models are roughly equivalent.")
        print("           The 5-factor's heavy scoring weight doesn't add much.")
    elif r_radar_5 > r_radar_4:
        print("  VERDICT: 5-Factor model performs better.")
        print(f"           Gains {diff_r:.4f} in correlation, {diff_r2:.2f}% in R²")
    else:
        print("  VERDICT: 4-Factor model performs better.")
        print(f"           Simpler model with equal weights works as well or better.")

    print()

    # Key insight
    print("KEY INSIGHT:")
    print("-" * 75)
    print(f"  The 5-factor model weights Skill/Scoring at 45%.")
    print(f"  Our 4-factor model weights Offensive at 25%.")
    print()
    print(f"  Skill/Scoring correlation: {r_skill_5:.4f}")
    print(f"  Offensive correlation:     {r_off_4:.4f}")
    print()
    if r_skill_5 > r_off_4:
        print("  The 5-factor's Skill/Scoring (PPG + FG%) captures more")
        print("  than our simple volume measure (FGA + 0.44*FTA).")
    else:
        print("  Our simple volume measure works as well as their")
        print("  more complex Skill/Scoring composite.")
    print()


if __name__ == '__main__':
    main()
