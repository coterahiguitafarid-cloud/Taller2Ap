from __future__ import annotations

import hashlib
import hmac
import json
import os
from decimal import Decimal
from html import escape
from urllib.parse import parse_qs, quote, unquote

from bson import ObjectId
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from techgear_api.database import get_database
from techgear_api.models import OrderCreate, OrderItemCreate
from techgear_api.routers.orders import create_order as create_api_order
from techgear_api.routers.orders import serialize_order
from techgear_api.routers.products import serialize_product

router = APIRouter(tags=["Tienda web"])

CART_COOKIE = "tcno_cart"
CUSTOMER_COOKIE = "tcno_customer"
_SIGNING_KEY = os.getenv("TECHGEAR_API_TOKEN", "tcno-demo-web").encode("utf-8")


def _sign(payload: str) -> str:
    return hmac.new(_SIGNING_KEY, payload.encode("utf-8"), hashlib.sha256).hexdigest()


def encode_cookie(value: object) -> str:
    payload = json.dumps(value, separators=(",", ":"), sort_keys=True)
    return quote(f"{payload}.{_sign(payload)}", safe="")


def decode_cookie(raw: str | None, default: object = None) -> object:
    if not raw:
        return default
    try:
        payload, signature = unquote(raw).rsplit(".", 1)
        if not hmac.compare_digest(signature, _sign(payload)):
            return default
        return json.loads(payload)
    except (ValueError, TypeError):
        return default


def _cart(request: Request) -> dict[str, int]:
    value = decode_cookie(request.cookies.get(CART_COOKIE), {})
    if not isinstance(value, dict):
        return {}
    cart: dict[str, int] = {}
    for product_id, quantity in value.items():
        if isinstance(product_id, str) and ObjectId.is_valid(product_id):
            try:
                amount = int(quantity)
            except (TypeError, ValueError):
                continue
            if amount > 0:
                cart[product_id] = amount
    return cart


def _customer_id(request: Request) -> str | None:
    value = decode_cookie(request.cookies.get(CUSTOMER_COOKIE))
    if isinstance(value, str) and ObjectId.is_valid(value):
        return value
    return None


def _set_cookie(response: RedirectResponse, request: Request, name: str, value: object) -> None:
    response.set_cookie(
        name,
        encode_cookie(value),
        max_age=60 * 60 * 24 * 30,
        httponly=True,
        samesite="lax",
        secure=request.url.scheme == "https",
        path="/",
    )


def _layout(title: str, body: str, cart_count: int = 0) -> str:
    return f"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)} · TcnoCO</title>
  <style>
    :root {{ color-scheme: dark; --bg:#0b1020; --card:#151c33; --accent:#7dd3fc; --muted:#a5b4cf; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:system-ui,-apple-system,Segoe UI,sans-serif; background:var(--bg); color:#e7edf8; }}
    a {{ color:var(--accent); text-decoration:none; }}
    header {{ display:flex; flex-wrap:wrap; gap:1rem; align-items:center; padding:1rem 1.5rem; background:#101830; border-bottom:1px solid #263356; }}
    header strong {{ font-size:1.25rem; margin-right:auto; }}
    main {{ max-width:1100px; margin:0 auto; padding:1.5rem; }}
    .hero {{ padding:1.5rem; border-radius:16px; background:linear-gradient(120deg,#1e3a8a,#0e7490); margin-bottom:1.5rem; }}
    .grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(240px,1fr)); gap:1rem; }}
    .card {{ background:var(--card); border:1px solid #263356; border-radius:14px; padding:1rem; }}
    .card img {{ width:100%; height:150px; object-fit:cover; border-radius:10px; background:#0b1020; }}
    .no-image {{ height:150px; display:grid; place-items:center; border-radius:10px; color:var(--muted); background:#0b1020; }}
    .card h3 {{ margin:.75rem 0 .25rem; font-size:1rem; }}
    .price {{ color:#86efac; font-weight:700; }}
    .muted {{ color:var(--muted); font-size:.9rem; }}
    .filters {{ display:flex; flex-wrap:wrap; gap:.5rem; margin-bottom:1rem; }}
    .filters a {{ padding:.35rem .75rem; border:1px solid #334366; border-radius:999px; }}
    button, input {{ font:inherit; }}
    button {{ background:var(--accent); color:#08111f; border:0; border-radius:8px; padding:.5rem .75rem; cursor:pointer; font-weight:700; }}
    button:disabled {{ opacity:.5; cursor:not-allowed; }}
    input[type=number] {{ width:4rem; padding:.4rem; border-radius:8px; border:1px solid #334366; background:#0b1020; color:inherit; }}
    table {{ width:100%; border-collapse:collapse; }}
    th, td {{ text-align:left; padding:.6rem; border-bottom:1px solid #263356; }}
    .ok {{ background:#14532d; padding:.75rem 1rem; border-radius:10px; }}
    .error {{ color:#fecaca; background:#7f1d1d; padding:.75rem 1rem; border-radius:10px; }}
    .sold {{ color:#fca5a5; }}
    footer {{ color:var(--muted); text-align:center; padding:2rem 1rem; }}
  </style>
</head>
<body>
  <header>
    <strong>TcnoCO</strong>
    <a href="/tienda">Tienda</a>
    <a href="/tienda/carrito">Carrito ({cart_count})</a>
    <a href="/tienda/pedidos">Mis pedidos</a>
    <a href="/docs">API</a>
  </header>
  <main>{body}</main>
  <footer>Catálogo y pedidos gestionados por la API FastAPI · TcnoCO</footer>
</body>
</html>"""


def _messages(request: Request) -> str:
    parts: list[str] = []
    ok = request.query_params.get("ok")
    error = request.query_params.get("error")
    if ok:
        parts.append(f'<p class="ok">{escape(ok)}</p>')
    if error:
        parts.append(f'<p class="error">{escape(error)}</p>')
    return "".join(parts)


async def _products() -> list[dict]:
    documents = await (
        get_database()["products"].find().sort("created_at", -1).to_list(length=500)
    )
    return [serialize_product(document).model_dump(mode="json") for document in documents]


async def _find_product(product_id: str) -> dict | None:
    if not ObjectId.is_valid(product_id):
        return None
    document = await get_database()["products"].find_one({"_id": ObjectId(product_id)})
    if document is None:
        return None
    return serialize_product(document).model_dump(mode="json")


def _product_card(product: dict) -> str:
    product_id = escape(str(product["id"]))
    image = product.get("image_url")
    image_html = (
        f'<img src="{escape(str(image))}" alt="{escape(str(product["name"]))}">'
        if image
        else '<div class="no-image">Sin imagen</div>'
    )
    stock = int(product["stock"])
    if stock > 0:
        action = (
            '<form method="post" action="/tienda/carrito">'
            f'<input type="hidden" name="product_id" value="{product_id}">'
            f'<input type="number" name="quantity" value="1" min="1" max="{stock}"> '
            '<button type="submit">Agregar</button></form>'
        )
    else:
        action = '<span class="sold">Agotado</span>'
    return (
        '<article class="card">'
        f'{image_html}'
        f'<h3>{escape(str(product["name"]))}</h3>'
        f'<p class="muted">{escape(str(product["category"]))}</p>'
        f'<p class="muted">{escape(str(product["description"]))[:140]}</p>'
        f'<p class="price">${escape(str(product["price"]))}</p>'
        f'<p class="muted">Disponibles: {stock}</p>{action}'
        '</article>'
    )


@router.get("/tienda", response_class=HTMLResponse)
async def store_home(request: Request, categoria: str | None = None) -> HTMLResponse:
    try:
        products = await _products()
    except Exception as exc:
        body = (
            _messages(request)
            + '<section class="card error"><h1>Sin catálogo</h1>'
            + f'<p>No fue posible cargar los productos: {escape(str(exc))}</p></section>'
        )
        return HTMLResponse(_layout("Tienda", body))

    categories = sorted({str(product["category"]) for product in products})
    if categoria:
        products = [
            product
            for product in products
            if str(product["category"]).casefold() == categoria.casefold()
        ]

    filters = '<a href="/tienda">Todos</a>' + "".join(
        f'<a href="/tienda?categoria={quote(category)}">{escape(category)}</a>'
        for category in categories
    )
    cards = "".join(_product_card(product) for product in products)
    if not cards:
        cards = '<p class="muted">No hay productos para mostrar.</p>'
    body = (
        '<section class="hero"><h1>Tecnología para tu día a día</h1>'
        '<p>Explora el catálogo, arma tu carrito y confirma tu pedido.</p></section>'
        f'{_messages(request)}<nav class="filters">{filters}</nav><div class="grid">{cards}</div>'
    )
    return HTMLResponse(_layout("Tienda", body, sum(_cart(request).values())))


@router.get("/web")
async def store_redirect() -> RedirectResponse:
    return RedirectResponse("/tienda", status_code=307)


@router.post("/tienda/carrito")
async def add_to_cart(request: Request) -> RedirectResponse:
    form = parse_qs((await request.body()).decode("utf-8", errors="replace"))
    product_id = form.get("product_id", [""])[0]
    try:
        quantity = int(form.get("quantity", ["1"])[0])
    except ValueError:
        quantity = 0

    product = await _find_product(product_id)
    if product is None or quantity < 1:
        return RedirectResponse(
            "/tienda?error=" + quote("Producto o cantidad no válidos."), status_code=303
        )

    cart = _cart(request)
    if cart.get(product_id, 0) + quantity > int(product["stock"]):
        return RedirectResponse(
            "/tienda?error=" + quote("No hay existencias suficientes."), status_code=303
        )
    cart[product_id] = cart.get(product_id, 0) + quantity

    response = RedirectResponse(
        "/tienda?ok=" + quote("Producto agregado al carrito."), status_code=303
    )
    _set_cookie(response, request, CART_COOKIE, cart)
    return response


@router.post("/tienda/carrito/eliminar")
async def remove_from_cart(request: Request) -> RedirectResponse:
    form = parse_qs((await request.body()).decode("utf-8", errors="replace"))
    product_id = form.get("product_id", [""])[0]
    cart = _cart(request)
    cart.pop(product_id, None)
    response = RedirectResponse(
        "/tienda/carrito?ok=" + quote("Producto retirado del carrito."), status_code=303
    )
    _set_cookie(response, request, CART_COOKIE, cart)
    return response


@router.get("/tienda/carrito", response_class=HTMLResponse)
async def store_cart(request: Request) -> HTMLResponse:
    rows: list[str] = []
    total = Decimal("0")
    for product_id, quantity in _cart(request).items():
        product = await _find_product(product_id)
        if product is None:
            continue
        subtotal = Decimal(str(product["price"])) * quantity
        total += subtotal
        rows.append(
            "<tr>"
            f'<td>{escape(str(product["name"]))}</td>'
            f"<td>{quantity}</td>"
            f"<td>${subtotal:.2f}</td>"
            "<td><form method=\"post\" action=\"/tienda/carrito/eliminar\">"
            f'<input type="hidden" name="product_id" value="{escape(product_id)}">'
            "<button type=\"submit\">Quitar</button></form></td>"
            "</tr>"
        )

    table = (
        "<table><thead><tr><th>Producto</th><th>Cantidad</th><th>Subtotal</th><th></th></tr></thead>"
        f'<tbody>{"".join(rows)}</tbody></table>'
        if rows
        else '<p class="muted">Tu carrito está vacío.</p>'
    )
    checkout = (
        '<form method="post" action="/tienda/pedido" style="margin-top:1rem">'
        '<button type="submit">Confirmar pedido</button></form>'
        if rows
        else '<p><a href="/tienda">Volver al catálogo</a></p>'
    )
    body = (
        f"<h1>Tu carrito</h1>{_messages(request)}{table}"
        f'<p class="price">Total: ${total:.2f}</p>{checkout}'
    )
    return HTMLResponse(_layout("Carrito", body, sum(_cart(request).values())))


@router.post("/tienda/pedido")
async def store_checkout(request: Request) -> RedirectResponse:
    cart = _cart(request)
    if not cart:
        return RedirectResponse(
            "/tienda/carrito?error=" + quote("Agrega productos antes de confirmar."),
            status_code=303,
        )

    customer_id = _customer_id(request) or str(ObjectId())
    items = [
        OrderItemCreate(product_id=product_id, quantity=quantity)
        for product_id, quantity in cart.items()
    ]
    try:
        order = await create_api_order(OrderCreate(customer_id=customer_id, items=items))
    except Exception as exc:
        detail = getattr(exc, "detail", str(exc))
        return RedirectResponse(
            "/tienda/carrito?error=" + quote(str(detail)), status_code=303
        )

    response = RedirectResponse(
        "/tienda/pedidos?ok=" + quote(f"Pedido {order.id} creado correctamente."),
        status_code=303,
    )
    _set_cookie(response, request, CUSTOMER_COOKIE, customer_id)
    response.delete_cookie(CART_COOKIE, path="/")
    return response


@router.get("/tienda/pedidos", response_class=HTMLResponse)
async def store_orders(request: Request) -> HTMLResponse:
    customer_id = _customer_id(request)
    content = '<p class="muted">Aún no has confirmado pedidos en este navegador.</p>'
    if customer_id:
        documents = await (
            get_database()["orders"]
            .find({"customer_id": customer_id})
            .sort("created_at", -1)
            .to_list(length=100)
        )
        rows = []
        for document in documents:
            order = serialize_order(document).model_dump(mode="json")
            products = ", ".join(
                f'{item["product_name"]} x{item["quantity"]}' for item in order["items"]
            )
            rows.append(
                "<tr>"
                f'<td class="muted">{escape(order["id"])}</td>'
                f"<td>{escape(products)}</td>"
                f'<td>${escape(str(order["total"]))}</td>'
                f'<td>{escape(str(order["status"]))}</td>'
                "</tr>"
            )
        if rows:
            content = (
                "<table><thead><tr><th>Pedido</th><th>Productos</th><th>Total</th><th>Estado</th></tr></thead>"
                f'<tbody>{"".join(rows)}</tbody></table>'
            )

    body = f"<h1>Mis pedidos</h1>{_messages(request)}{content}"
    return HTMLResponse(_layout("Mis pedidos", body, sum(_cart(request).values())))
