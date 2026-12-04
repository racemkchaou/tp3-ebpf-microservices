import os

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="order-api")

PRICING_URL = os.getenv("PRICING_URL", "http://pricing-engine:8080")
client = httpx.Client(base_url=PRICING_URL, timeout=5.0)


class Order(BaseModel):
    item: str = Field(min_length=1)
    quantity: int = Field(gt=0)


@app.post("/order")
def create_order(order: Order):
    # 1. La validation de la commande est faite par Pydantic (422 si invalide)
    # 2. Appel HTTP synchrone vers le moteur de tarification
    try:
        resp = client.get("/price", params={"item": order.item})
    except httpx.HTTPError:
        raise HTTPException(status_code=502, detail="pricing-engine injoignable")

    if resp.status_code != 200:
        raise HTTPException(status_code=502, detail=f"pricing-engine a repondu {resp.status_code}")

    # 3. Consolidation de la reponse
    unit_price = resp.json()["price"]
    return {
        "item": order.item,
        "quantity": order.quantity,
        "unit_price": unit_price,
        "total": round(unit_price * order.quantity, 2),
    }