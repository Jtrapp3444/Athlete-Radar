"""
NBA: Radar Plots (4-Axis)

Python equivalent of show.py for NBA data.

Run: python nba_show.py
"""

import json
import os
import plotly.graph_objects as go

# Axis configuration (4 axes - no intangibles for NBA yet)
AXIS_NAMES = ['Offensive', 'Playmaking', 'Defense', 'Rebounding']
AXIS_KEYS = ['off', 'play', 'def', 'reb']


def load_model_data(filepath='nba_model_data.json'):
    """Load model data from JSON."""
    with open(filepath) as f:
        return json.load(f)


def get_player_values(player):
    """Extract axis values for a player, normalized to 0-1."""
    return [player[k] / 100 for k in AXIS_KEYS]


def cubic_scale(values):
    """Apply cubic scaling for visual emphasis."""
    return [v ** 3 for v in values]


def compute_league_average(players):
    """Compute minutes-weighted league average for each axis."""
    total_mp = sum(p['mpg'] for p in players)
    avg = []
    for key in AXIS_KEYS:
        weighted = sum(p[key] * p['mpg'] for p in players)
        avg.append(weighted / total_mp / 100)  # normalized 0-1
    return avg


def draw_radar4(players, title, league_avg=None, max_players=3):
    """
    Draw a 4-axis radar chart for multiple players.

    Args:
        players: List of player dicts from model_data
        title: Chart title
        league_avg: Optional league average values (normalized 0-1)
        max_players: Maximum players to show (default 3 per philosophy)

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

    # Distinct colors (philosophy: max 3 players)
    colors = ['#1a7a1a', '#2563eb', '#dc2626']  # Green, Blue, Red

    for i, player in enumerate(players[:max_players]):
        vals = get_player_values(player)
        r = cubic_scale(vals + [vals[0]])  # close polygon

        label = f"{player['name']} ({player['team']})"

        fig.add_trace(go.Scatterpolar(
            r=r,
            theta=theta,
            mode='lines+markers',
            name=label,
            line=dict(color=colors[i % len(colors)], width=3),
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
    """Generate 4-axis radar charts for NBA."""
    data = load_model_data()
    players = data['players']

    # Use most recent season
    current_season = data['seasons'][-1]
    season_players = [p for p in players if p['season'] == current_season]

    print(f"Generating 4-axis radar charts for NBA {current_season}")
    print(f"  Players in season: {len(season_players)}")

    # Compute league average (4 axes)
    league_avg = compute_league_average(season_players)

    os.makedirs('figures/nba', exist_ok=True)

    # Figure 1: Top 3 by Minutes
    top3_mp = top_n_by(season_players, 'mpg', 3)
    fig1 = draw_radar4(top3_mp, f'NBA: Top 3 by Minutes ({current_season})', league_avg)
    fig1.write_html('figures/nba/top3_minutes.html')
    print("  Created: figures/nba/top3_minutes.html")

    # Figure 2: Top 3 by Radar
    top3_radar = top_n_by(season_players, 'radar', 3)
    fig2 = draw_radar4(top3_radar, f'NBA: Top 3 by Radar ({current_season})', league_avg)
    fig2.write_html('figures/nba/top3_radar.html')
    print("  Created: figures/nba/top3_radar.html")

    # Figure 3: Archetypes
    top_off = top_n_by(season_players, 'off', 1)[0]
    top_play = top_n_by(season_players, 'play', 1)[0]
    top_def = top_n_by(season_players, 'def', 1)[0]

    archetypes = []
    seen = set()
    for p in [top_off, top_play, top_def]:
        if p['name'] not in seen:
            seen.add(p['name'])
            archetypes.append(p)

    fig3 = draw_radar4(archetypes, f'NBA: Archetypes ({current_season})', league_avg)
    fig3.write_html('figures/nba/archetypes.html')
    print("  Created: figures/nba/archetypes.html")

    print(f"\nNBA radar plots generated in figures/nba/")


if __name__ == '__main__':
    main()
