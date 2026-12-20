from urban_heat.processing import seasons


def test_ranges_including_winter_and_leap_year():
    assert seasons.season_range("pre_monsoon", 2026) == "2026-03-01/2026-05-31"
    assert seasons.season_range("monsoon", 2026) == "2026-06-01/2026-09-30"
    assert seasons.season_range("post_monsoon", 2026) == "2026-10-01/2026-11-30"
    assert seasons.season_range("winter", 2026) == "2025-12-01/2026-02-28"
    assert seasons.season_range("winter", 2024) == "2023-12-01/2024-02-29"


def test_every_month_belongs_to_exactly_one_season():
    covered = []
    for first, last in seasons.SEASONS.values():
        month = first
        while True:
            covered.append(month)
            if month == last:
                break
            month = month % 12 + 1
    assert sorted(covered) == list(range(1, 13))
