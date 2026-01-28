"""
EYBL: Radar Plots (5-Axis with Intangibles)

Python equivalent of show.m - generates 5-axis radar charts using Plotly.

Run: python show.py

5th axis (Intangibles) is only shown when validated via prior-year residual agreement.
Unvalidated players show Int=50 (neutral).
"""

import json
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# Axis configuration (5 axes)
AXIS_NAMES = ['Offensive', 'Playmaking', 'Defense', 'Rebounding', 'Intangibles']
AXIS_KEYS = ['off', 'play', 'def', 'reb', 'int']


def load_model_data(filepath='model_data.json'):
    """Load model data from JSON."""
    with open(filepath) as f:
        return json.load(f)


def get_player_values(player):
    """Extract axis values for a player, normalized to 0-1."""
    return [player[k] / 100 for k in AXIS_KEYS]


def cubic_scale(values):
    """Apply cubic scaling for visual emphasis (matches MATLAB)."""
    return [v ** 3 for v in values]


def compute_league_average(players):
    """Compute minutes-weighted league average for each axis."""
    total_mp = sum(p['mpg'] for p in players)
    avg = []
    for key in AXIS_KEYS:
        weighted = sum(p[key] * p['mpg'] for p in players)
        avg.append(weighted / total_mp / 100)  # normalized 0-1
    return avg


def draw_radar5(players, title, league_avg=None):
    """
    Draw a 5-axis radar chart for multiple players.

    Args:
        players: List of player dicts from model_data
        title: Chart title
        league_avg: Optional league average values (normalized 0-1)

    Returns:
        Plotly figure
    """
    fig = go.Figure()

    # Close the polygon by repeating first axis
    theta = AXIS_NAMES + [AXIS_NAMES[0]]

    # Add league average baseline if provided
    if league_avg is not None:
        avg_r = cubic_scale(league_avg + [league_avg[0]])
        fig.add_trace(go.Scatterpolar(
            r=avg_r,
            theta=theta,
            mode='lines',
            name='League Avg',
            line=dict(color='gray', width=2, dash='dot')
        ))

    # Add each player
    colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
              '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf']

    for i, player in enumerate(players):
        vals = get_player_values(player)
        r = cubic_scale(vals + [vals[0]])  # close polygon

        # Include weight in label if player has validated intangibles
        weight = player.get('weight', 0)
        if weight > 0:
            label = f"{player['name']} (w={weight:.2f})"
        else:
            label = player['name']

        fig.add_trace(go.Scatterpolar(
            r=r,
            theta=theta,
            mode='lines+markers',
            name=label,
            line=dict(color=colors[i % len(colors)], width=2),
            marker=dict(size=6)
        ))

    fig.update_layout(
        title=dict(text=title, font=dict(size=14, weight='bold')),
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 1],
                tickvals=[0, 0.25, 0.5, 0.75, 1.0],
                ticktext=['0', '25', '50', '75', '100']
            )
        ),
        showlegend=True,
        legend=dict(x=1.1, y=0.5),
        width=750,
        height=550
    )

    return fig


def find_players_by_name(players, names):
    """Find players by name (partial match)."""
    result = []
    for name in names:
        for p in players:
            if name.lower() in p['name'].lower():
                result.append(p)
                break
    return result


def top_n_by(players, key, n=5, season=None):
    """Get top N players by a given key."""
    filtered = players
    if season:
        filtered = [p for p in players if p['season'] == season]
    return sorted(filtered, key=lambda p: p[key], reverse=True)[:n]


def main():
    """Generate 5-axis radar charts."""
    data = load_model_data()
    players = data['players']

    # Use most recent season
    current_season = data['seasons'][-1]
    season_players = [p for p in players if p['season'] == current_season]

    print(f"Generating 5-axis radar charts for {current_season}")
    print(f"  Players in season: {len(season_players)}")

    # Compute league average (5 axes)
    league_avg = compute_league_average(season_players)

    # Figure 1: Top 5 by Minutes
    top5_mp = top_n_by(season_players, 'mpg', 5)
    fig1 = draw_radar5(top5_mp, f'EYBL: Top 5 by Minutes ({current_season})', league_avg)
    fig1.write_html('figures/top5_minutes.html')
    print("  Created: figures/top5_minutes.html")

    # Figure 2: Top 5 by Adaptive Radar
    top5_radar = top_n_by(season_players, 'radar_adaptive', 5)
    fig2 = draw_radar5(top5_radar, f'EYBL: Top 5 by Radar ({current_season})', league_avg)
    fig2.write_html('figures/top5_radar.html')
    print("  Created: figures/top5_radar.html")

    # Figure 3: Archetypes (top offensive, top defensive, top overall)
    top_off = top_n_by(season_players, 'off', 1)[0]
    top_def = top_n_by(season_players, 'def', 1)[0]
    top_radar = top_n_by(season_players, 'radar_adaptive', 1)[0]
    archetypes = [top_off, top_def, top_radar]
    # Remove duplicates while preserving order
    seen = set()
    unique_archetypes = []
    for p in archetypes:
        if p['name'] not in seen:
            seen.add(p['name'])
            unique_archetypes.append(p)

    fig3 = draw_radar5(unique_archetypes, f'EYBL: Archetypes ({current_season})', league_avg)
    fig3.write_html('figures/archetypes.html')
    print("  Created: figures/archetypes.html")

    # Figure 4: High Intangibles (players with weight >= 0.3 and Int > 60)
    high_int = [p for p in season_players if p.get('weight', 0) >= 0.3 and p.get('int', 50) > 60]
    if high_int:
        high_int_sorted = sorted(high_int, key=lambda p: p['int'], reverse=True)[:5]
        fig4 = draw_radar5(high_int_sorted, f'EYBL: High Intangibles ({current_season})', league_avg)
        fig4.write_html('figures/high_intangibles.html')
        print("  Created: figures/high_intangibles.html")
    else:
        print("  Skipped: figures/high_intangibles.html (no validated high-Int players)")

    print(f"\nEYBL: Radar plots generated in figures/")


if __name__ == '__main__':
    import os
    os.makedirs('figures', exist_ok=True)
    main()
