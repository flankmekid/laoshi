from datetime import datetime, timedelta, timezone

from app.services.estimate import TestSignal, compute_estimate

TOTALS = {1: 100, 2: 100, 3: 100, 4: 100, 5: 100, 6: 100, 7: 100}


def signal(band, passed, when=None, id=1):
    return TestSignal(band=band, passed=passed, created_at=when, id=id)


def test_empty_deck_is_level_zero():
    estimate = compute_estimate(TOTALS, {})
    assert estimate.level == 0
    assert estimate.label == "HSK 0"
    assert estimate.progress == 0


def test_base_level_is_highest_band_at_eighty_percent():
    known = {1: 80, 2: 79, 3: 85}
    estimate = compute_estimate(TOTALS, known)
    assert estimate.level == 3
    # Progress is coverage of the next band (band 4: 0%).
    assert estimate.progress == 0


def test_progress_is_coverage_of_next_band():
    estimate = compute_estimate(TOTALS, {1: 100, 2: 25})
    assert estimate.level == 1
    assert estimate.progress == 0.25


def test_passed_test_confirms_a_higher_level():
    estimate = compute_estimate(TOTALS, {1: 100}, [signal(3, True)])
    assert estimate.level == 3


def test_failed_test_caps_level_below_band():
    estimate = compute_estimate(TOTALS, {1: 100, 2: 100, 3: 100}, [signal(2, False)])
    assert estimate.level == 1


def test_cap_wins_over_a_conflicting_pass():
    estimate = compute_estimate(
        TOTALS,
        {1: 100, 2: 100, 3: 100},
        [signal(2, False), signal(4, True)],
    )
    assert estimate.level == 1


def test_latest_result_for_a_band_is_used():
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    estimate = compute_estimate(
        TOTALS,
        {1: 100, 2: 100},
        [
            signal(2, False, now - timedelta(days=10), id=1),
            signal(2, True, now, id=2),
        ],
    )
    assert estimate.level == 2


def test_seventh_band_is_labelled_7_9():
    known = {band: 100 for band in TOTALS}
    estimate = compute_estimate(TOTALS, known)
    assert estimate.level == 7
    assert estimate.label == "HSK 7-9"
    assert estimate.progress == 1.0


def test_empty_bands_do_not_count_as_known():
    estimate = compute_estimate({1: 0}, {})
    assert estimate.level == 0


def test_only_chinese_when_almost_all_of_level_band_is_known():
    assert compute_estimate(TOTALS, {1: 90}).only_chinese is True
    assert compute_estimate(TOTALS, {1: 89}).only_chinese is False


def test_learning_words_are_reported_without_changing_the_level():
    estimate = compute_estimate(TOTALS, {1: 100, 2: 12}, learning={2: 40})
    assert estimate.level == 1
    assert estimate.progress == 0.12
    next_band = next(b for b in estimate.bands if b.band == 2)
    assert next_band.known == 12
    assert next_band.learning == 40

    from app.services.progress import estimate_payload

    payload = estimate_payload(estimate)
    band_two = next(item for item in payload["bands"] if item["band"] == 2)
    assert band_two["known"] == 12
    assert band_two["learning"] == 40
