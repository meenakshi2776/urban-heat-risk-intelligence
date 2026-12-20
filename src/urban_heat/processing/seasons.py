"""Season definitions used for the Landsat composites (India's usual four seasons)."""
import calendar

# name: (first month, last month). Winter runs from December of the previous year.
SEASONS = {"winter": (12, 2), "pre_monsoon": (3, 5), "monsoon": (6, 9), "post_monsoon": (10, 11)}


def season_range(season, year):
    """Date range 'start/end' (inclusive) for a season. Winter of 2026 = Dec 2025 to Feb 2026."""
    first, last = SEASONS[season]
    start_year = year - 1 if first > last else year
    end_day = calendar.monthrange(year, last)[1]
    return f"{start_year}-{first:02d}-01/{year}-{last:02d}-{end_day:02d}"
