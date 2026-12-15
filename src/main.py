from sanic import Sanic
from sanic.response import json

from src.api.users import users_bp
from src.api.webhooks import webhook_bp
from src.core.config import settings
from src.core.database import async_session_maker

app = Sanic("PaymentApp")


@app.middleware("request")
async def inject_session(request):
    """Attach a fresh database session to every request."""
    request.ctx.session = async_session_maker()


@app.middleware("response")
async def close_session(request, response):
    """Close the database session after the response has been built."""
    if hasattr(request.ctx, "session"):
        await request.ctx.session.close()


app.blueprint(users_bp)
app.blueprint(webhook_bp)


@app.get("/")
async def health_check(request):
    return json({"status": "ok"})


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=8000,
        debug=settings.DEBUG,
        auto_reload=settings.DEBUG,
    )
