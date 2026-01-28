"""
Jaquez Debug Script - For Marc's Review
========================================

This script produces the Jaquez analysis charts with extensive checkpoints
and data dumps at each stage so you can identify where our results diverge.

KNOWN DISCREPANCIES:
--------------------
1. Jaquez Yr1 Radar: We get 57.6, you expected ~47  (DIFF: +10.6)
2. Jaquez Yr2 Radar: We get 52.0, you expected ~52  (MATCH)
3. Jaquez Yr3 Radar: We get 70.1, you expected ~60  (DIFF: +10.1)
4. Model R²: We get 86%, you expected 45-55%        (DIFF: +31-41%)
5. Pattern: We see U-CURVE (dip then recovery), you expected smooth growth

POSSIBLE SOURCES OF CONFUSION:
------------------------------
A. Data format: Historical files (2013-2024) have PER-GAME stats, not totals
   - We initially divided by G, causing wrong values
   - CHECKPOINT: Luka 2024 has MP=37.5 with G=70 (already per-game)

B. Name matching: "Jaime Jaquez" (2023-24) vs "Jaime Jaquez Jr." (2025)
   - We normalize names by stripping "Jr.", "Sr.", etc.
   - CHECKPOINT: Should find 3 Jaquez seasons

C. Filtering:
   - Current season (2025): G >= 5, MP >= 10
   - Historical seasons: G >= 20, MP >= 10
   - CHECKPOINT: 2025 should have ~300-400 players after filter

D. ECDF Transform:
   - We use: tiedrank / n * 100
   - Per-SEASON ranking (not across all years)
   - CHECKPOINT: Values should be 0-100

Run this script and compare the checkpoint values to your MATLAB output.
"""

import csv
import json
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots


# =============================================================================
# CHECKPOINT 1: Name Normalization
# =============================================================================
def normalize_name(name):
    """
    Normalize player name for matching across seasons.

    ISSUE FOUND: 2023-24 files have "Jaime Jaquez"
                 2025 file has "Jaime Jaquez Jr."

    Without normalization, these are treated as DIFFERENT players,
    causing years_in_league to be wrong (2025 would show as Yr1).
    """
    name = name.lower()
    name = name.split('\\')[0].strip()  # Handle "Lastname\\PLAYERID" format
    for suffix in [' jr.', ' jr', ' sr.', ' sr', ' iii', ' ii', ' iv']:
        if name.endswith(suffix):
            name = name[:-len(suffix)]
    return name.strip()


# =============================================================================
# CHECKPOINT 2: ECDF Transform
# =============================================================================
def ecdf_transform(x):
    """
    ECDF transform: tiedrank / n * 100

    This should match MATLAB's: (tiedrank(x) / numel(x)) * 100

    CHECKPOINT: For uniform data, median should be ~50
    """
    x = np.array(x, dtype=float)
    n = len(x)
    if n == 0:
        return np.array([])

    # Compute ranks (1-indexed like MATLAB)
    order = x.argsort()
    ranks = np.zeros(n)
    ranks[order] = np.arange(1, n + 1)

    # Handle ties by averaging ranks
    for i in range(n):
        val = x[i]
        mask = x == val
        ranks[i] = ranks[mask].mean()

    return (ranks / n) * 100


# =============================================================================
# DATA LOADING WITH CHECKPOINTS
# =============================================================================
def load_all_data(debug_output):
    """Load all NBA data with extensive checkpoint logging."""

    data_dir = 'data/nba'
    all_players = []

    debug_output['loading'] = {}
    debug_output['sample_rows'] = {}

    # -------------------------------------------------------------------------
    # CHECKPOINT 3: Historical Data (2013-2024)
    # -------------------------------------------------------------------------
    # IMPORTANT: These files have PER-GAME stats, not totals!
    # We do NOT divide by G.
    # -------------------------------------------------------------------------

    for year in range(2013, 2025):
        filepath = f'{data_dir}/nba_stats_{year}_regular.csv'
        year_count = 0

        try:
            with open(filepath, 'r') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    try:
                        g = float(row.get('G', 0) or 0)
                        mp = float(row.get('MP', 0) or 0)
                    except ValueError:
                        continue

                    # Marc's filter: G >= 20, MP >= 10 for historical
                    if g < 20 or mp < 10:
                        continue

                    player = {
                        'name': row['Player'],
                        'year': year,
                        'g': g,
                        'mp': mp,
                        # Stats are ALREADY per-game in these files
                        'fga': float(row.get('FGA', 0) or 0),
                        'fta': float(row.get('FTA', 0) or 0),
                        'ast': float(row.get('AST', 0) or 0),
                        'tov': float(row.get('TOV', 0) or 0),
                        'stl': float(row.get('STL', 0) or 0),
                        'blk': float(row.get('BLK', 0) or 0),
                        'drb': float(row.get('DRB', 0) or 0),
                    }
                    all_players.append(player)
                    year_count += 1

                    # Save sample for Jaquez and Luka for verification
                    name_lower = row['Player'].lower()
                    if 'jaquez' in name_lower or 'doncic' in name_lower:
                        key = f"{row['Player']}_{year}"
                        debug_output['sample_rows'][key] = {
                            'raw_row': dict(row),
                            'parsed': player
                        }

        except FileNotFoundError:
            pass

        debug_output['loading'][str(year)] = year_count

    # -------------------------------------------------------------------------
    # CHECKPOINT 4: Current Season (2025)
    # -------------------------------------------------------------------------
    # Filter: G >= 5, MP >= 10
    # Stats are also per-game in this file
    # -------------------------------------------------------------------------

    year_count = 0
    try:
        filepath = f'{data_dir}/25-26 nba stats for eybl.csv'
        with open(filepath, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    g = float(row.get('G', 0) or 0)
                    mp = float(row.get('MP', 0) or 0)
                except ValueError:
                    continue

                if g < 5 or mp < 10:
                    continue

                player = {
                    'name': row['Player'],
                    'year': 2025,
                    'g': g,
                    'mp': mp,
                    'fga': float(row.get('FGA', 0) or 0),
                    'fta': float(row.get('FTA', 0) or 0),
                    'ast': float(row.get('AST', 0) or 0),
                    'tov': float(row.get('TOV', 0) or 0),
                    'stl': float(row.get('STL', 0) or 0),
                    'blk': float(row.get('BLK', 0) or 0),
                    'drb': float(row.get('DRB', 0) or 0),
                }
                all_players.append(player)
                year_count += 1

                name_lower = row['Player'].lower()
                if 'jaquez' in name_lower:
                    key = f"{row['Player']}_{2025}"
                    debug_output['sample_rows'][key] = {
                        'raw_row': dict(row),
                        'parsed': player
                    }

    except FileNotFoundError:
        pass

    debug_output['loading']['2025'] = year_count
    debug_output['total_players'] = len(all_players)

    # -------------------------------------------------------------------------
    # CHECKPOINT 5: Compute Raw Axis Values
    # -------------------------------------------------------------------------
    # raw_Off  = FGA + 0.44 * FTA
    # raw_Play = AST - 0.5 * TOV
    # raw_Def  = STL + BLK
    # raw_Reb  = DRB
    # -------------------------------------------------------------------------

    debug_output['raw_axis_samples'] = {}

    for p in all_players:
        p['raw_off'] = p['fga'] + 0.44 * p['fta']
        p['raw_play'] = p['ast'] - 0.5 * p['tov']
        p['raw_def'] = p['stl'] + p['blk']
        p['raw_reb'] = p['drb']

        # Save Jaquez raw values
        if 'jaquez' in p['name'].lower():
            key = f"{p['name']}_{p['year']}"
            debug_output['raw_axis_samples'][key] = {
                'fga': p['fga'],
                'fta': p['fta'],
                'ast': p['ast'],
                'tov': p['tov'],
                'stl': p['stl'],
                'blk': p['blk'],
                'drb': p['drb'],
                'raw_off': p['raw_off'],
                'raw_play': p['raw_play'],
                'raw_def': p['raw_def'],
                'raw_reb': p['raw_reb'],
            }

    # -------------------------------------------------------------------------
    # CHECKPOINT 6: ECDF Transform PER SEASON
    # -------------------------------------------------------------------------
    # IMPORTANT: We rank players WITHIN each season, not across all years
    # -------------------------------------------------------------------------

    debug_output['ecdf_by_year'] = {}

    years = sorted(set(p['year'] for p in all_players))
    for year in years:
        season_players = [p for p in all_players if p['year'] == year]
        n = len(season_players)

        raw_off = np.array([p['raw_off'] for p in season_players])
        raw_play = np.array([p['raw_play'] for p in season_players])
        raw_def = np.array([p['raw_def'] for p in season_players])
        raw_reb = np.array([p['raw_reb'] for p in season_players])

        pct_off = ecdf_transform(raw_off)
        pct_play = ecdf_transform(raw_play)
        pct_def = ecdf_transform(raw_def)
        pct_reb = ecdf_transform(raw_reb)

        # Store distribution stats for this year
        debug_output['ecdf_by_year'][str(year)] = {
            'n_players': n,
            'off_range': [float(pct_off.min()), float(pct_off.max())],
            'off_median': float(np.median(pct_off)),
            'play_range': [float(pct_play.min()), float(pct_play.max())],
            'play_median': float(np.median(pct_play)),
        }

        for i, p in enumerate(season_players):
            p['off'] = pct_off[i]
            p['play'] = pct_play[i]
            p['def'] = pct_def[i]
            p['reb'] = pct_reb[i]
            p['radar'] = (p['off'] + p['play'] + p['def'] + p['reb']) / 4

    # -------------------------------------------------------------------------
    # CHECKPOINT 7: Years in League Calculation
    # -------------------------------------------------------------------------
    # CRITICAL: Must match players across seasons using normalized names
    # Year 1 = first year they appear in the dataset
    # -------------------------------------------------------------------------

    player_first_year = {}
    for p in all_players:
        name = normalize_name(p['name'])
        if name not in player_first_year:
            player_first_year[name] = p['year']
        else:
            player_first_year[name] = min(player_first_year[name], p['year'])

    for p in all_players:
        name = normalize_name(p['name'])
        p['years_in_league'] = p['year'] - player_first_year[name] + 1

    # Verify Jaquez
    jaquez_norm = normalize_name("Jaime Jaquez Jr.")
    debug_output['jaquez_first_year'] = player_first_year.get(jaquez_norm, 'NOT FOUND')
    debug_output['jaquez_normalized_name'] = jaquez_norm

    return all_players


def find_player(players, name_query):
    """Find all seasons for a player."""
    matches = [p for p in players if name_query.lower() in p['name'].lower()]
    return sorted(matches, key=lambda x: x['year'])


def main():
    print("=" * 75)
    print("  JAQUEZ DEBUG SCRIPT - For Marc's Review")
    print("=" * 75)
    print()

    # This will collect all checkpoint data
    debug_output = {
        'version': '1.0',
        'description': 'Debug data for Jaquez analysis comparison',
        'checkpoints': {}
    }

    # Load data
    print("Loading data with checkpoints...")
    all_players = load_all_data(debug_output)

    # =========================================================================
    # CHECKPOINT 8: Player Counts by Year
    # =========================================================================
    print("\nCHECKPOINT: Players loaded per year")
    print("-" * 40)
    for year, count in debug_output['loading'].items():
        print(f"  {year}: {count} players")
    print(f"  TOTAL: {debug_output['total_players']} player-seasons")

    # =========================================================================
    # CHECKPOINT 9: Jaquez Data
    # =========================================================================
    jaquez = find_player(all_players, 'jaquez')

    print("\nCHECKPOINT: Jaquez seasons found")
    print("-" * 40)
    print(f"  Count: {len(jaquez)} seasons")

    if not jaquez:
        print("  ERROR: Jaquez not found!")
        return

    debug_output['jaquez'] = []

    print("\n  JAQUEZ RAW VALUES:")
    print(f"  {'Year':<6} {'G':<4} {'MP':<6} {'FGA':<6} {'FTA':<5} {'AST':<5} {'TOV':<5} {'STL':<5} {'BLK':<5} {'DRB':<5}")
    for p in jaquez:
        print(f"  {p['year']:<6} {p['g']:<4.0f} {p['mp']:<6.1f} {p['fga']:<6.1f} {p['fta']:<5.1f} {p['ast']:<5.1f} {p['tov']:<5.1f} {p['stl']:<5.1f} {p['blk']:<5.1f} {p['drb']:<5.1f}")

    print("\n  JAQUEZ RAW AXIS VALUES:")
    print(f"  {'Year':<6} {'raw_Off':<10} {'raw_Play':<10} {'raw_Def':<10} {'raw_Reb':<10}")
    for p in jaquez:
        print(f"  {p['year']:<6} {p['raw_off']:<10.2f} {p['raw_play']:<10.2f} {p['raw_def']:<10.2f} {p['raw_reb']:<10.2f}")

    print("\n  JAQUEZ PERCENTILE VALUES (ECDF per-season):")
    print(f"  {'Year':<6} {'YrInLg':<8} {'Off':<8} {'Play':<8} {'Def':<8} {'Reb':<8} {'Radar':<8}")
    for p in jaquez:
        print(f"  {p['year']:<6} {p['years_in_league']:<8} {p['off']:<8.1f} {p['play']:<8.1f} {p['def']:<8.1f} {p['reb']:<8.1f} {p['radar']:<8.1f}")

        debug_output['jaquez'].append({
            'year': p['year'],
            'years_in_league': p['years_in_league'],
            'g': p['g'],
            'mp': p['mp'],
            'fga': p['fga'],
            'fta': p['fta'],
            'ast': p['ast'],
            'tov': p['tov'],
            'stl': p['stl'],
            'blk': p['blk'],
            'drb': p['drb'],
            'raw_off': p['raw_off'],
            'raw_play': p['raw_play'],
            'raw_def': p['raw_def'],
            'raw_reb': p['raw_reb'],
            'off': p['off'],
            'play': p['play'],
            'def': p['def'],
            'reb': p['reb'],
            'radar': p['radar'],
        })

    # =========================================================================
    # CHECKPOINT 10: Comparison to Marc's Expected Values
    # =========================================================================
    print("\nCHECKPOINT: Comparison to Marc's Expected")
    print("-" * 40)

    marc_expected = [
        {'year': 1, 'radar': 47, 'note': 'Marc Yr1'},
        {'year': 2, 'radar': 52, 'note': 'Marc Yr2'},
        {'year': 3, 'radar': 60, 'note': 'Marc Yr3'},
    ]

    print(f"  {'Year':<8} {'Our Radar':<12} {'Marc Expected':<15} {'Diff':<10}")
    for i, p in enumerate(jaquez[:3]):
        expected = marc_expected[i]['radar']
        diff = p['radar'] - expected
        status = "MATCH" if abs(diff) < 5 else "DIFFER"
        print(f"  Yr{i+1:<5} {p['radar']:<12.1f} {expected:<15} {diff:+.1f} ({status})")

    debug_output['comparison_to_marc'] = {
        'yr1': {'ours': jaquez[0]['radar'], 'marc': 47, 'diff': jaquez[0]['radar'] - 47},
        'yr2': {'ours': jaquez[1]['radar'], 'marc': 52, 'diff': jaquez[1]['radar'] - 52},
        'yr3': {'ours': jaquez[2]['radar'], 'marc': 60, 'diff': jaquez[2]['radar'] - 60},
    }

    # =========================================================================
    # CHECKPOINT 11: U-Curve Pattern
    # =========================================================================
    print("\nCHECKPOINT: Year-over-Year Changes")
    print("-" * 40)

    yr1_to_yr2 = jaquez[1]['radar'] - jaquez[0]['radar']
    yr2_to_yr3 = jaquez[2]['radar'] - jaquez[1]['radar']

    print(f"  Yr1 -> Yr2: {yr1_to_yr2:+.1f} Radar")
    print(f"  Yr2 -> Yr3: {yr2_to_yr3:+.1f} Radar")

    if yr1_to_yr2 < 0 and yr2_to_yr3 > 0:
        print(f"\n  PATTERN: U-CURVE (dip then recovery)")
        print(f"  Marc expected: Smooth growth (47 -> 52 -> 60)")
    else:
        print(f"\n  PATTERN: Not U-curve")

    debug_output['yoy_changes'] = {
        'yr1_to_yr2': yr1_to_yr2,
        'yr2_to_yr3': yr2_to_yr3,
        'pattern': 'U-CURVE' if (yr1_to_yr2 < 0 and yr2_to_yr3 > 0) else 'OTHER'
    }

    # =========================================================================
    # CHECKPOINT 12: Model Fit (R²)
    # =========================================================================
    print("\nCHECKPOINT: Model Fit (2025 season)")
    print("-" * 40)

    current = [p for p in all_players if p['year'] == 2025]

    if current:
        X = np.column_stack([
            [p['off'] for p in current],
            [p['play'] for p in current],
            [p['def'] for p in current],
            [p['reb'] for p in current],
        ])
        y = np.array([p['mp'] for p in current])
        radar = np.array([p['radar'] for p in current])

        # OLS
        X_int = np.column_stack([np.ones(len(y)), X])
        coeffs, _, _, _ = np.linalg.lstsq(X_int, y, rcond=None)
        y_pred = X_int @ coeffs
        ss_res = np.sum((y - y_pred)**2)
        ss_tot = np.sum((y - np.mean(y))**2)
        r2 = 1 - ss_res / ss_tot
        r = np.corrcoef(radar, y)[0, 1]

        print(f"  n = {len(current)} players")
        print(f"  R² = {r2:.4f} ({r2*100:.1f}%)")
        print(f"  Radar -> MP correlation: r = {r:.4f}")
        print()
        print(f"  Marc expected: R² ~ 45-55%, r ~ 0.65")
        print(f"  Difference: R² {(r2 - 0.50)*100:+.1f}%, r {r - 0.65:+.3f}")

        debug_output['model_fit'] = {
            'n': len(current),
            'r2': r2,
            'r2_pct': r2 * 100,
            'r': r,
            'coefficients': {
                'intercept': coeffs[0],
                'off': coeffs[1],
                'play': coeffs[2],
                'def': coeffs[3],
                'reb': coeffs[4],
            },
            'marc_expected_r2': '45-55%',
            'marc_expected_r': 0.65,
        }

    # =========================================================================
    # CHECKPOINT 13: Benchmark (Yr5 Rotation Players)
    # =========================================================================
    print("\nCHECKPOINT: Benchmark (Yr5, 20+ MPG)")
    print("-" * 40)

    yr5_rotation = [p for p in all_players if p['years_in_league'] == 5 and p['mp'] >= 20]

    print(f"  n = {len(yr5_rotation)} players")

    if yr5_rotation:
        avg_off = np.mean([p['off'] for p in yr5_rotation])
        avg_play = np.mean([p['play'] for p in yr5_rotation])
        avg_def = np.mean([p['def'] for p in yr5_rotation])
        avg_reb = np.mean([p['reb'] for p in yr5_rotation])
        avg_radar = np.mean([p['radar'] for p in yr5_rotation])

        print(f"  Avg Off:   {avg_off:.1f}")
        print(f"  Avg Play:  {avg_play:.1f}")
        print(f"  Avg Def:   {avg_def:.1f}")
        print(f"  Avg Reb:   {avg_reb:.1f}")
        print(f"  Avg Radar: {avg_radar:.1f}")

        debug_output['benchmark'] = {
            'n': len(yr5_rotation),
            'avg_off': avg_off,
            'avg_play': avg_play,
            'avg_def': avg_def,
            'avg_reb': avg_reb,
            'avg_radar': avg_radar,
        }

    # =========================================================================
    # SAVE DEBUG DATA
    # =========================================================================
    with open('jaquez_debug_package/debug_data.json', 'w') as f:
        json.dump(debug_output, f, indent=2, default=str)

    print("\n" + "=" * 75)
    print("  Debug data saved to: jaquez_debug_package/debug_data.json")
    print("=" * 75)

    # =========================================================================
    # CREATE FIGURES
    # =========================================================================
    print("\nCreating figures...")

    # Figure: Radar comparison
    fig = make_subplots(
        rows=2, cols=2,
        specs=[
            [{"type": "xy"}, {"type": "xy"}],
            [{"type": "polar"}, {"type": "xy"}],
        ],
        subplot_titles=(
            'Radar Score: Ours vs Marc Expected',
            'Raw Stats by Year',
            'Yr3 4-Axis Profile',
            'Year-over-Year Changes'
        ),
        vertical_spacing=0.15,
        horizontal_spacing=0.12
    )

    years_label = ['Yr1', 'Yr2', 'Yr3']
    our_radars = [p['radar'] for p in jaquez[:3]]
    marc_radars = [47, 52, 60]

    # Panel 1: Our vs Marc
    fig.add_trace(go.Scatter(
        x=years_label, y=our_radars,
        mode='lines+markers+text',
        name='Our Radar',
        line=dict(color='#dc2626', width=4),
        marker=dict(size=14),
        text=[f'{v:.1f}' for v in our_radars],
        textposition='top center',
    ), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=years_label, y=marc_radars,
        mode='lines+markers+text',
        name='Marc Expected',
        line=dict(color='#6b7280', width=3, dash='dash'),
        marker=dict(size=12, symbol='square'),
        text=[f'{v}' for v in marc_radars],
        textposition='bottom center',
    ), row=1, col=1)

    # Panel 2: Raw stats
    fig.add_trace(go.Scatter(
        x=years_label, y=[p['fga'] for p in jaquez[:3]],
        mode='lines+markers', name='FGA',
        line=dict(color='#dc2626', width=2),
    ), row=1, col=2)

    fig.add_trace(go.Scatter(
        x=years_label, y=[p['ast'] for p in jaquez[:3]],
        mode='lines+markers', name='AST',
        line=dict(color='#2563eb', width=2),
    ), row=1, col=2)

    fig.add_trace(go.Scatter(
        x=years_label, y=[p['mp'] for p in jaquez[:3]],
        mode='lines+markers', name='MPG',
        line=dict(color='#22c55e', width=2),
    ), row=1, col=2)

    # Panel 3: Yr3 Radar
    theta = ['Off', 'Play', 'Def', 'Reb', 'Off']
    jj3 = jaquez[2]
    vals = [jj3['off'], jj3['play'], jj3['def'], jj3['reb'], jj3['off']]
    r = [(v/100)**3 for v in vals]

    fig.add_trace(go.Scatterpolar(
        r=r, theta=theta,
        mode='lines+markers',
        name='Jaquez Yr3',
        line=dict(color='#dc2626', width=3),
        fill='toself',
        fillcolor='rgba(220, 38, 38, 0.15)'
    ), row=2, col=1)

    # Panel 4: YoY changes by axis
    axes = ['Off', 'Play', 'Def', 'Reb']
    yr1_to_yr2_axis = [
        jaquez[1]['off'] - jaquez[0]['off'],
        jaquez[1]['play'] - jaquez[0]['play'],
        jaquez[1]['def'] - jaquez[0]['def'],
        jaquez[1]['reb'] - jaquez[0]['reb'],
    ]
    yr2_to_yr3_axis = [
        jaquez[2]['off'] - jaquez[1]['off'],
        jaquez[2]['play'] - jaquez[1]['play'],
        jaquez[2]['def'] - jaquez[1]['def'],
        jaquez[2]['reb'] - jaquez[1]['reb'],
    ]

    x_pos = np.arange(len(axes))
    width = 0.35

    fig.add_trace(go.Bar(
        x=[x - width/2 for x in x_pos],
        y=yr1_to_yr2_axis,
        width=width,
        name='Yr1→Yr2',
        marker_color=['#ef4444' if v < 0 else '#22c55e' for v in yr1_to_yr2_axis],
        text=[f'{v:+.1f}' for v in yr1_to_yr2_axis],
        textposition='outside',
    ), row=2, col=2)

    fig.add_trace(go.Bar(
        x=[x + width/2 for x in x_pos],
        y=yr2_to_yr3_axis,
        width=width,
        name='Yr2→Yr3',
        marker_color=['#ef4444' if v < 0 else '#3b82f6' for v in yr2_to_yr3_axis],
        text=[f'{v:+.1f}' for v in yr2_to_yr3_axis],
        textposition='outside',
    ), row=2, col=2)

    fig.update_layout(
        title=dict(
            text='<b>Jaquez Debug</b>: Our Values vs Marc Expected',
            font=dict(size=20),
            x=0.5
        ),
        width=1200,
        height=900,
        showlegend=True,
        polar=dict(radialaxis=dict(visible=False, range=[0, 1])),
    )

    fig.update_yaxes(title_text='Radar Score', range=[40, 80], row=1, col=1)
    fig.update_yaxes(title_text='Value', row=1, col=2)
    fig.update_xaxes(tickvals=list(range(4)), ticktext=axes, row=2, col=2)
    fig.update_yaxes(title_text='Change', range=[-25, 35], row=2, col=2)

    fig.write_html('jaquez_debug_package/jaquez_debug_chart.html')
    print("  Created: jaquez_debug_package/jaquez_debug_chart.html")

    print("\nDone!")
    print("\nFILES CREATED:")
    print("  - jaquez_debug_package/debug_data.json (all checkpoint values)")
    print("  - jaquez_debug_package/jaquez_debug_chart.html (visual comparison)")


if __name__ == '__main__':
    main()
