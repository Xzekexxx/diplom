from pydantic import BaseModel, EmailStr, ConfigDict

class Users(BaseModel):
    id: int
    username: str
    email: EmailStr
    password: str

    model_config = ConfigDict(from_attributes=True)

class CreateUser(BaseModel):
    username: str
    email: EmailStr
    password: str