from datetime import datetime
from unicodedata import category

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProfileFields(BaseModel):
    display_name: str | None = Field(default=None, max_length=80)
    preferred_nickname: str | None = Field(default=None, max_length=80)
    pronouns: str | None = Field(default=None, max_length=40)
    preferred_language: str | None = Field(default=None, max_length=60)
    interests: str | None = Field(default=None, max_length=300)
    personal_description: str | None = Field(default=None, max_length=500)
    communication_preferences: str | None = Field(default=None, max_length=300)


class ProfileUpdate(ProfileFields):
    model_config = ConfigDict(extra="forbid")

    @field_validator("*", mode="before")
    @classmethod
    def normalize_text(cls, value: object) -> object:
        if not isinstance(value, str):
            return value

        normalized = " ".join(value.split())
        try:
            normalized.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise ValueError("Profile fields must contain valid Unicode.") from exc
        if any(category(character) == "Cc" for character in normalized):
            raise ValueError("Profile fields cannot contain control characters.")
        return normalized or None


class ProfileResponse(ProfileFields):
    model_config = ConfigDict(from_attributes=True)

    created_at: datetime | None = None
    updated_at: datetime | None = None
