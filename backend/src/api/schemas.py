"""Request and response models of the HTTP API. Shared models live in backend/src/schemas.py."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Annotated, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
    StringConstraints,
)

from backend.src.db.orm.tables import RouteRow
from backend.src.schemas import RouteState

MIN_AGE = 18
MAX_AGE = 120  # older is a typing mistake
OFFLINE_AFTER = timedelta(seconds=90)  # the worker looks after every route each 30 seconds


def age_on(born: date, today: date) -> int:
    """Whole years. Somebody born on 29 February turns a year older on 1 March."""
    return today.year - born.year - ((today.month, today.day) < (born.month, born.day))


def adult(born: date) -> date:
    age = age_on(born, datetime.now(UTC).date())
    if age < MIN_AGE:
        raise ValueError(f"You must be at least {MIN_AGE} years old")
    if age > MAX_AGE:
        raise ValueError("Check the year of birth")
    return born


Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
Username = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, pattern=r"^[A-Za-z0-9_]{3,30}$")]
NewPassword = Annotated[SecretStr, Field(min_length=8, max_length=128)]
GivenPassword = Annotated[SecretStr, Field(min_length=1, max_length=128)]  # argon2 is slow: a cap keeps it short


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------- accounts ----------
class RegisterIn(Body):
    first_name: Name
    last_name: Name
    email: Annotated[EmailStr, AfterValidator(str.lower)]
    username: Username
    password: NewPassword
    date_of_birth: Annotated[date, AfterValidator(adult)]


class LoginIn(Body):
    login: str = Field(min_length=1, max_length=320)  # the email or the username
    password: GivenPassword


class PasswordIn(Body):
    current_password: GivenPassword
    new_password: NewPassword


class DeleteIn(Body):
    password: GivenPassword


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    first_name: str
    last_name: str
    email: str
    username: str
    date_of_birth: date
    created_at: datetime


class TokenOut(BaseModel):
    """access_token is empty for a browser, which only uses the cookie."""

    access_token: str
    user: UserOut


# ---------- Telegram ----------
class CodeIn(Body):
    api_id: int = Field(gt=0, lt=2**31)
    api_hash: SecretStr = Field(min_length=10, max_length=100)
    phone: SecretStr = Field(min_length=5, max_length=30)


class EnterCodeIn(Body):
    code: SecretStr = Field(min_length=1, max_length=20)


class TwoStepIn(Body):
    password: SecretStr = Field(min_length=1, max_length=256)


class TelegramOut(BaseModel):
    connected: bool
    password_needed: bool = False  # the code was right; now POST /api/telegram/password


# ---------- channels and copying ----------
class ChannelOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    private: bool
    protected: bool  # the owner has turned copying off: it cannot be a From
    can_post: bool  # it can be the To


class RouteIn(Body):
    sources: list[int] = Field(min_length=1, max_length=20)
    destination: int


class PickedOut(BaseModel):
    id: int
    title: str


class RouteOut(BaseModel):
    sources: list[PickedOut]
    destination: PickedOut
    enabled: bool
    state: RouteState
    note: str | None  # why it is not copying
    last_copied_at: datetime | None
    copied: int  # messages since the start; the app shows how many came since it last looked

    @classmethod
    def of(cls, row: RouteRow, now: datetime) -> Self:
        return cls(
            sources=[PickedOut(id=s.chat_id, title=s.title) for s in row.sources],
            destination=PickedOut(id=row.chat_id, title=row.title),
            enabled=row.enabled, state=state_now(row, now), note=row.note, last_copied_at=row.last_copied_at,
            copied=row.copied,
        )


def state_now(row: RouteRow, now: datetime) -> RouteState:
    """What the worker wrote last, unless it has gone quiet: then "copying" would be a lie."""
    if row.enabled and (row.checked_at is None or now - row.checked_at > OFFLINE_AFTER):
        return RouteState.OFFLINE
    return RouteState(row.state)


class HealthOut(BaseModel):
    status: str
    version: str
    sign_up_open: bool
