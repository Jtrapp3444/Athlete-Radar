"""
Find Top 3 Balanced Players with Validated Intangibles

Criteria:
1. Above average (>50) in at least 3 of 4 base axes
2. Validated intangibles (weight > 0, sign agreement with prior year)
3. Ranked by BalancedScore = Radar5 × (1 - CV)

Output: Radar chart of top 3 players
"""

import json
import numpy as np
import plotly.graph_objects as go

# Visual standards from philosophy - distinct colors for each player
COLORS_BALANCED = ['#1a7a1a', '#2563eb', '#dc2626']  # Green, Blue, Red - distinct
AXIS_NAMES = ['Off', 'Play', 'Def', 'Reb', 'Int']


def cubic_scale(values):
    """Apply cubic scaling for visual emphasis."""
    return [v ** 3 for v in values]


def load_data():
    with open('model_data.json') as f:
        return json.load(f)


def find_balanced_players(players, min_axes_above_avg=3):
    """Find players with validated intangibles who are balanced."""
    results = []

    for p in players:
        # Count axes above 50 (league average)
        axes_above_50 = sum([
            p['off'] > 50,
            p['play'] > 50,
            p['def'] > 50,
            p['reb'] > 50
        ])

        # Must have at least min_axes_above_avg base axes above average
        if axes_above_50 < min_axes_above_avg:
            continue

        # Must have validated intangibles (weight > 0)
        weight = p.get('weight', 0)
        if weight <= 0:
            continue

        # Compute CV for 5 axes
        axes5 = [p['off'], p['play'], p['def'], p['reb'], p['int']]
        mean_axes = np.mean(axes5)
        std_axes = np.std(axes5)
        cv5 = std_axes / max(mean_axes, 1)
        cv5_norm = min(cv5 / 0.6, 1)

        # BalancedScore = Radar5 × (1 - CV)
        radar5 = p['radar5']
        balanced_score = (radar5 / 100) * (1 - cv5_norm)

        results.append({
            **p,
            'cv5': cv5,
            'cv5_norm': cv5_norm,
            'balanced_score': balanced_score,
            'axes_above_50': axes_above_50
        })

    # Sort by balanced_score descending
    results.sort(key=lambda x: x['balanced_score'], reverse=True)
    return results


def draw_balanced_radar(players, title, league_avg):
    """Draw radar chart for balanced players (max 3, per philosophy)."""
    fig = go.Figure()

    # Close polygon
    theta = AXIS_NAMES + [AXIS_NAMES[0]]

    # League average baseline
    avg_vals = [v / 100 for v in league_avg]
    avg_r = cubic_scale(avg_vals + [avg_vals[0]])
    fig.add_trace(go.Scatterpolar(
        r=avg_r,
        theta=theta,
        mode='lines',
        name='League Avg',
        line=dict(color='gray', width=2, dash='dot')
    ))

    # Add each player (max 3 per philosophy)
    for i, player in enumerate(players[:3]):
        vals = [player[k] / 100 for k in ['off', 'play', 'def', 'reb', 'int']]
        r = cubic_scale(vals + [vals[0]])

        label = f"{player['name']} (w={player['weight']:.2f})"

        fig.add_trace(go.Scatterpolar(
            r=r,
            theta=theta,
            mode='lines+markers',
            name=label,
            line=dict(color=COLORS_BALANCED[i], width=3),
            marker=dict(size=8),
            opacity=0.9
        ))

    fig.update_layout(
        title=dict(
            text=title,
            font=dict(size=16, weight='bold'),
            x=0.5
        ),
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 1],
                tickvals=[0, 0.25, 0.5, 0.75, 1.0],
                ticktext=['0', '25', '50', '75', '100'],
                tickfont=dict(size=10)
            ),
            angularaxis=dict(
                tickfont=dict(size=12, weight='bold')
            )
        ),
        showlegend=True,
        legend=dict(x=1.05, y=0.5, font=dict(size=11)),
        width=800,
        height=600,
        paper_bgcolor='white',
        plot_bgcolor='white'
    )

    return fig


def compute_league_average(players):
    """Minutes-weighted league average for each axis."""
    total_mp = sum(p['mpg'] for p in players)
    avg = []
    for key in ['off', 'play', 'def', 'reb', 'int']:
        weighted = sum(p[key] * p['mpg'] for p in players)
        avg.append(weighted / total_mp)
    return avg


def main():
    data = load_data()

    # Filter to current season
    current_season = data['seasons'][-1]
    season_players = [p for p in data['players'] if p['season'] == current_season]

    print(f"Analyzing {len(season_players)} players in {current_season}")
    print()

    # Find balanced players with validated intangibles
    balanced = find_balanced_players(season_players, min_axes_above_avg=3)

    print("=" * 80)
    print("BALANCED PLAYERS WITH VALIDATED INTANGIBLES")
    print("=" * 80)
    print()
    print("Criteria:")
    print("  - 3+ of 4 base axes above 50 (above league average)")
    print("  - Validated intangibles (weight > 0 = sign agreement with prior year)")
    print("  - Ranked by BalancedScore = Radar5 × (1 - CV)")
    print()

    if not balanced:
        print("No players found matching strict criteria.")
    else:
        print(f"Found {len(balanced)} player(s) matching criteria:\n")
        for i, p in enumerate(balanced, 1):
            print(f"{i}. {p['name']} ({p['team']})")
            print(f"   MPG: {p['mpg']:.1f}")
            print(f"   Off={p['off']:.0f}  Play={p['play']:.0f}  Def={p['def']:.0f}  Reb={p['reb']:.0f}  Int={p['int']:.0f}")
            print(f"   Weight: {p['weight']:.2f} (intangibles validated)")
            print(f"   Radar5: {p['radar5']:.1f}  CV: {p['cv5']:.2f}  BalancedScore: {p['balanced_score']:.3f}")
            print()

    # If fewer than 3, supplement with top balanced players (no intangibles requirement)
    # This shows who WOULD qualify if they had prior year data
    if len(balanced) < 3:
        print("-" * 80)
        print("SUPPLEMENTARY: Top balanced players (pending intangibles validation)")
        print("-" * 80)
        print("These players have 3+ axes above average but no prior year for validation.\n")

        supplementary = []
        for p in season_players:
            if p.get('weight', 0) > 0:
                continue  # Already in balanced list

            axes_above = sum([p['off'] > 50, p['play'] > 50, p['def'] > 50, p['reb'] > 50])
            if axes_above < 3:
                continue

            axes5 = [p['off'], p['play'], p['def'], p['reb'], p.get('int', 50)]
            mean_axes = np.mean(axes5)
            std_axes = np.std(axes5)
            cv5 = std_axes / max(mean_axes, 1)
            cv5_norm = min(cv5 / 0.6, 1)
            radar5 = p.get('radar5', (p['off'] + p['play'] + p['def'] + p['reb'] + 50) / 5)
            balanced_score = (radar5 / 100) * (1 - cv5_norm)

            supplementary.append({**p, 'cv5': cv5, 'balanced_score': balanced_score, 'axes_above_50': axes_above})

        supplementary.sort(key=lambda x: x['balanced_score'], reverse=True)

        needed = 3 - len(balanced)
        for i, p in enumerate(supplementary[:needed], len(balanced) + 1):
            print(f"{i}. {p['name']} ({p['team']})")
            print(f"   MPG: {p['mpg']:.1f}")
            print(f"   Off={p['off']:.0f}  Play={p['play']:.0f}  Def={p['def']:.0f}  Reb={p['reb']:.0f}  Int=50 (neutral)")
            print(f"   Weight: 0.00 (no prior year data)")
            print(f"   Radar5: {p['radar5']:.1f}  CV: {p['cv5']:.2f}  BalancedScore: {p['balanced_score']:.3f}")
            print()

        # Combine for visualization
        chart_players = balanced + supplementary[:needed]
    else:
        chart_players = balanced[:3]

    # Create radar chart
    print("=" * 80)
    league_avg = compute_league_average(season_players)
    fig = draw_balanced_radar(chart_players, f'EYBL {current_season}: Top 3 Balanced Players', league_avg)

    import os
    os.makedirs('figures', exist_ok=True)
    fig.write_html('figures/balanced_intangibles.html')
    print("Created: figures/balanced_intangibles.html")


if __name__ == '__main__':
    main()
