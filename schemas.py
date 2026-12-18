"""Validation for the HTTP contracts."""

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


Weight = Annotated[Decimal, Field(gt=0, max_digits=14, decimal_places=3)]
Money = Annotated[Decimal, Field(gt=0, max_digits=18, decimal_places=2)]
Day = Annotated[int, Field(strict=True, ge=1, le=3)]
Birds = Annotated[int, Field(strict=True, gt=0, le=2_000_000_000)]


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ChatHistoryMessage(Payload):
    role: Literal["user", "model"]
    text: str = Field(min_length=1, max_length=1200)


class ChatRequest(Payload):
    message: str | None = Field(default=None, min_length=1, max_length=2000)
    advisor_topic: Literal["today", "profit", "stock", "purchase", "cycle"] | None = None
    conversation_id: UUID | None = None
    history: list[ChatHistoryMessage] = Field(default_factory=list, max_length=6)
    messages: list[ChatHistoryMessage] | None = Field(
        default=None, min_length=1, max_length=8
    )

    @model_validator(mode="after")
    def validate_chat_turns(self):
        if self.messages is not None:
            if self.message is not None or self.history:
                raise ValueError("Gunakan satu format pesan dalam satu permintaan.")
            if self.messages[-1].role != "user":
                raise ValueError("Pesan terakhir harus berasal dari user.")
            conversation = self.messages
        else:
            if self.message is None:
                raise ValueError("Pesan wajib diisi.")
            conversation = self.history
            if conversation and conversation[-1].role != "model":
                raise ValueError("Riwayat harus berakhir dengan pesan model.")

        for index, item in enumerate(conversation):
            expected = "user" if index % 2 == 0 else "model"
            if item.role != expected:
                raise ValueError("Percakapan harus bergantian antara user dan model.")
        return self

    @property
    def current_message(self) -> str:
        if self.messages is not None:
            return self.messages[-1].text
        assert self.message is not None
        return self.message

    @property
    def prior_messages(self) -> list[ChatHistoryMessage]:
        if self.messages is not None:
            return self.messages[:-1]
        return self.history


class Cycle(Payload):
    name: str = Field(min_length=1, max_length=100)
    startedAt: date
    totalKg: Weight
    totalBirds: Birds
    totalCapital: Money


class CycleName(Payload):
    name: str = Field(min_length=1, max_length=100)


class HistoryExport(Payload):
    sale_ids: list[str]


class DailyAction(Payload):
    day: Day


class OperationalDate(DailyAction):
    operationalDate: date
    confirmed: bool = False


class Order(DailyAction):
    id: UUID
    quantity: Birds
    weight: Weight
    customerName: str = Field(default="", max_length=120)


class Loss(DailyAction):
    id: UUID
    kind: Literal["mortality", "shrinkage"]
    weight: Weight
    birds: int = Field(default=0, strict=True, ge=0, le=2_000_000_000)

    @model_validator(mode="after")
    def check_birds(self):
        if (self.kind == "mortality") != (self.birds > 0):
            raise ValueError("Jumlah ekor wajib diisi untuk ayam mati.")
        return self


class LossTotals(DailyAction):
    shrinkage_kg: Decimal = Field(ge=0, max_digits=14, decimal_places=3)
    mortality_kg: Decimal = Field(ge=0, max_digits=14, decimal_places=3)


class Prediction(Payload):
    total_ayam_kg: float = Field(strict=True, gt=0, allow_inf_nan=False)
    harga_beli_per_kg: float = Field(strict=True, gt=0, allow_inf_nan=False)
    harga_jual_per_kg: float = Field(strict=True, gt=0, allow_inf_nan=False)
    penjualan_kg: list[Annotated[float, Field(strict=True, ge=0, allow_inf_nan=False)] | None] = Field(min_length=1, max_length=3)
    hari_mulai: int = Field(default=0, strict=True, ge=0, le=6)

    @model_validator(mode="after")
    def check_sales(self):
        sales = self.penjualan_kg
        recorded = [sale for sale in sales if sale is not None]
        if not recorded or sales[:len(recorded)] != recorded:
            raise ValueError("Isi penjualan mulai hari pertama secara berurutan.")
        if sum(recorded) > self.total_ayam_kg + 1e-9:
            raise ValueError("Penjualan melebihi stok awal.")
        return self

