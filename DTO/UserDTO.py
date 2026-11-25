from sqlmodel import SQLModel, Field
from typing import Optional

class User(SQLModel,table=True):

    user_code: int|None=Field(
        default = None,
        primary_key = True
    )
     
    user_id: str = Field(
        max_length = 20,
        unique = True
	)

    user_nickname: str = Field(
        max_length = 50
    )

    user_pw: str = Field(
        max_length = 255
    )

    user_phone: str|None = Field(
        default = None,
        max_length = 20
    )

    user_email: str|None = Field(
        max_length = 254
    )

    user_role: str = Field(
        max_length=20
    )

    user_status: str = Field(
        max_length = 20
    )