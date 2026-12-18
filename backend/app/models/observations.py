"""A1 evidence without a presumed service date, fulfilment state or sale."""

from datetime import date, time

from sqlalchemy.orm import Mapped

from .base import Fact, Money, check, fact, ref


class ReceiptObservation(Fact):
    __tablename__ = "receipt_observation"
    outlet_id: Mapped[int]
    observed_on: Mapped[date]
    started: Mapped[time]
    ended: Mapped[time]
    return_flag: Mapped[bool]
    drive_thru: Mapped[bool]
    subtotal: Mapped[Money]
    discount: Mapped[Money]
    tax: Mapped[Money]
    total: Mapped[Money]
    item_rows: Mapped[int]
    __table_args__ = fact(
        ref("outlet"),
        check("identity_total", "subtotal - discount + tax = total AND item_rows >= 0"),
    )


class ItemObservation(Fact):
    __tablename__ = "item_observation"
    receipt_id: Mapped[int]
    menu_code: Mapped[str]
    source_count: Mapped[int]
    source_price: Mapped[Money]
    source_total: Mapped[Money]
    __table_args__ = fact(
        ref("receipt_observation", "receipt_id"),
        check(
            "line",
            "source_count > 0 AND source_price >= 0 AND source_total = source_count * source_price",
        ),
    )
