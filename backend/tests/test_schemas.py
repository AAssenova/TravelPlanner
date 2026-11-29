from datetime import date
import pytest
from pydantic import ValidationError

from app.api.schemas import TripCreate


def test_trip_validation_rejects_reversed_dates():
    with pytest.raises(ValidationError):
        TripCreate(
            destination="Rome",
            departure_date=date(2026, 12, 14),
            return_date=date(2026, 12, 10),
            travelers=2,
            budget=600,
            currency="eur",
        )


def test_trip_currency_is_normalized():
    trip = TripCreate(
        destination="Rome",
        departure_date=date(2026, 12, 10),
        return_date=date(2026, 12, 14),
        travelers=2,
        budget=600,
        currency="eur",
    )
    assert trip.currency == "EUR"
