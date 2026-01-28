"""
Pattern Matching Analysis

Find historical matches for player trajectories.
Same philosophy as intangibles: sign agreement validates patterns.

The model is a MIRROR - we find players who LOOK LIKE each other.
"""

import json
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from collections import defaultdict


def load_data():
    with open('nba_model_data.json') as f:
        return json.load(f)


def get_player_trajectory(players, name):
    """Get all seasons for a player, sorted."""
    matches = [p for p in players if name.lower() in p['name'].lower()]
    return sorted(matches, key=lambda x: x['season'])


def build_player_careers(players):
    """Group player-seasons into careers."""
    careers = defaultdict(list)
    for p in players:
        # Use cleaned name as key
        key = p['name'].lower().strip()
        careers[key].append(p)

    # Sort each career by season
    for key in careers:
        careers[key].sort(key=lambda x: x['season'])

    return careers


def compute_trajectory_signature(seasons):
    """
    Compute a signature that captures the SHAPE of a career trajectory.

    Returns:
        - mpg_deltas: year-over-year MPG changes
        - residual_signs: sign of residual each year
        - axis_deltas: change in each axis between first and last
    """
    if len(seasons) < 2:
        return None

    first = seasons[0]
    last = seasons[-1]

    mpg_deltas = []
    residual_signs = []

    for i, s in enumerate(seasons):
        residual_signs.append(1 if s['residual'] > 0 else -1)
        if i > 0:
            mpg_deltas.append(s['mpg'] - seasons[i-1]['mpg'])

    axis_deltas = {
        'off': last['off'] - first['off'],
        'play': last['play'] - first['play'],
        'def': last['def'] - first['def'],
        'reb': last['reb'] - first['reb'],
    }

    return {
        'mpg_deltas': mpg_deltas,
        'residual_signs': residual_signs,
        'axis_deltas': axis_deltas,
        'mpg_start': first['mpg'],
        'mpg_end': last['mpg'],
        'radar_start': first['radar'],
        'radar_end': last['radar'],
    }


def find_u_curve_matches(careers, target_career):
    """
    Find players with U-shaped MPG trajectories like the target.

    U-curve pattern: Year 1 high → Year 2 dip → Year 3 recovery
    """
    if len(target_career) < 3:
        return []

    target_sig = compute_trajectory_signature(target_career)
    if not target_sig:
        return []

    # Target pattern: negative delta then positive delta (U-shape)
    target_pattern = (target_sig['mpg_deltas'][0] < 0 and
                      target_sig['mpg_deltas'][1] > 0)

    matches = []

    for name, seasons in careers.items():
        if len(seasons) < 3:
            continue

        # Check 3-year windows
        for i in range(len(seasons) - 2):
            window = seasons[i:i+3]
            sig = compute_trajectory_signature(window)
            if not sig:
                continue

            # Check for U-curve
            if sig['mpg_deltas'][0] < 0 and sig['mpg_deltas'][1] > 0:
                # Calculate similarity
                mpg_dip = -sig['mpg_deltas'][0]
                mpg_recovery = sig['mpg_deltas'][1]

                matches.append({
                    'name': window[0]['name'],
                    'seasons': [w['season'] for w in window],
                    'teams': [w['team'] for w in window],
                    'window': window,
                    'mpg_dip': mpg_dip,
                    'mpg_recovery': mpg_recovery,
                    'mpg_values': [w['mpg'] for w in window],
                    'radar_values': [w['radar'] for w in window],
                    'axis_deltas': sig['axis_deltas'],
                    'residual_pattern': sig['residual_signs'],
                })

    return matches


def find_residual_matches(careers, target_career):
    """
    Find players whose residual signs match across years.

    This validates "intangibles" - consistent over/under performance.
    """
    if len(target_career) < 2:
        return []

    target_signs = [1 if s['residual'] > 0 else -1 for s in target_career]

    matches = []

    for name, seasons in careers.items():
        if len(seasons) < len(target_career):
            continue

        # Check windows of same length
        window_len = len(target_career)
        for i in range(len(seasons) - window_len + 1):
            window = seasons[i:i+window_len]
            window_signs = [1 if s['residual'] > 0 else -1 for s in window]

            if window_signs == target_signs:
                matches.append({
                    'name': window[0]['name'],
                    'seasons': [w['season'] for w in window],
                    'window': window,
                    'residual_pattern': window_signs,
                    'residuals': [w['residual'] for w in window],
                })

    return matches


def create_match_visualization(target, matches, title):
    """Create visualization comparing target to matches."""

    fig = make_subplots(
        rows=2, cols=2,
        specs=[
            [{"type": "xy"}, {"type": "xy"}],
            [{"type": "polar", "colspan": 2}, None],
        ],
        subplot_titles=(
            'MPG Trajectory Comparison',
            'Radar Score Trajectory',
            'Profile Comparison (Final Year)'
        ),
        vertical_spacing=0.12
    )

    # Panel 1 & 2: Trajectories
    n_seasons = len(target)
    x_labels = [f'Y{i+1}' for i in range(n_seasons)]

    # Target player
    target_mpg = [t['mpg'] for t in target]
    target_radar = [t['radar'] for t in target]
    target_name = target[0]['name']

    fig.add_trace(go.Scatter(
        x=x_labels, y=target_mpg,
        mode='lines+markers',
        name=target_name,
        line=dict(color='#dc2626', width=4),
        marker=dict(size=14, symbol='star'),
    ), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=x_labels, y=target_radar,
        mode='lines+markers',
        name=target_name,
        line=dict(color='#dc2626', width=4),
        marker=dict(size=14, symbol='star'),
        showlegend=False
    ), row=1, col=2)

    # Match players (limit to 5)
    colors = ['#2563eb', '#22c55e', '#f59e0b', '#8b5cf6', '#6b7280']

    for i, m in enumerate(matches[:5]):
        mpg_vals = [w['mpg'] for w in m['window']]
        radar_vals = [w['radar'] for w in m['window']]
        label = f"{m['name']} ({m['seasons'][0][:4]})"

        fig.add_trace(go.Scatter(
            x=x_labels, y=mpg_vals,
            mode='lines+markers',
            name=label,
            line=dict(color=colors[i], width=2, dash='dash'),
            marker=dict(size=8),
            opacity=0.7
        ), row=1, col=1)

        fig.add_trace(go.Scatter(
            x=x_labels, y=radar_vals,
            mode='lines+markers',
            name=label,
            line=dict(color=colors[i], width=2, dash='dash'),
            marker=dict(size=8),
            opacity=0.7,
            showlegend=False
        ), row=1, col=2)

    # Panel 3: Radar comparison of final years
    theta = ['Off', 'Play', 'Def', 'Reb', 'Off']

    # Target final year
    target_final = target[-1]
    target_vals = [target_final[k]/100 for k in ['off', 'play', 'def', 'reb']]
    target_r = [v**3 for v in target_vals + [target_vals[0]]]

    fig.add_trace(go.Scatterpolar(
        r=target_r, theta=theta,
        mode='lines+markers',
        name=f'{target_name} (Final)',
        line=dict(color='#dc2626', width=3),
        marker=dict(size=10),
        fill='toself',
        fillcolor='rgba(220, 38, 38, 0.1)'
    ), row=2, col=1)

    for i, m in enumerate(matches[:3]):  # Top 3 for radar
        final = m['window'][-1]
        vals = [final[k]/100 for k in ['off', 'play', 'def', 'reb']]
        r = [v**3 for v in vals + [vals[0]]]

        fig.add_trace(go.Scatterpolar(
            r=r, theta=theta,
            mode='lines+markers',
            name=f"{m['name']} (Final)",
            line=dict(color=colors[i], width=2, dash='dash'),
            opacity=0.6
        ), row=2, col=1)

    fig.update_layout(
        title=dict(text=title, font=dict(size=18, weight='bold'), x=0.5),
        showlegend=True,
        legend=dict(x=1.02, y=0.5, font=dict(size=9)),
        width=1100,
        height=900,
        polar=dict(
            radialaxis=dict(
                visible=True, range=[0, 1],
                tickvals=[0, 0.25, 0.5, 0.75, 1.0],
                ticktext=['0', '25', '50', '75', '100']
            )
        )
    )

    fig.update_yaxes(title_text='MPG', row=1, col=1)
    fig.update_yaxes(title_text='Radar', row=1, col=2)

    return fig


def main():
    data = load_data()
    all_players = data['players']

    # Build career database
    careers = build_player_careers(all_players)

    # Target: Jaime Jaquez
    jaquez = get_player_trajectory(all_players, 'jaquez')

    print("=" * 80)
    print("  PATTERN MATCHING: Historical Parallels for Jaime Jaquez Jr.")
    print("=" * 80)
    print()

    # Jaquez's pattern
    print("JAQUEZ SIGNATURE:")
    print("-" * 80)
    sig = compute_trajectory_signature(jaquez)
    print(f"  MPG trajectory: {jaquez[0]['mpg']:.1f} → {jaquez[1]['mpg']:.1f} → {jaquez[2]['mpg']:.1f}")
    print(f"  MPG deltas: {sig['mpg_deltas'][0]:+.1f}, {sig['mpg_deltas'][1]:+.1f}")
    print(f"  Pattern: {'U-CURVE' if sig['mpg_deltas'][0] < 0 and sig['mpg_deltas'][1] > 0 else 'Other'}")
    print(f"  Residual signs: {sig['residual_signs']}")
    print(f"    Y1: {'+' if jaquez[0]['residual'] > 0 else '-'} ({jaquez[0]['residual']:+.2f})")
    print(f"    Y2: {'+' if jaquez[1]['residual'] > 0 else '-'} ({jaquez[1]['residual']:+.2f})")
    print(f"    Y3: {'+' if jaquez[2]['residual'] > 0 else '-'} ({jaquez[2]['residual']:+.2f})")
    print()

    # Find U-curve matches
    print("U-CURVE MATCHES (dip then recovery):")
    print("-" * 80)
    u_matches = find_u_curve_matches(careers, jaquez)

    # Sort by recovery magnitude
    u_matches.sort(key=lambda x: x['mpg_recovery'], reverse=True)

    # Filter to substantial dips (>3 MPG)
    substantial = [m for m in u_matches if m['mpg_dip'] > 3]

    print(f"  Found {len(substantial)} players with substantial U-curves (dip > 3 MPG)")
    print()

    for i, m in enumerate(substantial[:10], 1):
        print(f"{i}. {m['name']}")
        print(f"   Seasons: {m['seasons'][0]} → {m['seasons'][1]} → {m['seasons'][2]}")
        print(f"   MPG: {m['mpg_values'][0]:.1f} → {m['mpg_values'][1]:.1f} → {m['mpg_values'][2]:.1f}")
        print(f"   Dip: {m['mpg_dip']:.1f}, Recovery: {m['mpg_recovery']:.1f}")
        print(f"   Radar: {m['radar_values'][0]:.1f} → {m['radar_values'][1]:.1f} → {m['radar_values'][2]:.1f}")
        print(f"   Residual pattern: {m['residual_pattern']}")
        print()

    # Find residual sign matches
    print("=" * 80)
    print("RESIDUAL SIGN MATCHES (same +/- pattern as Jaquez):")
    print("-" * 80)

    jaquez_sign_pattern = [1 if s['residual'] > 0 else -1 for s in jaquez]
    print(f"  Jaquez pattern: {jaquez_sign_pattern} (+, -, -)")
    print()

    sign_matches = find_residual_matches(careers, jaquez)

    # Exclude Jaquez himself
    sign_matches = [m for m in sign_matches if 'jaquez' not in m['name'].lower()]

    print(f"  Found {len(sign_matches)} players with matching residual signs")
    print()

    for i, m in enumerate(sign_matches[:10], 1):
        print(f"{i}. {m['name']}")
        print(f"   Seasons: {' → '.join(m['seasons'])}")
        print(f"   Residuals: {[f'{r:+.2f}' for r in m['residuals']]}")
        print()

    # Create visualization
    print("=" * 80)

    # Use U-curve matches for visualization
    if substantial:
        fig = create_match_visualization(
            jaquez,
            substantial[:5],
            f'Jaime Jaquez Jr. vs Historical U-Curve Matches'
        )
        fig.write_html('figures/jaquez_pattern_matches.html')
        print("Created: figures/jaquez_pattern_matches.html")

    print("=" * 80)


if __name__ == '__main__':
    main()
