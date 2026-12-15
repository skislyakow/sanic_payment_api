from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.core.security import hash_password
from src.models.tables import Account, Payment, User
from src.services.repository import SQLAlchemyRepository


class UserService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = SQLAlchemyRepository(model=User, session=session)

    async def get_user_by_id(self, user_id: int) -> User | None:
        return await self.repo.get_one_or_none(id=user_id)

    async def get_user_by_email(self, email: str) -> User | None:
        return await self.repo.get_one_or_none(email=email)

    async def get_accounts(self, user_id: int) -> list[Account]:
        result = await self.session.scalars(
            select(Account).where(Account.user_id == user_id).order_by(Account.id)
        )
        return list(result.all())

    async def get_payments(self, user_id: int) -> list[Payment]:
        result = await self.session.scalars(
            select(Payment)
            .join(Account)
            .where(Account.user_id == user_id)
            .order_by(Payment.created_at.desc(), Payment.id.desc())
        )
        return list(result.all())

    async def get_all_users(self, limit: int = 100, offset: int = 0) -> list[User]:
        result = await self.session.scalars(
            select(User)
            .options(selectinload(User.accounts))
            .order_by(User.id)
            .limit(limit)
            .offset(offset)
        )
        return list(result.unique().all())

    async def create_user(
        self, email: str, password: str, full_name: str | None = None
    ) -> User:
        new_user = await self.repo.create(
            email=email,
            full_name=full_name,
            hashed_password=hash_password(password),
            is_admin=False,
        )
        await self.session.commit()
        return new_user

    async def update_user(self, user_id: int, changes: dict) -> User | None:
        if "password" in changes:
            changes["hashed_password"] = hash_password(changes.pop("password"))

        if not changes:
            return await self.get_user_by_id(user_id)

        updated_user = await self.repo.update(pk=user_id, **changes)
        await self.session.commit()
        return updated_user

    async def delete_user(self, user_id: int) -> None:
        """Delete a user together with their accounts and payments."""
        account_ids = list(
            await self.session.scalars(
                select(Account.id).where(Account.user_id == user_id)
            )
        )
        if account_ids:
            await self.session.execute(
                delete(Payment).where(Payment.account_id.in_(account_ids))
            )
            await self.session.execute(
                delete(Account).where(Account.id.in_(account_ids))
            )
        await self.repo.delete(id=user_id)
        await self.session.commit()
