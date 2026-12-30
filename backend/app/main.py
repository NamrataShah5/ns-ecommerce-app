from fastapi import FastAPI

from app.modules.stores.router import me_router as stores_me_router
from app.modules.stores.router import router as stores_router

app = FastAPI(title="ns-ecommerce-app")
app.include_router(stores_router)
app.include_router(stores_me_router)


@app.get("/health")
def health():
    return {"status": "ok"}
