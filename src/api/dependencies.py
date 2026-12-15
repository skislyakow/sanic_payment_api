from collections.abc import Callable
from functools import wraps

from sanic import Request
from sanic.exceptions import Forbidden, Unauthorized
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.security import decode_access_token
from src.models.tables import User
from src.services.users import UserService


def protected(admin_only: bool = False):
    """Require a valid bearer token, optionally with administrator rights."""

    def decorator(f: Callable):
        @wraps(f)
        async def decorated_function(request: Request, *args, **kwargs):
            session: AsyncSession = request.ctx.session

            auth_header = request.headers.get("Authorization", "")
            scheme, _, token = auth_header.partition(" ")
            if scheme.lower() != "bearer" or not token.strip():
                raise Unauthorized("Authorization header is missing or invalid")

            token_data = decode_access_token(token.strip())
            subject = token_data.get("sub") if token_data else None
            if not isinstance(subject, str) or not subject:
                raise Unauthorized("Invalid token")

            user_service = UserService(session)
            user: User | None = await user_service.get_user_by_email(email=subject)
            if user is None:
                raise Unauthorized("User not found")

            if admin_only and not user.is_admin:
                raise Forbidden("You do not have permission to access this resource")

            request.ctx.user = user
            return await f(request, *args, **kwargs)

        return decorated_function

    return decorator
