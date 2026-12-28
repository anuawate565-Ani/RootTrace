from datetime import UTC, datetime, timedelta

from backend.app.growth import practice_growth


class TestGrowth:
    def test_empty(self):
        assert practice_growth([], datetime.now(UTC)) == {
            "days": 0,
            "streak": 0,
            "best": 0,
            "today": False,
        }

    def test_midnight_and_duplicates(self):
        now = datetime(2026, 12, 28, 18, 30, tzinfo=UTC)
        earlier = datetime(2026, 12, 28, 18, 29)
        assert practice_growth([now, earlier, now], now) == {
            "days": 2,
            "streak": 2,
            "best": 2,
            "today": True,
        }

    def test_break_and_return(self):
        start = datetime(2026, 1, 1, tzinfo=UTC)
        days = [start + timedelta(days=i) for i in range(105)]
        tomorrow = days[-1] + timedelta(days=1)
        later = tomorrow + timedelta(days=1)
        assert practice_growth(days, tomorrow)["streak"] == 105
        assert practice_growth(days, later)["streak"] == 0
        assert practice_growth([*days, later], later) == {
            "days": 106,
            "streak": 1,
            "best": 105,
            "today": True,
        }
