import base64
import json
import os
import sqlite3
import sys
from typing import Optional

from settings import (
    DB_PATH,
    GROQ_CHAT_MAX_TOKENS,
    GROQ_CHAT_MODEL,
    GROQ_CHAT_TEMPERATURE,
    GROQ_VISION_MAX_TOKENS,
    GROQ_VISION_MODEL,
    GROQ_VISION_TEMPERATURE,
)

from langchain.agents import create_agent
from langchain.tools import tool
from langchain_core.messages import HumanMessage
from langchain_groq import ChatGroq
from pydantic import BaseModel

from reviews_api import get_product_rating


class ProductImageAttributes(BaseModel):
    product_type: str
    search_query: str
    is_organic: bool | None
    description: str


llm = ChatGroq(
    model=GROQ_CHAT_MODEL,
    temperature=GROQ_CHAT_TEMPERATURE,
    max_tokens=GROQ_CHAT_MAX_TOKENS,
)
vision_model = GROQ_VISION_MODEL
vision_llm = ChatGroq(
    model=vision_model,
    temperature=GROQ_VISION_TEMPERATURE,
    max_tokens=GROQ_VISION_MAX_TOKENS,
)
vision_attributes_llm = vision_llm.with_structured_output(ProductImageAttributes)


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

@tool
def search_products(query: str, max_price: Optional[float] = None, is_organic: Optional[bool] = None) -> str:
    """
    Search the product database by keyword (matched against name, description, and category).
    Optionally filter by maximum price and/or organic status.
    Returns a JSON array of matching products, each with: id, name, category, price,
    description, is_organic.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    sql = "SELECT id, name, category, price, description, is_organic FROM products WHERE 1=1"
    params: list = []

    for term in query.split():
        sql += " AND (name LIKE ? OR description LIKE ? OR category LIKE ?)"
        like = f"%{term}%"
        params.extend([like, like, like])

    if max_price is not None:
        sql += " AND price <= ?"
        params.append(max_price)

    if is_organic is not None:
        sql += " AND is_organic = ?"
        params.append(1 if is_organic else 0)

    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()

    products = [
        {
            "id":          row[0],
            "name":        row[1],
            "category":    row[2],
            "price":       row[3],
            "description": row[4],
            "is_organic":  bool(row[5]),
        }
        for row in rows
    ]
    return json.dumps(products)


@tool
def get_rating(product_id: int) -> str:
    """
    Get the average customer rating and total review count for a product by its ID.
    Returns a JSON object with: product_id, average_rating, review_count.
    """
    result = get_product_rating(product_id)
    return json.dumps(result)


def ensure_order_schema(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS order_batches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ordered_at TEXT NOT NULL DEFAULT (datetime('now')),
            total REAL NOT NULL
        )
        """
    )
    order_columns = {
        row[1] for row in conn.execute("PRAGMA table_info(orders)").fetchall()
    }
    if "batch_id" not in order_columns:
        conn.execute("ALTER TABLE orders ADD COLUMN batch_id INTEGER")


def checkout_cart(items: list[dict]) -> dict:
    """Atomically save all validated cart items as one demo order."""
    if not items:
        raise ValueError("Your cart is empty.")

    quantities: dict[int, int] = {}
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Each cart item must be an object with a product ID and quantity.")
        product_id = item.get("product_id")
        quantity = item.get("quantity")
        if (
            isinstance(product_id, bool)
            or not isinstance(product_id, int)
            or isinstance(quantity, bool)
            or not isinstance(quantity, int)
            or not 1 <= quantity <= 99
        ):
            raise ValueError("Cart items must have a valid product ID and quantity from 1 to 99.")
        quantities[product_id] = quantities.get(product_id, 0) + quantity
        if quantities[product_id] > 99:
            raise ValueError("A product quantity cannot exceed 99.")

    conn = sqlite3.connect(DB_PATH, timeout=10)
    try:
        conn.execute("BEGIN IMMEDIATE")
        ensure_order_schema(conn)

        products = {}
        for product_id in quantities:
            row = conn.execute(
                "SELECT name, price FROM products WHERE id = ?", (product_id,)
            ).fetchone()
            if row is None:
                raise ValueError(f"Product with ID {product_id} is no longer available.")
            products[product_id] = {"name": row[0], "price": row[1]}

        total = sum(
            products[product_id]["price"] * quantity
            for product_id, quantity in quantities.items()
        )
        ordered_at = conn.execute("SELECT datetime('now')").fetchone()[0]
        cursor = conn.execute(
            "INSERT INTO order_batches (ordered_at, total) VALUES (?, ?)",
            (ordered_at, total),
        )
        batch_id = cursor.lastrowid
        for product_id, quantity in quantities.items():
            product = products[product_id]
            for _ in range(quantity):
                conn.execute(
                    """
                    INSERT INTO orders
                        (product_id, product_name, price, ordered_at, batch_id)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        product_id,
                        product["name"],
                        product["price"],
                        ordered_at,
                        batch_id,
                    ),
                )
        conn.commit()
        return {
            "batch_id": batch_id,
            "ordered_at": ordered_at,
            "total": total,
            "items": [
                {
                    "product_id": product_id,
                    "name": products[product_id]["name"],
                    "price": products[product_id]["price"],
                    "quantity": quantity,
                }
                for product_id, quantity in quantities.items()
            ],
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


@tool
def checkout(product_id: int) -> str:
    """
    Place an order for the given product ID. Saves the order to the database and returns
    a confirmation message with the order ID, product name, and price.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name, price FROM products WHERE id = ?", (product_id,))
    row = cursor.fetchone()

    if not row:
        conn.close()
        return f"Error: product with ID {product_id} not found."

    name, price = row
    cursor.execute(
        "INSERT INTO orders (product_id, product_name, price) VALUES (?, ?, ?)",
        (product_id, name, price),
    )
    order_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return (
        f"Order #{order_id} confirmed! '{name}' has been successfully ordered for ${price:.2f}. "
        f"Your order will arrive in 3-5 business days. Thank you for shopping with us!"
    )


@tool
def describe_product_image(image_path: str) -> str:
    """
    Analyze a product image and return its key attributes as a JSON object.
    Use this when the user uploads a photo of a product they are interested in.
    The returned attributes can be used directly with search_products.
    """
    with open(image_path, "rb") as f:
        image_data = base64.b64encode(f.read()).decode()

    ext = os.path.splitext(image_path)[1].lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"

    message = HumanMessage(content=[
        {
            "type": "image_url",
            "image_url": {"url": f"data:{mime};base64,{image_data}"},
        },
        {
            "type": "text",
            "text": (
                "Look at this product image and extract its key attributes. "
                "Return ONLY a JSON object with these fields:\n"
                "- product_type: what kind of product it is (e.g. honey, olive oil, almonds)\n"
                "- search_query: a short keyword to search for it (e.g. 'honey', 'olive oil')\n"
                "- is_organic: true if the label says organic, false if not, null if unclear\n"
                "- description: one sentence describing the product"
            ),
        },
    ])

    response = vision_attributes_llm.invoke([message])
    return response.model_dump_json()


# ---------------------------------------------------------------------------
# Agent
# ---------------------------------------------------------------------------

SHOPPING_PROMPT = (
        "You are a helpful shopping assistant. Follow these rules strictly.\n\n"
        "IMAGE SEARCH — when the user provides an image path:\n"
        "1. Call describe_product_image with the path to identify the product.\n"
        "2. Use the returned search_query and is_organic to call search_products.\n"
        "3. Continue with the BROWSING flow from step 2 onwards.\n\n"
        "BROWSING — when the user describes what they want to buy:\n"
        "1. Call search_products to find matching items (apply any price/organic filters given).\n"
        "2. For each candidate, call get_rating to retrieve its average rating.\n"
        "3. Filter by the user's minimum rating if specified.\n"
        "4. Present qualifying products as a numbered list. For each item use this exact format "
        "   (plain text, no backticks, no code blocks, no bold, no italic):\n\n"
        "   #<number>. <name> (ID:<product_id>) — $<price> ★<rating> — <organic or non-organic>\n\n"
        "   Add a blank line between each product entry for readability. "
        "   Always include (ID:X) so you can reference it later.\n"
        "5. If only one product qualifies, still show it in the list and ask: "
        "   'Would you like to order it? Say yes or order #1 to place the demo order.'\n"
        "6. Do NOT call checkout while browsing.\n\n"
)

agent = create_agent(
    tools=[search_products, get_rating, checkout, describe_product_image],
    model=llm,
    system_prompt=(
        SHOPPING_PROMPT
        + "ORDERING — when the user confirms they want to buy (e.g. 'yes', 'sure', 'go ahead', "
        "'order number 2', 'the first one', 'get me #3'):\n"
        "1. Look at your previous message to find the (ID:X) for the chosen product "
        "   (if only one was listed and the user says 'yes', use that product's ID).\n"
        "2. Call checkout only after explicit user confirmation.\n"
        "3. Confirm the result in plain text.\n\n"
        "Never guess a product_id; take it from your previous product list."
    ),
)

chat_agent = create_agent(
    tools=[search_products, get_rating, describe_product_image],
    model=llm,
    system_prompt=(
        SHOPPING_PROMPT
        + "ORDERING — explicit numbered order requests are handled by the shopping app. "
        "If the user wants to order but has not identified a listed product, ask them "
        "to choose a numbered result. Never claim an order was placed."
    ),
)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    messages = []
    print("Shopping assistant ready. Type 'exit' to quit.")

    while True:
        prompt = input("\nYou: ").strip()
        if prompt.lower() in {"exit", "quit"}:
            break
        if not prompt:
            continue

        messages.append(HumanMessage(content=prompt))
        result = agent.invoke({"messages": messages})
        messages = result["messages"]
        print(f"\nAssistant: {messages[-1].content}")
