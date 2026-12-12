from typing import Optional, Literal
from uuid import UUID

from pydantic import Field, ConfigDict
from pydantic import BaseModel, EmailStr


class UserCredsSchema(BaseModel):
    "zakladni udaje o uzivateli"
    email: EmailStr = Field(title="Email",
                            description="prijima jakykoliv email, ktery obsahuje @",
                            examples=["abcde@gmail.com", "example@abcde.cz"], )

    password: str = Field(min_length=5,
                          title="Heslo",
                          description="Musi obsahovat >= 5 symbolu",
                          examples=["abcdef", "qwerty229"])

class ChangeNameSchema(BaseModel):
    name: str = Field(min_length=3, max_length=50, title="Jmeno",
                      description="3 < name < 50 znaku",
                      examples=["ahooj", "RRRRRRRR"])

class ChangePasswordSchema(BaseModel):
    old_password: str = Field(min_length=5,
                          title="Heslo",
                          description="Musi obsahovat >= 5 symbolu",
                          examples=["abcdef", "qwerty229"])
    new_password: str = Field(min_length=5,
                          title="Heslo",
                          description="Musi obsahovat >= 5 symbolu",
                          examples=["abcdef", "qwerty229"])
    confirm_password: str = Field(min_length=5,
                          title="Heslo",
                          description="Musi obsahovat >= 5 symbolu",
                          examples=["abcdef", "qwerty229"])

class UserRegistrationSchema(UserCredsSchema):
    "zakladni udaje o uzivateli + nutny nickname pro registraci"
    name: str = Field(min_length=3, max_length=50, title="Jmeno",
                      description="3 < name < 50 znaku",
                      examples=["ahooj", "RRRRRRRR"])


class UserResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    email: EmailStr
    avatar_url: Optional[str] = None
    elo: int
    wins: int
    losses: int
    draws: int

class VerifyEmailSchema(BaseModel):
    email: EmailStr
    code: str = Field(min_length=6, max_length=6, examples=["123456"])

class ResetPasswordSchema(BaseModel):
    email: EmailStr

class VerifyResetSchema(BaseModel):
    email: EmailStr
    code: str = Field(min_length=6, max_length=6, examples=["123456"])
    new_password: str = Field(min_length=5,
                          title="Heslo",
                          description="Musi obsahovat >= 5 symbolu",
                          examples=["abcdef", "qwerty229"])
    confirm_password: str = Field(min_length=5,
                          title="Potrzeni hesla",
                          description="Musi obsahovat >= 5 symbolu",
                          examples=["abcdef", "qwerty229"])


class ComplaintSchema(BaseModel):
    type: Literal["cheating", "spam", "insult", "stalling", "other"]
    game_id: Optional[UUID] = None
    message_id: Optional[UUID] = None
    reason: str