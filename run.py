"""
EYBL Radar Model - Build the 5-Axis Model with Intangibles

Run: source venv/bin/activate && python run.py

Builds the 5-axis radar model for EYBL players:
  - 4 base axes: Offensive, Playmaking, Defense, Rebounding
  - 5th axis: Intangibles (validated residuals across seasons)

Intangibles validation:
  - Residual alone is NOT an intangible (could be noise)
  - Intangible requires: current residual same sign as prior year residual
  - Adaptive weight based on residual magnitude relative to σ
  - Unvalidated players get neutral Int = 50

Outputs model data to JSON for use by other scripts.
"""

import csv
import json
import numpy as np

# =============================================================================
# SETTINGS
# =============================================================================

MIN_GAMES = 2
MIN_MPG = 0  # Set to 5 for stricter filtering
DATA_FILE = 'data/eybl_stats_2025.csv'
OUTPUT_FILE = 'model_data.json'


# =============================================================================
# CORE FUNCTIONS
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


# =============================================================================
# MAIN
# =============================================================================

def main():
    print("=" * 75)
    print("  EYBL RADAR: 4-Axis Model")
    print("=" * 75)
    print()

    # Load data
    print("LOADING DATA:")
    print("-" * 75)

    players = []
    with open(DATA_FILE, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            g = int(row['G'])
            mp = float(row['MP'])  # Already per-game in source data
            mpg = mp  # DO NOT divide by G - MP is already MPG

            if g < MIN_GAMES or mpg < MIN_MPG:
                continue

            players.append({
                'name': row['Player'],
                'team': row['Team'],
                'season': row['Season'],
                'class_year': row.get('ClassYear', ''),
                'games': g,
                'mpg': mpg,
                # Per-game stats
                'fga': int(row['FGA']) / g,
                'fta': int(row['FTA']) / g,
                'ast': int(row['AST']) / g,
                'tov': int(row['TOV']) / g,
                'stl': int(row['STL']) / g,
                'blk': int(row['BLK']) / g,
                'drb': int(row['DRB']) / g,
                'fg': int(row['FG']) / g,
                'ft': int(row['FT']) / g,
                '3p': int(row['3P']) / g,
                'trb': int(row['TRB']) / g,
            })

    print(f"  Loaded: {DATA_FILE}")
    print(f"  Filtered: G >= {MIN_GAMES}, MPG >= {MIN_MPG}")
    print(f"  Players: {len(players)}")
    print()

    # Compute raw axis values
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

    # =========================================================================
    # COMPUTE INTANGIBLES (5th Axis) - Validated residuals across seasons
    # =========================================================================
    print("COMPUTING INTANGIBLES (5th Axis):")
    print("-" * 75)

    def clean_name(name):
        """Normalize player name for matching across seasons."""
        name = name.lower().strip()
        if '\\' in name:
            name = name.split('\\')[0]
        return name

    def get_season_order(season):
        """Convert season string to sortable value (e.g., '2024-25' -> 2024)."""
        return int(season.split('-')[0])

    # Group players by season
    players_by_season = {}
    for p in players:
        s = p['season']
        if s not in players_by_season:
            players_by_season[s] = []
        players_by_season[s].append(p)

    # Sort seasons chronologically
    sorted_seasons = sorted(seasons, key=get_season_order)

    # For each season (except first), compute intangibles by comparing to prior
    total_with_prior = 0
    total_sign_agree = 0

    for i, season in enumerate(sorted_seasons):
        season_players = players_by_season[season]
        n_season = len(season_players)

        if i == 0:
            # First season: no prior data, all get neutral intangibles
            for p in season_players:
                p['has_prior'] = False
                p['prior_residual'] = None
                p['sign_agree'] = False
                p['weight'] = 0.0
                p['int'] = 50.0  # Neutral
            print(f"  {season}: {n_season} players (first season, all Int=50)")
            continue

        # Get prior season
        prior_season = sorted_seasons[i - 1]
        prior_players = players_by_season[prior_season]

        # Build lookup by cleaned name
        prior_by_name = {}
        for p in prior_players:
            cname = clean_name(p['name'])
            prior_by_name[cname] = p

        # Compute σ for current and prior season residuals
        current_residuals = np.array([p['residual'] for p in season_players])
        prior_residuals_all = np.array([p['residual'] for p in prior_players])
        sigma_current = np.std(current_residuals)
        sigma_prior = np.std(prior_residuals_all)

        # Match players and compute intangibles
        n_with_prior = 0
        n_sign_agree = 0

        for p in season_players:
            cname = clean_name(p['name'])

            if cname in prior_by_name:
                prior_p = prior_by_name[cname]
                prior_resid = prior_p['residual']
                current_resid = p['residual']

                p['has_prior'] = True
                p['prior_residual'] = prior_resid
                n_with_prior += 1

                # Sign agreement check
                sign_agree = (prior_resid > 0 and current_resid > 0) or \
                             (prior_resid < 0 and current_resid < 0)
                p['sign_agree'] = sign_agree

                if sign_agree:
                    n_sign_agree += 1
                    # Adaptive weight: average of normalized magnitudes
                    w = (abs(prior_resid) / sigma_prior + abs(current_resid) / sigma_current) / 2
                    p['weight'] = min(1.0, w)
                else:
                    p['weight'] = 0.0
            else:
                # No prior data
                p['has_prior'] = False
                p['prior_residual'] = None
                p['sign_agree'] = False
                p['weight'] = 0.0

        # Compute Int = percentile_rank(current_residual) for this season
        # Then apply: validated players keep their rank, others get 50
        int_raw = percentile_rank(current_residuals)
        for j, p in enumerate(season_players):
            if p['weight'] > 0:
                p['int'] = int_raw[j]
            else:
                p['int'] = 50.0  # Neutral for unvalidated

        total_with_prior += n_with_prior
        total_sign_agree += n_sign_agree

        pct_prior = n_with_prior / n_season * 100
        pct_agree = n_sign_agree / n_with_prior * 100 if n_with_prior > 0 else 0
        print(f"  {season}: {n_season} players, {n_with_prior} with prior ({pct_prior:.0f}%), {n_sign_agree} sign agree ({pct_agree:.0f}%)")

    print()

    # Compute Radar5 and RadarAdaptive
    for p in players:
        p['radar4'] = p['radar']  # Original 4-axis radar
        p['radar5'] = (p['off'] + p['play'] + p['def'] + p['reb'] + p['int']) / 5
        p['radar_adaptive'] = (1 - p['weight']) * p['radar4'] + p['weight'] * p['radar5']

    # Correlations for 5-axis
    int_arr = np.array([p['int'] for p in players])
    radar5 = np.array([p['radar5'] for p in players])
    radar_adaptive = np.array([p['radar_adaptive'] for p in players])

    r_int = np.corrcoef(int_arr, mpg)[0, 1]
    r_radar5 = np.corrcoef(radar5, mpg)[0, 1]
    r_adaptive = np.corrcoef(radar_adaptive, mpg)[0, 1]

    # Correlations (4-axis)
    r_radar = np.corrcoef(radar, mpg)[0, 1]
    r_off = np.corrcoef(off, mpg)[0, 1]
    r_play = np.corrcoef(play, mpg)[0, 1]
    r_def = np.corrcoef(def_, mpg)[0, 1]
    r_reb = np.corrcoef(reb, mpg)[0, 1]

    print("CORRELATIONS WITH MINUTES:")
    print("-" * 75)
    print(f"  Radar4 <-> MPG: {r_radar:.3f}")
    print(f"  Radar5 <-> MPG: {r_radar5:.3f}")
    print(f"  RadarAdaptive <-> MPG: {r_adaptive:.3f}")
    print(f"  Off   <-> MPG: {r_off:.3f}")
    print(f"  Play  <-> MPG: {r_play:.3f}")
    print(f"  Def   <-> MPG: {r_def:.3f}")
    print(f"  Reb   <-> MPG: {r_reb:.3f}")
    print(f"  Int   <-> MPG: {r_int:.3f}")
    print()

    # Save model data
    model_data = {
        'settings': {
            'min_games': MIN_GAMES,
            'min_mpg': MIN_MPG,
            'data_file': DATA_FILE,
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
                'radar5': r_radar5,
                'radar_adaptive': r_adaptive,
                'offensive': r_off,
                'playmaking': r_play,
                'defense': r_def,
                'rebounding': r_reb,
                'intangibles': r_int,
            },
        },
        'intangibles': {
            'total_with_prior': total_with_prior,
            'total_sign_agree': total_sign_agree,
        },
        'players': players,
        'n_players': len(players),
        'seasons': seasons,
    }

    # Clean up player data for JSON (remove internal fields, convert numpy types)
    for p in players:
        if 'prior_residual' in p:
            del p['prior_residual']
        # Convert numpy bools to Python bools for JSON serialization
        if 'has_prior' in p:
            p['has_prior'] = bool(p['has_prior'])
        if 'sign_agree' in p:
            p['sign_agree'] = bool(p['sign_agree'])

    with open(OUTPUT_FILE, 'w') as f:
        json.dump(model_data, f, indent=2)

    print(f"SAVED: {OUTPUT_FILE}")
    print()

    # Summary
    print("=" * 75)
    print("  EYBL RADAR: 5-Axis Model Complete")
    print("=" * 75)
    print()
    print("AXES:")
    print("  1. Offensive   = PctRank(FGA + 0.44*FTA)")
    print("  2. Playmaking  = PctRank(AST - 0.5*TOV)")
    print("  3. Defense     = PctRank(STL + BLK)")
    print("  4. Rebounding  = PctRank(DRB)")
    print("  5. Intangibles = PctRank(residual) if validated, else 50")
    print()
    print("INTANGIBLES FORMULA:")
    print("  sign_agree = (prior > 0 & current > 0) | (prior < 0 & current < 0)")
    print("  weight = (|prior|/σ_prior + |current|/σ_current) / 2, capped at 1")
    print("  Int = PctRank(residual) if sign_agree else 50 (neutral)")
    print("  RadarAdaptive = (1-weight)*Radar4 + weight*Radar5")
    print()
    print(f"PLAYERS: {len(players)} across {len(seasons)} seasons")
    print()

    return model_data


if __name__ == '__main__':
    main()
