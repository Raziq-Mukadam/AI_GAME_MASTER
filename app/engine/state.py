from pydantic import BaseModel, Field


class GameState(BaseModel):
    session_id: str
    current_room: str
    health: int = Field(default=100, ge=0, le=100)
    max_health: int = Field(default=100, ge=1)
    coins: int = Field(default=20, ge=0)
    inventory: list[str] = Field(default_factory=list)
    item_locations: dict[str, str | None] = Field(default_factory=dict)
    unlocked_doors: list[str] = Field(default_factory=list)
    triggered_hazards: list[str] = Field(default_factory=list)
    game_won: bool = False
    game_over: bool = False
    turn_count: int = 0
