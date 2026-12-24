import os
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

CATALOG_URL = os.getenv("CATALOG_URL", "http://catalog:8000")
app = FastAPI()


class ItemIn(BaseModel):
    name: str = Field(min_length=3, max_length=100)
    quantity: int = Field(ge=0)


class ItemPatch(BaseModel):
    quantity: int = Field(ge=0)


async def forward(method, path, payload=None, params=None):
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.request(
                method, CATALOG_URL + path, json=payload, params=params
            )
        return JSONResponse(
            status_code=response.status_code,
            content=response.json()
        )
    except httpx.TimeoutException:
        raise HTTPException(status_code=503, detail="Сервис каталога не ответил вовремя")
    except httpx.RequestError:
        raise HTTPException(status_code=503, detail="Сервис каталога недоступен")
    except ValueError:
        raise HTTPException(status_code=503, detail="Некорректный ответ каталога")


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/api/items")
async def items(min_quantity: int | None = None):
    params = {"min_quantity": min_quantity} if min_quantity is not None else None
    return await forward("GET", "/items", params=params)


@app.post("/api/items")
async def add_item(item: ItemIn):
    return await forward("POST", "/items", item.model_dump())


@app.patch("/api/items/{item_id}")
async def patch_item(item_id: int, patch: ItemPatch):
    return await forward("PATCH", f"/items/{item_id}", patch.model_dump())


@app.get("/api/status")
async def status():
    catalog_ok = False
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            r = await client.get(CATALOG_URL + "/healthz")
            catalog_ok = r.status_code == 200
    except httpx.RequestError:
        catalog_ok = False
    return {
        "gateway": "ok",
        "catalog": "ok" if catalog_ok else "unavailable",
    }

@app.get("/api/items")
async def items(min_quantity: int | None = None):
    params = {"min_quantity": min_quantity} if min_quantity is not None else None
    return await forward("GET", "/items", params=params)

@app.get("/api/status")
async def status():
    catalog_ok = False
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            r = await client.get(CATALOG_URL + "/healthz")
            catalog_ok = r.status_code == 200
    except httpx.RequestError:
        catalog_ok = False
    return {
        "gateway": "ok",
        "catalog": "ok" if catalog_ok else "unavailable",
    }