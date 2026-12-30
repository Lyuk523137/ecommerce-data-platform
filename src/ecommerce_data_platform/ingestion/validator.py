from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Annotated, Any, Literal, Self

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    field_validator,
    model_validator,
)

from ecommerce_data_platform.ingestion.entities import EntityConfig

PositiveBigInt = Annotated[
    int,
    Field(gt=0, le=9_223_372_036_854_775_807),
]

PositiveInteger = Annotated[
    int,
    Field(gt=0, le=2_147_483_647),
]

NonEmptyString = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
    ),
]

CountryCode = Annotated[
    str,
    StringConstraints(pattern=r"^[A-Z]{2}$"),
]

EmailString = Annotated[
    str,
    StringConstraints(
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    ),
]


class SourceRecord(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
    )

    created_at: AwareDatetime
    updated_at: AwareDatetime

    @field_validator(
        "created_at",
        "updated_at",
        mode="before",
    )
    @classmethod
    def parse_timestamp(
        cls,
        value: Any,
    ) -> datetime:

        if isinstance(value, str):
            value = datetime.fromisoformat(value)

        if not isinstance(value, datetime):
            # Pydantic only converts ValueError into a validation error.
            raise ValueError(  # noqa: TRY004
                "Timestamp must be an ISO 8601 datetime."
            )

        if value.utcoffset() is None:
            raise ValueError("Timestamp must be timezone-aware.")

        return value.astimezone(UTC)

    @model_validator(mode="after")
    def validate_timestamps(self) -> Self:

        if self.updated_at < self.created_at:
            raise ValueError("updated_at cannot be earlier than created_at.")

        return self


class CustomerRecord(SourceRecord):
    customer_id: PositiveBigInt
    name: NonEmptyString
    email: EmailString
    country: CountryCode


class ProductRecord(SourceRecord):
    product_id: PositiveBigInt
    name: NonEmptyString
    category: NonEmptyString
    price_cents: PositiveBigInt


class OrderRecord(SourceRecord):
    order_id: PositiveBigInt
    customer_id: PositiveBigInt

    status: Literal[
        "delivered",
        "shipped",
        "paid",
        "pending",
        "cancelled",
    ]

    total_cents: PositiveBigInt


class OrderItemRecord(SourceRecord):
    order_item_id: PositiveBigInt
    order_id: PositiveBigInt
    product_id: PositiveBigInt
    quantity: PositiveInteger
    unit_price_cents: PositiveBigInt


class PaymentRecord(SourceRecord):
    payment_id: PositiveBigInt
    order_id: PositiveBigInt
    amount_cents: PositiveBigInt

    payment_method: Literal[
        "credit_card",
        "debit_card",
        "paypal",
        "bank_transfer",
    ]

    status: Literal[
        "succeeded",
        "pending",
        "failed",
    ]


VALIDATION_MODELS: dict[str, type[SourceRecord]] = {
    "customers": CustomerRecord,
    "products": ProductRecord,
    "orders": OrderRecord,
    "order_items": OrderItemRecord,
    "payments": PaymentRecord,
}


@dataclass(frozen=True)
class RejectedRecord:
    source_id: str | None
    payload: Any
    reason: str


@dataclass
class ValidationResult:
    valid_records: list[dict[str, Any]] = field(
        default_factory=list,
    )

    rejected_records: list[RejectedRecord] = field(
        default_factory=list,
    )


def validate_page(
    entity: EntityConfig,
    records: list[Any],
) -> ValidationResult:

    model = VALIDATION_MODELS[entity.name]

    result = ValidationResult()

    for record in records:
        try:
            validated = model.model_validate(record)

        except ValidationError as error:
            source_id = None

            if isinstance(record, dict):
                identifier = record.get(entity.primary_key)

                if identifier is not None:
                    source_id = str(identifier)

            result.rejected_records.append(
                RejectedRecord(
                    source_id=source_id,
                    payload=record,
                    reason=error.json(
                        include_input=False,
                        include_url=False,
                    ),
                )
            )

            continue

        result.valid_records.append(validated.model_dump(mode="python"))

    return result
