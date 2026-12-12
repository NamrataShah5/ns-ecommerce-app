from fastapi import FastAPI

app = FastAPI(title="ns-ecommerce-app")


@app.get("/health")
def health():
    return {"status": "ok"}
