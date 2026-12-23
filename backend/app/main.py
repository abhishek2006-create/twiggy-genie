from fastapi import FastAPI

from app.api.catalog import router as catalog_router
from app.api.evaluation import router as evaluation_router
from app.api.cart import router as cart_router

app = FastAPI(
    title="Twiggy Genie Commerce API",
    description="Restaurant discovery and ordering service for Twiggy Genie.",
    version="1.0.0",
)

app.include_router(catalog_router)
app.include_router(evaluation_router)
app.include_router(cart_router)


@app.get("/health", tags=["Health"])
def health():
    return {"status": "healthy", "service": "twiggy-genie-api"}
