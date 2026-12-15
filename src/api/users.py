from typing import TypeVar

from pydantic import BaseModel, ValidationError
from sanic import Blueprint, Request, empty, json
from sanic.exceptions import InvalidUsage, NotFound, Unauthorized
from sqlalchemy.exc import IntegrityError

from src.api.dependencies import protected
from src.api.schemas import (
    AccountPublic,
    PaymentPublic,
    Token,
    UserCreate,
    UserLogin,
    UserPublic,
    UserUpdate,
    UserWithAccounts,
)
from src.core.security import create_access_token, verify_password
from src.models.tables import User
from src.services.users import UserService

users_bp = Blueprint("users", url_prefix="/users")

ModelT = TypeVar("ModelT", bound=BaseModel)


def _validated(model: type[ModelT], request: Request) -> ModelT:
    """Parse and validate the JSON body, returning 400 on invalid input."""
    try:
        return model.model_validate(request.json or {})
    except ValidationError as exc:
        raise InvalidUsage(f"Invalid payload: {exc.errors()}") from exc


def _page(request: Request) -> tuple[int, int]:
    """Read limit/offset query parameters with safe fallbacks."""
    try:
        limit = int(request.args.get("limit", 100))
    except (TypeError, ValueError):
        limit = 100
    try:
        offset = int(request.args.get("offset", 0))
    except (TypeError, ValueError):
        offset = 0
    return min(max(limit, 1), 1000), max(offset, 0)


@users_bp.post("/login")
async def login_for_access_token(request: Request):
    credentials = _validated(UserLogin, request)

    user_service = UserService(request.ctx.session)
    user = await user_service.get_user_by_email(email=credentials.email)

    if user is None or not verify_password(credentials.password, user.hashed_password):
        raise Unauthorized("Incorrect email or password")

    token = create_access_token({"sub": user.email})
    return json(Token(access_token=token).model_dump())


@users_bp.get("/me")
@protected()
async def read_users_me(request: Request):
    current_user: User = request.ctx.user
    return json(UserPublic.model_validate(current_user).model_dump())


@users_bp.get("/me/accounts")
@protected()
async def read_my_accounts(request: Request):
    current_user: User = request.ctx.user
    accounts = await UserService(request.ctx.session).get_accounts(current_user.id)
    return json([AccountPublic.model_validate(a).model_dump() for a in accounts])


@users_bp.get("/me/payments")
@protected()
async def read_my_payments(request: Request):
    current_user: User = request.ctx.user
    payments = await UserService(request.ctx.session).get_payments(current_user.id)
    return json([PaymentPublic.model_validate(p).model_dump() for p in payments])


@users_bp.get("/")
@protected(admin_only=True)
async def get_all_users(request: Request):
    limit, offset = _page(request)
    users = await UserService(request.ctx.session).get_all_users(limit, offset)
    return json([UserWithAccounts.model_validate(u).model_dump() for u in users])


@users_bp.post("/")
@protected(admin_only=True)
async def create_new_user(request: Request):
    user_data = _validated(UserCreate, request)
    user_service = UserService(request.ctx.session)

    if await user_service.get_user_by_email(user_data.email):
        raise InvalidUsage("Email already registered", status_code=409)

    try:
        new_user = await user_service.create_user(**user_data.model_dump())
    except IntegrityError as exc:
        raise InvalidUsage("Email already registered", status_code=409) from exc

    return json(UserPublic.model_validate(new_user).model_dump(), status=201)


@users_bp.patch("/<user_id:int>")
@protected(admin_only=True)
async def update_existing_user(request: Request, user_id: int):
    update_data = _validated(UserUpdate, request)
    user_service = UserService(request.ctx.session)

    try:
        updated_user = await user_service.update_user(
            user_id, update_data.model_dump(exclude_unset=True)
        )
    except IntegrityError as exc:
        raise InvalidUsage("Email already registered", status_code=409) from exc

    if updated_user is None:
        raise NotFound(f"User with id {user_id} not found")
    return json(UserPublic.model_validate(updated_user).model_dump())


@users_bp.delete("/<user_id:int>")
@protected(admin_only=True)
async def delete_existing_user(request: Request, user_id: int):
    user_service = UserService(request.ctx.session)
    if await user_service.get_user_by_id(user_id) is None:
        raise NotFound(f"User with id {user_id} not found")

    await user_service.delete_user(user_id)
    return empty(status=204)
