from pydantic import BaseModel, ConfigDict, EmailStr, Field


class MailingImportRowIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    external_id: str = Field(..., min_length=1, max_length=128)
    user_id: int = Field(..., gt=0)
    email: EmailStr
    subject: str = Field(..., min_length=1, max_length=255)
    message: str = Field(..., min_length=1)


class MailingImportResultOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    processed: int = 0
    created: int = 0
    skipped: int = 0
    errors: int = 0
