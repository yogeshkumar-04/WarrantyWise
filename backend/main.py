"""Entry point: uvicorn backend.main:app --reload"""
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from .database import ROOT, init_db
from .routes import auth, products

init_db()
app = FastAPI(title="WarrantyWise")
app.include_router(auth.router)
app.include_router(products.router)
app.mount("/static", StaticFiles(directory=ROOT / "frontend" / "static"), name="static")

@app.get("/")
def index():
    return FileResponse(ROOT / "frontend" / "index.html")
