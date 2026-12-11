from pydantic import BaseModel


class UserOut(BaseModel):
    id: int
    username: str
    email: str | None = None
    avatar_url: str | None = None

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
