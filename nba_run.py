"""
NBA Radar Model - Build the 4-Axis Model (Parallel to EYBL)

Run: source venv/bin/activate && python nba_run.py

Builds the 4-axis radar model for NBA players:
  - 4 axes: Offensive, Playmaking, Defense, Rebounding
  - Per-season percentile ranking (same methodology as EYBL)

Data: 13 seasons (2013-2025) of regular season stats

Outputs model data to JSON for use by other scripts.
"""

import csv
import json
import os
import re
import numpy as np
from glob import glob

# =============================================================================
# SETTINGS
# =============================================================================

MIN_GAMES = 10  # NBA threshold higher than EYBL (82 game season)
MIN_MPG = 10    # Minimum minutes per game
DATA_DIR = 'data/nba'
OUTPUT_FILE = 'nba_model_data.json'


# =============================================================================
# CORE FUNCTIONS (same as EYBL)
# =============================================================================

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


def linear_regression(X, y):
    """OLS regression: y = Xb + e"""
    X = np.column_stack([np.ones(len(y)), X])
    coeffs, _, _, _ = np.linalg.lstsq(X, y, rcond=None)
    y_pred = X @ coeffs
    residuals = y - y_pred
    ss_res = np.sum(residuals**2)
    ss_tot = np.sum((y - np.mean(y))**2)
    r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
    return r2, coeffs, residuals, y_pred


def extract_season_from_filename(filepath):
    """Extract season year from filename like nba_stats_2024_regular.csv -> 2023-24"""
    match = re.search(r'nba_stats_(\d{4})_regular', filepath)
    if match:
        year = int(match.group(1))
        # NBA season 2024 means 2023-24 season
        return f"{year-1}-{str(year)[2:]}"
    return None


def safe_float(val, default=0.0):
    """Safely convert to float, handling empty strings and None."""
    if val is None or val == '' or val == 'nan':
        return default
    try:
        return float(val)
    except (ValueError, TypeError):
        return default


# =============================================================================
# MAIN
# =============================================================================

def main():
    print("=" * 75)
    print("  NBA RADAR: 4-Axis Model")
    print("=" * 75)
    print()

    # Load data from all regular season files
    print("LOADING DATA:")
    print("-" * 75)

    players = []
    files = sorted(glob(os.path.join(DATA_DIR, 'nba_stats_*_regular.csv')))

    for filepath in files:
        season = extract_season_from_filename(filepath)
        if not season:
            print(f"  Skipping (bad filename): {filepath}")
            continue

        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            season_count = 0

            for row in reader:
                g = safe_float(row.get('G', 0))
                mp = safe_float(row.get('MP', 0))  # Already per-game in NBA data

                if g < MIN_GAMES or mp < MIN_MPG:
                    continue

                # NBA stats are already per-game
                players.append({
                    'name': row['Player'],
                    'team': row.get('Team', ''),
                    'season': season,
                    'age': safe_float(row.get('Age', 0)),
                    'position': row.get('Pos', ''),
                    'games': int(g),
                    'mpg': mp,
                    # Per-game stats (already per-game in source)
                    'fga': safe_float(row.get('FGA', 0)),
                    'fta': safe_float(row.get('FTA', 0)),
                    'ast': safe_float(row.get('AST', 0)),
                    'tov': safe_float(row.get('TOV', 0)),
                    'stl': safe_float(row.get('STL', 0)),
                    'blk': safe_float(row.get('BLK', 0)),
                    'drb': safe_float(row.get('DRB', 0)),
                    'fg': safe_float(row.get('FG', 0)),
                    'ft': safe_float(row.get('FT', 0)),
                    '3p': safe_float(row.get('3P', 0)),
                    'trb': safe_float(row.get('TRB', 0)),
                    'orb': safe_float(row.get('ORB', 0)),
                })
                season_count += 1

        print(f"  {season}: {season_count} players")

    print(f"\n  Total: {len(players)} player-seasons")
    print()

    # Compute raw axis values (same formulas as EYBL)
    for p in players:
        p['raw_off'] = p['fga'] + 0.44 * p['fta']
        p['raw_play'] = p['ast'] - 0.5 * p['tov']
        p['raw_def'] = p['stl'] + p['blk']
        p['raw_reb'] = p['drb']

    # Compute percentile ranks (per-season)
    print("COMPUTING AXES (per-season percentile ranks):")
    print("-" * 75)

    seasons = sorted(set(p['season'] for p in players))
    for season in seasons:
        season_players = [p for p in players if p['season'] == season]
        n = len(season_players)

        raw_off = np.array([p['raw_off'] for p in season_players])
        raw_play = np.array([p['raw_play'] for p in season_players])
        raw_def = np.array([p['raw_def'] for p in season_players])
        raw_reb = np.array([p['raw_reb'] for p in season_players])

        pct_off = percentile_rank(raw_off)
        pct_play = percentile_rank(raw_play)
        pct_def = percentile_rank(raw_def)
        pct_reb = percentile_rank(raw_reb)

        for i, p in enumerate(season_players):
            p['off'] = pct_off[i]
            p['play'] = pct_play[i]
            p['def'] = pct_def[i]
            p['reb'] = pct_reb[i]
            p['radar'] = (p['off'] + p['play'] + p['def'] + p['reb']) / 4

        print(f"  {season}: {n} players")

    print()

    # Fit regression model
    print("FITTING REGRESSION:")
    print("-" * 75)

    mpg = np.array([p['mpg'] for p in players])
    off = np.array([p['off'] for p in players])
    play = np.array([p['play'] for p in players])
    def_ = np.array([p['def'] for p in players])
    reb = np.array([p['reb'] for p in players])
    radar = np.array([p['radar'] for p in players])

    X = np.column_stack([off, play, def_, reb])
    r2, coeffs, residuals, y_pred = linear_regression(X, mpg)

    for i, p in enumerate(players):
        p['predicted_mpg'] = y_pred[i]
        p['residual'] = residuals[i]

    print(f"  Model: MPG = {coeffs[0]:.2f} + {coeffs[1]:.4f}*Off + {coeffs[2]:.4f}*Play + {coeffs[3]:.4f}*Def + {coeffs[4]:.4f}*Reb")
    print(f"  R² = {r2*100:.1f}%")
    print(f"  Residual σ = {np.std(residuals):.2f} minutes")
    print()

    # Correlations
    r_radar = np.corrcoef(radar, mpg)[0, 1]
    r_off = np.corrcoef(off, mpg)[0, 1]
    r_play = np.corrcoef(play, mpg)[0, 1]
    r_def = np.corrcoef(def_, mpg)[0, 1]
    r_reb = np.corrcoef(reb, mpg)[0, 1]

    print("CORRELATIONS WITH MINUTES:")
    print("-" * 75)
    print(f"  Radar <-> MPG: {r_radar:.3f}")
    print(f"  Off   <-> MPG: {r_off:.3f}")
    print(f"  Play  <-> MPG: {r_play:.3f}")
    print(f"  Def   <-> MPG: {r_def:.3f}")
    print(f"  Reb   <-> MPG: {r_reb:.3f}")
    print()

    # Save model data
    model_data = {
        'league': 'NBA',
        'settings': {
            'min_games': MIN_GAMES,
            'min_mpg': MIN_MPG,
            'data_dir': DATA_DIR,
        },
        'model': {
            'coefficients': {
                'intercept': coeffs[0],
                'offensive': coeffs[1],
                'playmaking': coeffs[2],
                'defense': coeffs[3],
                'rebounding': coeffs[4],
            },
            'r2': r2,
            'residual_std': float(np.std(residuals)),
            'correlations': {
                'radar': r_radar,
                'offensive': r_off,
                'playmaking': r_play,
                'defense': r_def,
                'rebounding': r_reb,
            },
        },
        'players': players,
        'n_players': len(players),
        'seasons': seasons,
    }

    with open(OUTPUT_FILE, 'w') as f:
        json.dump(model_data, f, indent=2)

    print(f"SAVED: {OUTPUT_FILE}")
    print()

    # Summary
    print("=" * 75)
    print("  NBA RADAR: 4-Axis Model Complete")
    print("=" * 75)
    print()
    print("AXES (same formulas as EYBL):")
    print("  1. Offensive   = PctRank(FGA + 0.44*FTA)")
    print("  2. Playmaking  = PctRank(AST - 0.5*TOV)")
    print("  3. Defense     = PctRank(STL + BLK)")
    print("  4. Rebounding  = PctRank(DRB)")
    print()
    print(f"PLAYERS: {len(players)} across {len(seasons)} seasons")
    print(f"SEASONS: {seasons[0]} to {seasons[-1]}")
    print()

    return model_data


if __name__ == '__main__':
    main()
