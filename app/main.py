"""FastAPI application for RMT clinic web service."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from jinja2 import Environment, FileSystemLoader

from app.models import Base, get_engine

TEMPLATE_DIR = Path(__file__).parent / "templates"
jinja_env = Environment(loader=FileSystemLoader(str(TEMPLATE_DIR)))


def render(name: str, request: Request, **context) -> HTMLResponse:
    """Render a Jinja2 template with request in context."""
    return HTMLResponse(jinja_env.get_template(name).render(request=request, **context))


@asynccontextmanager
async def lifespan(inner_app: FastAPI):
    engine = get_engine()
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="RMT Clinic", version="0.1.0", lifespan=lifespan)

static_dir = Path(__file__).parent / "static"
static_dir.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# Import and register routes
from app.routes import booking, admin, intake  # noqa: E402
app.include_router(booking.router)
app.include_router(admin.router)
app.include_router(intake.router)


@app.get("/")
def home():
    return {"name": "RMT Clinic Web", "version": "0.1.0"}
