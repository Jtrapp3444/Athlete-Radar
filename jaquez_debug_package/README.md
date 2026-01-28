# Jaquez Debug Package

This package contains all the data and code needed to compare our Jaquez analysis to your expected values.

## Quick Start

```bash
cd Athlete-Radar
source venv/bin/activate
python jaquez_debug_package/jaquez_debug.py
```

This will:
1. Print all checkpoint values to console
2. Create `debug_data.json` with all intermediate values
3. Create `jaquez_debug_chart.html` for visual comparison

---

## Known Discrepancies

| Metric | Our Value | Marc Expected | Difference |
|--------|-----------|---------------|------------|
| Yr1 Radar | 57.6 | ~47 | +10.6 |
| Yr2 Radar | 52.0 | ~52 | **MATCH** |
| Yr3 Radar | 70.1 | ~60 | +10.1 |
| R² | 86% | 45-55% | +31-41% |
| Pattern | U-curve | Smooth growth | Different |

---

## Where We Think The Confusion Is

### Issue A: Data Format (FIXED)

**Problem:** We initially thought historical files (2013-2024) had TOTAL stats.
**Reality:** They already have PER-GAME stats.

**Checkpoint to verify:**
```
Luka Doncic 2024: MP=37.5, G=70
If MP was total, it would be 37.5 * 70 = 2625 total minutes
Since MP=37.5 with G=70, stats are already per-game
```

### Issue B: Name Matching (FIXED)

**Problem:** "Jaime Jaquez" (2023-24) vs "Jaime Jaquez Jr." (2025)
**Solution:** We strip suffixes like "Jr.", "Sr.", "III"

**Checkpoint to verify:**
```
Jaquez should have 3 seasons (2023, 2024, 2025)
Years in league should be: 1, 2, 3
```

### Issue C: ECDF Transform

**Our implementation:**
```python
ranks = tiedrank(x)  # 1-indexed, average for ties
pct = (ranks / n) * 100
```

**Checkpoint:** Median should be ~50 for each year

### Issue D: Per-Season Ranking

**Critical:** We rank players WITHIN each season, not across all years.

Each year has its own pool (~300-430 players after filtering).

---

## Files in This Package

| File | Purpose |
|------|---------|
| `jaquez_debug.py` | Annotated Python code with all checkpoints |
| `debug_data.json` | All intermediate values (raw, ECDF, etc.) |
| `jaquez_debug_chart.html` | Visual comparison of our values vs Marc's |
| `README.md` | This file |

---

## Checkpoint Values to Verify

### 1. Player Counts by Year
Expected: ~300-430 players per year after filtering

### 2. Jaquez Raw Stats (from CSV)
```
Year  G    MP    FGA   FTA   AST   TOV   STL   BLK   DRB
2023  75   28.2  9.3   2.3   2.6   1.5   1.0   0.3   2.7
2024  66   20.7  7.0   2.2   2.5   1.5   0.9   0.2   3.1
2025  78   29.2  12.1  3.4   5.0   2.2   0.8   0.2   4.4
```

### 3. Jaquez Raw Axis Values
```
Year  raw_Off           raw_Play          raw_Def   raw_Reb
2023  9.3+0.44*2.3=10.3  2.6-0.5*1.5=1.85  1.3       2.7
2024  7.0+0.44*2.2=8.0   2.5-0.5*1.5=1.75  1.1       3.1
2025  12.1+0.44*3.4=13.6 5.0-0.5*2.2=3.9   1.0       4.4
```

### 4. Filter Criteria
- Historical (2013-2024): G >= 20, MP >= 10
- Current (2025): G >= 5, MP >= 10

---

## The U-Curve Pattern

Our data shows:
- Yr1 → Yr2: **-5.6** Radar (dip)
- Yr2 → Yr3: **+18.1** Radar (recovery/leap)

Marc expected smooth growth: 47 → 52 → 60 (+5, +8)

The U-curve is visible in both:
- MPG: 28.2 → 20.7 → 29.2
- Radar: 57.6 → 52.0 → 70.1

---

## Questions for Marc

1. **Data source:** Are you using the same CSV files? The 2025 file is `25-26 nba stats for eybl.csv`

2. **Filtering:** Are your G/MP thresholds the same?

3. **Ranking pool:** Are you ranking per-season or across all years?

4. **ECDF:** Is your ECDF formula `tiedrank / n * 100`?

5. **Name matching:** How do you handle "Jr.", "Sr." suffixes across years?

---

## Contact

If the checkpoint values don't match, the `debug_data.json` file contains:
- Every player loaded from each year
- Raw values before transformation
- ECDF values after transformation
- Years in league calculation

Compare these intermediate values to find where the divergence occurs.
