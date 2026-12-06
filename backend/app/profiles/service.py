from sqlalchemy import update
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from app.database.models import UserProfile, utc_now
from app.schemas.profile import ProfileFields, ProfileResponse, ProfileUpdate


class ProfileService:
    PROFILE_ID = 1

    def get(self, db: Session) -> ProfileResponse:
        profile = db.get(UserProfile, self.PROFILE_ID, populate_existing=True)
        return ProfileResponse.model_validate(profile) if profile is not None else ProfileResponse()

    def update(self, db: Session, request: ProfileUpdate) -> ProfileResponse:
        fields = request.model_dump(exclude_unset=True)
        if not fields:
            return self.get(db)

        now = utc_now()
        statement = insert(UserProfile).values(
            id=self.PROFILE_ID, created_at=now, updated_at=now, **fields
        ).on_conflict_do_update(
            index_elements=[UserProfile.id],
            set_={**fields, "updated_at": now},
        )
        db.execute(statement)
        result = self.get(db)
        db.commit()
        return result

    def reset(self, db: Session) -> ProfileResponse:
        statement = update(UserProfile).where(UserProfile.id == self.PROFILE_ID).values(
            **ProfileFields().model_dump(), updated_at=utc_now()
        )
        db.execute(statement)
        result = self.get(db)
        db.commit()
        return result


profile_service = ProfileService()
