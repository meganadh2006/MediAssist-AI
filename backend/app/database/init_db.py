"""Database schema creation and initial single-user demo profile seeding."""

from sqlalchemy.orm import Session

from app.database.session import Base, SessionLocal, engine
from app.models.db_models import User

DEFAULT_USER_ID = "demo-user-001"


def ensure_default_user(db: Session) -> User:
    """Create or fetch the clearly labeled single-user hackathon demo account."""
    user = db.query(User).filter(User.id == DEFAULT_USER_ID).first()
    if not user:
        user = User(
            id=DEFAULT_USER_ID,
            username="demo_patient",
            display_name="Demo User (Synthetic Records)",
            mode_label="Single-User Hackathon Demo Mode (No Multi-User Auth)",
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


def init_db() -> None:
    """Initialize all database tables and seed the single-user demo record."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        ensure_default_user(db)
    finally:
        db.close()


if __name__ == "__main__":
    init_db()
    print("MediAssist AI SQLite database initialized successfully.")
