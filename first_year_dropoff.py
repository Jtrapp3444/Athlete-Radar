"""
First-Year NBA Dropoff Analysis

Compares EYBL radar scores to first NBA season for players in both datasets.
"""

import json
import re
import plotly.graph_objects as go


def clean_name(name):
    """Normalize player name for matching."""
    name = name.lower().strip()
    name = re.sub(r'\s+(jr\.?|sr\.?|ii|iii|iv)$', '', name, flags=re.IGNORECASE)
    name = re.sub(r'[^\w\s]', '', name)
    name = re.sub(r'\s+', ' ', name)
    return name


def get_season_year(season):
    """Extract ending year from season string like '2023-24' -> 2024"""
    return int('20' + season.split('-')[1])


def main():
    # Load both models
    with open('model_data.json') as f:
        eybl_data = json.load(f)
    with open('nba_model_data.json') as f:
        nba_data = json.load(f)

    eybl_players = eybl_data['players']
    nba_players = nba_data['players']

    # Build lookups by cleaned name
    eybl_by_name = {}
    for p in eybl_players:
        cname = clean_name(p['name'])
        if cname not in eybl_by_name:
            eybl_by_name[cname] = []
        eybl_by_name[cname].append(p)

    nba_by_name = {}
    for p in nba_players:
        cname = clean_name(p['name'])
        if cname not in nba_by_name:
            nba_by_name[cname] = []
        nba_by_name[cname].append(p)

    # Find players in both, get latest EYBL and first NBA
    transitions = []

    for cname, eybl_records in eybl_by_name.items():
        if cname not in nba_by_name:
            continue

        nba_records = nba_by_name[cname]

        # Get latest EYBL season
        eybl_sorted = sorted(eybl_records, key=lambda x: get_season_year(x['season']))
        eybl_latest = eybl_sorted[-1]
        eybl_year = get_season_year(eybl_latest['season'])

        # Get first NBA season (must be after or close to EYBL)
        nba_sorted = sorted(nba_records, key=lambda x: get_season_year(x['season']))

        # Filter to NBA seasons that could reasonably follow EYBL
        # (within 3 years - allowing for college)
        valid_nba = [p for p in nba_sorted if get_season_year(p['season']) >= eybl_year]

        if not valid_nba:
            # Check if this is a false positive (NBA career ended before EYBL)
            # Skip players whose NBA career predates their EYBL (name collision)
            nba_latest_year = get_season_year(nba_sorted[-1]['season'])
            if nba_latest_year < eybl_year - 1:
                continue  # Likely a different person
            continue

        nba_first = valid_nba[0]

        transitions.append({
            'name': eybl_latest['name'],
            'eybl_season': eybl_latest['season'],
            'eybl_team': eybl_latest['team'],
            'eybl_radar': eybl_latest['radar'],
            'nba_season': nba_first['season'],
            'nba_team': nba_first['team'],
            'nba_radar': nba_first['radar'],
            'dropoff': eybl_latest['radar'] - nba_first['radar'],
        })

    # Sort by dropoff (largest first)
    transitions.sort(key=lambda x: x['dropoff'], reverse=True)

    print(f"Found {len(transitions)} valid EYBL → NBA transitions\n")

    for t in transitions:
        print(f"{t['name']}")
        print(f"  EYBL {t['eybl_season']}: {t['eybl_radar']:.1f}")
        print(f"  NBA  {t['nba_season']}: {t['nba_radar']:.1f}")
        print(f"  Dropoff: {t['dropoff']:+.1f}")
        print()

    if not transitions:
        print("No valid transitions found.")
        return

    # Create bar chart
    names = [t['name'] for t in transitions]
    dropoffs = [t['dropoff'] for t in transitions]
    eybl_radars = [t['eybl_radar'] for t in transitions]
    nba_radars = [t['nba_radar'] for t in transitions]

    # Color based on dropoff magnitude
    colors = ['#dc2626' if d > 30 else '#f97316' if d > 15 else '#22c55e' for d in dropoffs]

    fig = go.Figure()

    # Dropoff bars
    fig.add_trace(go.Bar(
        x=names,
        y=dropoffs,
        marker_color=colors,
        text=[f'{d:+.1f}' for d in dropoffs],
        textposition='outside',
        name='Radar Dropoff'
    ))

    # Add annotations for EYBL and NBA values
    annotations = []
    for i, t in enumerate(transitions):
        annotations.append(dict(
            x=i,
            y=-5,
            text=f"EYBL: {t['eybl_radar']:.0f} → NBA: {t['nba_radar']:.0f}",
            showarrow=False,
            font=dict(size=9, color='gray'),
            yshift=-20
        ))

    fig.update_layout(
        title=dict(
            text='First-Year NBA Dropoff: EYBL Radar → NBA Radar',
            font=dict(size=18, weight='bold'),
            x=0.5
        ),
        xaxis=dict(
            title='Player',
            tickangle=-45,
            tickfont=dict(size=11)
        ),
        yaxis=dict(
            title='Radar Score Dropoff (EYBL - NBA)',
            range=[min(0, min(dropoffs) - 10), max(dropoffs) + 15],
            tickfont=dict(size=11)
        ),
        annotations=annotations,
        showlegend=False,
        width=900,
        height=600,
        paper_bgcolor='white',
        plot_bgcolor='white',
        margin=dict(b=120)
    )

    # Add horizontal line at 0
    fig.add_hline(y=0, line_dash='dash', line_color='gray', line_width=1)

    # Add color legend as annotation
    fig.add_annotation(
        x=1, y=1.08,
        xref='paper', yref='paper',
        text='<span style="color:#22c55e">●</span> <15  <span style="color:#f97316">●</span> 15-30  <span style="color:#dc2626">●</span> >30',
        showarrow=False,
        font=dict(size=11),
        align='right'
    )

    fig.write_html('figures/first_year_dropoff.html')
    print(f"\nCreated: figures/first_year_dropoff.html")

    # Summary stats
    avg_dropoff = sum(dropoffs) / len(dropoffs)
    print(f"\nSummary:")
    print(f"  Average dropoff: {avg_dropoff:.1f} points")
    print(f"  Range: {min(dropoffs):.1f} to {max(dropoffs):.1f}")


if __name__ == '__main__':
    main()
