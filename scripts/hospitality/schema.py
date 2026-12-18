"""CSV contract. Bare fields are positive integers, ? permits null, @ marks a parent."""

from dataclasses import asdict, dataclass
from datetime import date, timedelta
from pathlib import Path

from .files import digest, fingerprint

TABLES = {
    "outlet": "name:text",
    "unit": "symbol:g|mL",
    "category": "name:text",
    "dish": "name:text category:@category unit_price",
    "ingredient": "name:text unit:@unit",
    "supplier": "code:text",
    "customer": "alias:text",
    "recipe": "dish:@dish valid_from:date yield_qty",
    "part": "recipe:@recipe ingredient:@ingredient qty unit:@unit",
    "policy": "outlet:@outlet ingredient:@ingredient supplier:@supplier pack safety lead_days",
    "event": (
        "outlet:@outlet customer:@customer booked:date service:date decided:date "
        "kind:wedding|office|birthday|reception expected actual? status:delivered|cancelled quote"
    ),
    "event_menu": "event:@event dish:@dish portions",
    "reservation": "event:@event ingredient:@ingredient qty status:released|consumed",
    "coverage": "outlet:@outlet day:date state:complete|closed promotion:zero",
    "orders": (
        "outlet:@outlet at:time customer?:@customer event?:@event "
        "channel:dine_in|takeaway|delivery|catering status:completed|cancelled "
        "gross:zero discount:zero tax:zero amount_due:zero"
    ),
    "line": "orders:@orders dish:@dish qty price gross discount:zero tax:zero",
    "refund": "line:@line posted:time amount status:posted",
    "purchase": "policy:@policy ordered:date due:date qty cost",
    "lot": "policy:@policy purchase?:@purchase received:time expiry:date qty cost",
    "closing": "policy:@policy qty:zero",
    "movement": "lot:@lot at:time kind:opening|receipt|issue|raw|adjustment "
    "signed:int batch?:@batch",
    "adjustment": "movement:@movement reason:shrinkage",
    "batch": "recipe:@recipe outlet:@outlet at:time event?:@event prepared cost",
    "serving": "batch:@batch line:@line qty",
    "waste": (
        "at:time movement?:@movement batch?:@batch qty unit:g|mL|portion "
        "reason:spoilage|expired|damage|preparation|surplus cost_numerator cost_denominator"
    ),
    "expense": "outlet:@outlet day:date event?:@event kind:labour|rent|utilities|transport amount",
    "rejected": "outlet:@outlet at:time dish:@dish qty reason:stockout|capacity",
}
VERSION = "1.0"
LABEL = "Simulated hospitality operations — not Chinar records"


@dataclass(frozen=True)
class Config:
    profile: str = "small"
    seed: int = 20261218
    start: str = "2024-01-01"
    days: int = 28

    def __post_init__(self):
        if self.profile not in ("small", "full") or not 1 <= self.days <= 3653:
            raise ValueError("unknown profile or invalid duration")
        date.fromisoformat(self.start) + timedelta(days=self.days)

    @property
    def scale(self):
        return (3, 3000, 18, 26) if self.profile == "full" else (1, 80, 4, 9)


def metadata(cfg):
    folder = Path(__file__).parent
    code = fingerprint({n: digest(folder / n) for n in ("schema.py", "menu.py", "simulate.py")})
    spec = dict(config=asdict(cfg), version=VERSION, generator_sha256=code)
    return dict(
        spec,
        dataset_id="B-" + fingerprint(spec)[:16],
        source_type="simulated",
        name=LABEL,
        revision=1,
        schema_version=1,
        source_url=None,
        license="Project demonstration only",
        redistribution="Local generated files excluded from Git",
        currency="INR",
        units="Sales and expenses in paise. Lot, batch and waste costs in milli-paise. "
        "g, mL, portion.",
        timezone="Asia/Kolkata",
        intended="Operational reconciliation and chronological experiments",
        limitations="Fictional assumptions. Fulfilled sales exclude rejected demand.",
        date_coverage=[
            cfg.start,
            str(date.fromisoformat(cfg.start) + timedelta(days=cfg.days - 1)),
        ],
    )
