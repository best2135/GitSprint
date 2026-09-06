from collections.abc import Generator

from sqlmodel import Session, create_engine, select

from app.core.config import settings

engine = create_engine(
    str(settings.SQLALCHEMY_DATABASE_URI),
    echo=False,
    pool_pre_ping=True,
)


def get_db() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session


def init_db(session: Session) -> None:
    from app.core.security import get_password_hash
    from app.models.user import User, UserCreate

    # Verify if superuser exists, if not, create it
    statement = select(User).where(User.email == settings.FIRST_SUPERUSER)
    user = session.exec(statement).first()
    if not user:
        user_in = UserCreate(
            email=settings.FIRST_SUPERUSER,
            password=settings.FIRST_SUPERUSER_PASSWORD,
            full_name="GitSprint Admin",
            is_superuser=True,
        )
        db_user = User.model_validate(
            user_in,
            update={"hashed_password": get_password_hash(user_in.password)},
        )
        session.add(db_user)
        session.commit()
        session.refresh(db_user)
