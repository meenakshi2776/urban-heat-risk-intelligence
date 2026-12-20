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


def test_usable_rule_matches_the_audit():
    # monsoon 2020 (68% valid, 1.2 dates) is rejected; monsoon 2025 (97% valid, 2.2 dates) is kept
    assert not seasons.usable(68.3, 1.17) and not seasons.usable(65.3, 1.0) and not seasons.usable(79.6, 1.09)
    assert seasons.usable(96.6, 2.24) and seasons.usable(98.2, 2.0) and seasons.usable(99.4, 3.95)
