from typing import Literal
from pydantic import BaseModel, Field


class GameAction(BaseModel):
    action: Literal[
        "move",
        "take",
        "use",
        "buy",
        "sell",
        "talk",
        "look",
        "inventory",
        "status",
        "unlock"
    ]

    target: str | None = None
    direction: str | None = None
    quantity: int = Field(default=1, ge=1)
