import base64
import html
import json
import os
import re
import sqlite3
import tempfile

import streamlit as st

from chat_selection import (
    is_add_to_cart_request,
    is_explicit_order_request,
    resolve_recommended_product,
)
from category_art import category_image_data_uri
from shopping_agent import (
    DB_PATH,
    chat_agent,
    checkout_cart,
    describe_product_image,
    ensure_order_schema,
    search_products,
    vision_model,
)

st.set_page_config(
    page_title="GoodRoots | AI shopping",
    page_icon=":material/storefront:",
    layout="wide",
)

st.html(
    """
    <style>
    @keyframes goodroots-float {
      0%, 100% { transform: translateY(0) rotateY(-16deg) rotateX(5deg); }
      50% { transform: translateY(-13px) rotateY(-10deg) rotateX(2deg); }
    }
    @keyframes goodroots-orbit {
      from { transform: rotateX(68deg) rotateZ(0deg); }
      to { transform: rotateX(68deg) rotateZ(360deg); }
    }
    @keyframes goodroots-glow {
      0%, 100% { opacity: .48; transform: scale(.96); }
      50% { opacity: .82; transform: scale(1.05); }
    }
    @keyframes goodroots-rise {
      from { opacity: 0; transform: translateY(14px); }
      to { opacity: 1; transform: translateY(0); }
    }
    .goodroots-hero {
      --forest: #244b37;
      --leaf: #d7e8d5;
      position: relative;
      display: grid;
      grid-template-columns: minmax(0, 1.05fr) minmax(230px, .85fr);
      align-items: center;
      gap: clamp(20px, 5vw, 72px);
      min-height: 340px;
      margin: .35rem 0 1.25rem;
      padding: clamp(24px, 5vw, 58px);
      overflow: hidden;
      isolation: isolate;
      border: 1px solid rgba(47, 87, 60, .12);
      border-radius: 30px;
      background:
        radial-gradient(ellipse at 75% 22%, rgba(245, 204, 126, .48), transparent 31%),
        radial-gradient(ellipse at 91% 87%, rgba(103, 148, 105, .30), transparent 38%),
        linear-gradient(118deg, #f3f5e9 0%, #e6edda 48%, #d7e4cf 100%);
      box-shadow: 0 24px 70px rgba(48, 71, 48, .11), inset 0 1px 0 rgba(255,255,255,.82);
      animation: goodroots-rise .65s ease-out both;
    }
    .goodroots-hero::before, .goodroots-hero::after {
      position: absolute;
      z-index: -1;
      content: "";
      pointer-events: none;
      border-radius: 50%;
    }
    .goodroots-hero::before {
      width: 310px;
      height: 310px;
      right: 3%;
      top: -57%;
      border: 1px solid rgba(54, 91, 56, .12);
      box-shadow: 0 0 0 28px rgba(255,255,255,.1), 0 0 0 58px rgba(255,255,255,.08);
    }
    .goodroots-hero::after {
      width: 220px;
      height: 220px;
      left: 36%;
      bottom: -82%;
      background: rgba(255,255,255,.34);
      filter: blur(2px);
    }
    .goodroots-copy { max-width: 560px; }
    .goodroots-eyebrow {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      margin-bottom: 15px;
      padding: 8px 13px;
      border: 1px solid rgba(47, 87, 60, .14);
      border-radius: 999px;
      background: rgba(255,255,255,.54);
      color: #355a3b;
      font: 650 11px/1.2 system-ui, sans-serif;
      letter-spacing: .12em;
      text-transform: uppercase;
      backdrop-filter: blur(12px);
    }
    .goodroots-eyebrow span {
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: #759b59;
      box-shadow: 0 0 0 4px rgba(117,155,89,.16);
    }
    .goodroots-copy h1 {
      max-width: 540px;
      margin: 0;
      color: #233d2e;
      font: 650 clamp(2.15rem, 5vw, 4.1rem)/.99 Georgia, "Times New Roman", serif;
      letter-spacing: -.055em;
      text-wrap: balance;
    }
    .goodroots-copy p {
      max-width: 450px;
      margin: 17px 0 0;
      color: #526553;
      font: 400 clamp(.95rem, 1.3vw, 1.08rem)/1.7 system-ui, sans-serif;
    }
    .goodroots-art {
      position: relative;
      display: grid;
      min-height: 270px;
      place-items: center;
      perspective: 900px;
      perspective-origin: 50% 43%;
    }
    .goodroots-halo {
      position: absolute;
      width: min(28vw, 280px);
      aspect-ratio: 1;
      border-radius: 50%;
      background: radial-gradient(circle, rgba(255,249,218,.88) 0%, rgba(235,209,148,.43) 47%, rgba(255,255,255,0) 72%);
      filter: blur(2px);
      animation: goodroots-glow 5s ease-in-out infinite;
    }
    .goodroots-orbit {
      position: absolute;
      width: min(34vw, 340px);
      aspect-ratio: 1;
      border: 1px solid rgba(64, 101, 63, .28);
      border-radius: 50%;
      transform: rotateX(68deg) rotateZ(-20deg);
      box-shadow: 0 8px 28px rgba(75, 96, 55, .08), inset 0 0 22px rgba(255,255,255,.32);
      animation: goodroots-orbit 36s linear infinite;
    }
    .goodroots-orbit::before {
      position: absolute;
      top: 13%;
      left: 17%;
      width: 11px;
      height: 11px;
      border: 2px solid #fff9e7;
      border-radius: 50%;
      background: #9c7435;
      box-shadow: 0 0 0 5px rgba(156,116,53,.13), 0 4px 12px rgba(48,54,30,.2);
      content: "";
    }
    .goodroots-pedestal {
      position: absolute;
      bottom: 8%;
      width: min(24vw, 230px);
      height: 43px;
      border: 1px solid rgba(73, 96, 57, .2);
      border-radius: 50%;
      background: linear-gradient(180deg, rgba(255,255,255,.78), rgba(207,222,190,.48));
      box-shadow: 0 18px 24px rgba(57,78,50,.14), inset 0 2px 6px rgba(255,255,255,.9);
      transform: rotateX(67deg);
    }
    .goodroots-product {
      position: relative;
      z-index: 1;
      width: min(33vw, 255px);
      max-height: 275px;
      object-fit: contain;
      border-radius: 22px;
      filter: drop-shadow(18px 26px 18px rgba(66,58,33,.24));
      transform-style: preserve-3d;
      animation: goodroots-float 5.5s ease-in-out infinite;
    }
    .goodroots-note {
      position: absolute;
      z-index: 2;
      right: -1%;
      top: 14%;
      padding: 11px 15px;
      border: 1px solid rgba(255,255,255,.72);
      border-radius: 15px;
      background: rgba(255,255,255,.72);
      box-shadow: 0 12px 30px rgba(47,70,42,.13);
      color: #38513a;
      font: 650 12px/1.4 system-ui, sans-serif;
      backdrop-filter: blur(14px);
      transform: rotateY(-10deg) rotateX(4deg);
    }
    .goodroots-note span { font-weight: 450; color: #71806a; }
    @keyframes goodroots-card-in {
      from { opacity: 0; transform: translateY(8px); }
      to { opacity: 1; transform: translateY(0); }
    }
    [class*="st-key-product_card_"] {
      box-sizing: border-box;
      height: 100%;
      padding: 12px !important;
      border: 1px solid rgba(53, 78, 57, .11) !important;
      border-radius: 17px !important;
      background: #fff !important;
      box-shadow: 0 4px 14px rgba(42, 63, 43, .055) !important;
      animation: goodroots-card-in .35s ease-out both;
      transition: transform .2s ease, box-shadow .2s ease, border-color .2s ease !important;
    }
    [class*="st-key-product_card_"]:hover {
      border-color: rgba(65, 110, 67, .24) !important;
      box-shadow: 0 12px 24px rgba(42, 63, 43, .105) !important;
      transform: translateY(-3px);
    }
    .goodroots-card-art {
      position: relative;
      height: 132px;
      overflow: hidden;
      border-radius: 12px;
      background: #f1f3eb;
    }
    .goodroots-card-art img {
      display: block;
      width: 100%;
      height: 100%;
      object-fit: cover;
      transition: transform .35s ease;
    }
    [class*="st-key-product_card_"]:hover .goodroots-card-art img {
      transform: scale(1.035);
    }
    [class*="st-key-product_card_"] h3 {
      min-height: 2.45rem;
      margin: .65rem 0 .3rem;
      overflow: hidden;
      display: -webkit-box;
      -webkit-box-orient: vertical;
      -webkit-line-clamp: 2;
      font-size: 1rem;
      line-height: 1.25;
    }
    [class*="st-key-product_card_"] [data-testid="stCaptionContainer"] {
      min-height: 1.25rem;
    }
    .goodroots-card-price {
      margin: .3rem 0;
      color: #284b35;
      font: 700 1.08rem/1.35 system-ui, sans-serif;
    }
    .goodroots-card-description {
      min-height: 2.65rem;
      margin: .25rem 0 .45rem;
      overflow: hidden;
      color: #667166;
      font: 400 .82rem/1.38 system-ui, sans-serif;
      display: -webkit-box;
      -webkit-box-orient: vertical;
      -webkit-line-clamp: 2;
    }
    .st-key-hero_browse button,
    .st-key-hero_assistant button {
      min-height: 45px;
      border-radius: 14px;
      transition: transform .2s ease, box-shadow .2s ease;
    }
    .st-key-hero_browse button:hover,
    .st-key-hero_assistant button:hover {
      box-shadow: 0 9px 20px rgba(40, 77, 47, .18);
      transform: translateY(-2px);
    }
    @media (max-width: 760px) {
      .goodroots-hero {
        grid-template-columns: minmax(0, 1fr);
        gap: 6px;
        min-height: 0;
        padding: 27px 22px 18px;
        border-radius: 23px;
      }
      .goodroots-copy h1 { font-size: clamp(2.35rem, 11vw, 3.45rem); }
      .goodroots-art { min-height: 215px; }
      .goodroots-halo { width: 190px; }
      .goodroots-orbit { width: 220px; }
      .goodroots-product { width: 164px; max-height: 205px; }
      .goodroots-pedestal { width: 155px; bottom: 3%; }
      .goodroots-note { right: 2%; top: auto; bottom: 10%; }
      [class*="st-key-product_card_"] {
        padding: 10px !important;
        border-radius: 15px !important;
      }
      .goodroots-card-art { height: 118px; }
      [class*="st-key-product_card_"]:hover {
        transform: translateY(-3px);
      }
    }
    @media (prefers-reduced-motion: reduce) {
      *, *::before, *::after {
        scroll-behavior: auto !important;
        animation-duration: .01ms !important;
        animation-iteration-count: 1 !important;
        transition-duration: .01ms !important;
      }
    }
    </style>
    """
)


@st.cache_data(ttl=30)
def load_catalog():
    conn = sqlite3.connect(DB_PATH)
    try:
        columns = {
            row[1] for row in conn.execute("PRAGMA table_info(products)").fetchall()
        }
        if "image_path" not in columns:
            conn.execute("ALTER TABLE products ADD COLUMN image_path TEXT")
        conn.execute(
            "UPDATE products SET image_path = 'resources/honey.png' "
            "WHERE category = 'honey' AND image_path IS NULL"
        )
        conn.execute(
            "UPDATE products SET image_path = 'resources/oats.png' "
            "WHERE id = 18 AND image_path IS NULL"
        )
        conn.commit()
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT p.id, p.name, p.category, p.price, p.description, p.is_organic,
                   p.image_path,
                   COALESCE(AVG(r.rating), 0) AS average_rating,
                   COUNT(r.id) AS review_count
            FROM products AS p
            LEFT JOIN reviews AS r ON r.product_id = p.id
            GROUP BY p.id
            ORDER BY p.name
            """
        ).fetchall()
    finally:
        conn.close()
    return [dict(row) for row in rows]


def load_orders():
    conn = sqlite3.connect(DB_PATH)
    try:
        ensure_order_schema(conn)
        conn.commit()
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT id, batch_id, product_id, product_name, price, ordered_at
            FROM orders
            ORDER BY ordered_at DESC, id DESC
            """
        ).fetchall()
    finally:
        conn.close()
    batches = {}
    for row in rows:
        key = f"batch-{row['batch_id']}" if row["batch_id"] else f"order-{row['id']}"
        batch = batches.setdefault(
            key,
            {
                "id": row["batch_id"] or row["id"],
                "ordered_at": row["ordered_at"],
                "items": {},
                "total": 0.0,
            },
        )
        item = batch["items"].setdefault(
            row["product_id"],
            {
                "product_id": row["product_id"],
                "product_name": row["product_name"],
                "price": row["price"],
                "quantity": 0,
            },
        )
        item["quantity"] += 1
        batch["total"] += row["price"]
    return list(batches.values())


@st.cache_data(ttl=60)
def load_product_reviews():
    conn = sqlite3.connect(DB_PATH)
    try:
        rows = conn.execute(
            """
            SELECT product_id, reviewer_name, rating, review_text
            FROM reviews
            ORDER BY id DESC
            """
        ).fetchall()
    finally:
        conn.close()
    reviews = {}
    for product_id, reviewer_name, rating, review_text in rows:
        reviews.setdefault(product_id, []).append(
            {
                "reviewer_name": reviewer_name,
                "rating": rating,
                "review_text": review_text,
            }
        )
    return reviews


def add_to_cart(product_id, quantity=1):
    cart = st.session_state.setdefault("cart", {})
    new_quantity = cart.get(product_id, 0) + quantity
    if not 1 <= new_quantity <= 99:
        st.error("Cart quantity must be between 1 and 99 per product.")
        return
    cart[product_id] = new_quantity
    st.toast("Added to your cart", icon=":material/shopping_bag:")


def render_product_grid(products, key_prefix, reviews_by_product):
    if not products:
        st.info("No products match these filters. Try broadening your search.")
        return

    for start in range(0, len(products), 3):
        columns = st.columns(3)
        for column, product in zip(columns, products[start : start + 3]):
            with column:
                with st.container(
                    border=True,
                    key=f"product_card_{key_prefix}_{product['id']}",
                ):
                    category = product["category"]
                    category_label = {
                        "dairy-alt": "Dairy alternatives",
                        "nuts": "Nuts",
                        "oil": "Oils",
                        "seeds": "Seeds",
                    }.get(category, category.title())
                    st.html(
                        f'<div class="goodroots-card-art">'
                        f'<img src="{category_image_data_uri(category)}" '
                        f'alt="{html.escape(category_label)} category illustration">'
                        "</div>"
                    )

                    st.subheader(product["name"])
                    if product["is_organic"]:
                        st.badge("Organic", icon=":material/eco:", color="green")
                    else:
                        st.badge("Everyday", icon=":material/storefront:")

                    st.html(
                        f'<div class="goodroots-card-price">'
                        f'${product["price"]:.2f}</div>'
                    )
                    if product["review_count"]:
                        st.caption(
                            f":material/star: {product['average_rating']:.2f} · "
                            f"{product['review_count']} reviews · {category_label}"
                        )
                    else:
                        st.caption(f"New · {category_label}")
                    st.html(
                        '<div class="goodroots-card-description">'
                        f'{html.escape(product["description"])}'
                        "</div>"
                    )

                    if st.button(
                        "Add to cart",
                        key=f"{key_prefix}_cart_{product['id']}",
                        icon=":material/shopping_bag:",
                        type="primary",
                        width="stretch",
                    ):
                        add_to_cart(product["id"])

                    with st.expander("Product details and reviews"):
                        product_reviews = reviews_by_product.get(product["id"], [])
                        if product_reviews:
                            for review in product_reviews:
                                st.markdown(
                                    f"**{review['reviewer_name']}** · "
                                    f":material/star: {review['rating']:.1f}"
                                )
                                st.write(review["review_text"])
                        else:
                            st.caption("No written reviews yet.")


def get_cart_items(products_by_id):
    cart = st.session_state.setdefault("cart", {})
    return [
        {"product": products_by_id[product_id], "quantity": quantity}
        for product_id, quantity in cart.items()
        if product_id in products_by_id and isinstance(quantity, int) and quantity > 0
    ]


def render_cart(products_by_id):
    st.title("Your cart", icon=":material/shopping_bag:")
    cart_items = get_cart_items(products_by_id)
    if not cart_items:
        st.info("Your cart is empty. Add a product from the catalog to get started.")
        return

    total = 0.0
    for item in cart_items:
        product = item["product"]
        quantity = item["quantity"]
        with st.container(border=True):
            image_col, details_col, quantity_col, remove_col = st.columns(
                [1, 3, 1, 1], vertical_alignment="center"
            )
            image_path = product.get("image_path")
            absolute_image_path = (
                os.path.join(os.path.dirname(__file__), image_path)
                if image_path
                else None
            )
            if absolute_image_path and os.path.isfile(absolute_image_path):
                image_col.image(absolute_image_path, width=100)
            details_col.subheader(product["name"])
            details_col.caption(
                f"${product['price']:.2f} each · {product['category']}"
            )
            new_quantity = quantity_col.number_input(
                "Quantity",
                min_value=1,
                max_value=99,
                value=quantity,
                key=f"cart_quantity_{product['id']}",
            )
            st.session_state.cart[product["id"]] = new_quantity
            total += product["price"] * new_quantity
            if remove_col.button(
                "Remove",
                key=f"remove_cart_{product['id']}",
                icon=":material/delete:",
            ):
                del st.session_state.cart[product["id"]]
                st.rerun()

    st.metric("Subtotal", f"${total:.2f}")
    st.caption("Local demo checkout only; this project does not collect payment details.")
    if st.button(
        "Continue to confirmation",
        key="review_cart",
        type="primary",
        icon=":material/lock:",
    ):
        st.session_state.cart_confirmation_pending = True
        st.rerun()


def render_order_confirmation(products_by_id):
    if not st.session_state.get("cart_confirmation_pending"):
        return
    cart_items = get_cart_items(products_by_id)
    if not cart_items:
        st.session_state.cart_confirmation_pending = False
        st.info("Your cart is empty.")
        return

    total = sum(
        item["product"]["price"] * item["quantity"] for item in cart_items
    )
    with st.container(border=True):
        st.subheader("Review and confirm")
        for item in cart_items:
            product = item["product"]
            st.write(
                f"{item['quantity']} × **{product['name']}** "
                f"— ${product['price'] * item['quantity']:.2f}"
            )
        st.markdown(f"**Order total: ${total:.2f}**")
        st.caption("This saves a demo order locally. No payment is collected.")
        confirm_col, cancel_col = st.columns(2)
        with confirm_col:
            if st.button(
                "Confirm order",
                key="confirm_cart_order",
                type="primary",
                icon=":material/check:",
                width="stretch",
            ):
                try:
                    order = checkout_cart(
                        [
                            {
                                "product_id": item["product"]["id"],
                                "quantity": item["quantity"],
                            }
                            for item in cart_items
                        ]
                    )
                    st.session_state.cart.clear()
                    st.session_state.cart_confirmation_pending = False
                    st.session_state.order_confirmation_message = (
                        f"Order #{order['batch_id']} confirmed — "
                        f"{len(order['items'])} product type(s), total ${order['total']:.2f}."
                    )
                    st.session_state.navigate_to_orders = True
                    st.rerun()
                except Exception as exc:
                    st.error("The order could not be completed.")
                    st.caption(str(exc))
        with cancel_col:
            if st.button(
                "Cancel",
                key="cancel_cart_confirmation",
                icon=":material/close:",
                width="stretch",
            ):
                st.session_state.cart_confirmation_pending = False
                st.rerun()


def navigate_to(page):
    st.session_state.navigation = page


def render_hero_art():
    image_path = os.path.join(os.path.dirname(__file__), "resources", "honey_hero.png")
    with open(image_path, "rb") as image_file:
        image_data = base64.b64encode(image_file.read()).decode("ascii")

    st.html(
        """
        <div class="goodroots-hero" aria-label="GoodRoots fresh food shopping">
          <div class="goodroots-copy">
            <div class="goodroots-eyebrow"><span></span> Better choices, every day</div>
            <h1>Good food.<br>Thoughtfully chosen.</h1>
            <p>Everyday essentials with honest reviews, trusted organic picks, and a little more care in every choice.</p>
          </div>
          <div class="goodroots-art" aria-label="Floating honey product illustration">
            <div class="goodroots-halo"></div>
            <div class="goodroots-orbit"></div>
            <div class="goodroots-pedestal"></div>
            <img class="goodroots-product" src="data:image/png;base64,__IMAGE_DATA__" alt="Golden honey jar">
            <div class="goodroots-note">Small-batch goodness<br><span>A little sweetness, naturally</span></div>
          </div>
        </div>
        """.replace("__IMAGE_DATA__", image_data)
    )


def render_overview(products, orders, reviews_by_product):
    render_hero_art()
    with st.container(horizontal=True, gap="small"):
        st.button(
            "Explore the shop",
            key="hero_browse",
            type="primary",
            icon=":material/storefront:",
            on_click=navigate_to,
            args=(":material/storefront: Shop catalog",),
        )
        st.button(
            "Ask the assistant",
            key="hero_assistant",
            icon=":material/chat:",
            on_click=navigate_to,
            args=(":material/chat: AI assistant",),
        )

    total_spent = sum(order["total"] for order in orders)
    metric_columns = st.columns(4)
    metric_columns[0].metric("Products", len(products))
    metric_columns[1].metric(
        "Average rating",
        f"{sum(p['average_rating'] for p in products) / max(len(products), 1):.2f} / 5",
    )
    metric_columns[2].metric("Demo orders", len(orders))
    metric_columns[3].metric("Demo order total", f"${total_spent:.2f}")

    st.header("Customer favourites", icon=":material/star:")
    favourites = sorted(
        (product for product in products if product["review_count"]),
        key=lambda product: (product["average_rating"], product["review_count"]),
        reverse=True,
    )[:3]
    render_product_grid(favourites, "featured", reviews_by_product)

    st.caption(
        "Orders are recorded locally for demonstration only. This app does not process payments."
    )


def render_catalog(products, reviews_by_product):
    st.title("Shop the catalog", icon=":material/storefront:")
    st.write("Search the store and narrow results by budget, category, rating, and organic status.")

    categories = sorted({product["category"] for product in products})
    max_price = max((product["price"] for product in products), default=100.0)
    with st.form("catalog_filters"):
        search_col, category_col = st.columns([2, 1])
        query = search_col.text_input("Search products", placeholder="Try honey, tea, or almonds")
        category = category_col.selectbox("Category", ["All categories", *categories])

        price_col, rating_col, organic_col, sort_col = st.columns(4)
        price_limit = price_col.slider(
            "Maximum price",
            min_value=0.0,
            max_value=float(max(10, int(max_price + 1))),
            value=float(max(10, int(max_price + 1))),
            step=1.0,
            format="$%.0f",
        )
        minimum_rating = rating_col.selectbox(
            "Minimum rating", [0.0, 3.0, 3.5, 4.0, 4.5, 5.0], index=0,
            format_func=lambda value: "Any rating" if value == 0 else f"{value:.1f}+ stars",
        )
        organic = organic_col.selectbox("Product type", ["All products", "Organic only", "Non-organic"])
        sort_order = sort_col.selectbox("Sort by", ["Recommended", "Price: low to high", "Top rated"])
        submitted = st.form_submit_button(
            "Show products", type="primary", icon=":material/search:"
        )

    if submitted:
        st.session_state.catalog_applied_filters = {
            "query": query,
            "category": category,
            "price_limit": price_limit,
            "minimum_rating": minimum_rating,
            "organic": organic,
            "sort_order": sort_order,
        }
    applied = st.session_state.get("catalog_applied_filters")

    filtered = products
    if applied:
        terms = applied["query"].strip().casefold().split()
        if terms:
            filtered = [
                product for product in filtered
                if all(
                    any(
                        term in field.casefold()
                        for field in (
                            product["name"],
                            product["description"],
                            product["category"],
                        )
                    )
                    for term in terms
                )
            ]
        if applied["category"] != "All categories":
            filtered = [
                product for product in filtered
                if product["category"] == applied["category"]
            ]
        filtered = [
            product for product in filtered
            if product["price"] <= applied["price_limit"]
        ]
        if applied["minimum_rating"]:
            filtered = [
                product for product in filtered
                if product["average_rating"] >= applied["minimum_rating"]
            ]
        if applied["organic"] == "Organic only":
            filtered = [product for product in filtered if product["is_organic"]]
        elif applied["organic"] == "Non-organic":
            filtered = [product for product in filtered if not product["is_organic"]]

    sort_order = applied["sort_order"] if applied else "Recommended"
    if sort_order == "Price: low to high":
        filtered = sorted(filtered, key=lambda product: product["price"])
    elif sort_order == "Top rated":
        filtered = sorted(
            filtered,
            key=lambda product: (product["average_rating"], product["review_count"]),
            reverse=True,
        )

    st.caption(f"{len(filtered)} product{'s' if len(filtered) != 1 else ''} found")
    render_product_grid(filtered, "catalog", reviews_by_product)


def render_assistant(products_by_id):
    st.title("AI shopping assistant", icon=":material/chat:")
    st.write(
        "Describe what you need in your own words. The assistant can search products, "
        "compare customer ratings, and add products to the cart. Say “order #2” or "
        "“buy it” to place an explicit demo order directly."
    )

    st.session_state.setdefault("chat_messages", [])
    for index, message in enumerate(st.session_state.chat_messages):
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message["role"] == "assistant":
                for product_id in message.get("recommendation_ids", []):
                    product = products_by_id.get(product_id)
                    if product and st.button(
                        f"Add {product['name']} · ${product['price']:.2f}",
                        key=f"chat_add_{index}_{product_id}",
                        icon=":material/shopping_bag:",
                    ):
                        add_to_cart(product_id)

    if not st.session_state.chat_messages:
        st.caption("Try: “Find organic honey under $20 with a rating of at least 4.5.”")

    def request_assistant_response():
        messages = [
            {"role": message["role"], "content": message["content"]}
            for message in st.session_state.chat_messages
        ]
        result = chat_agent.invoke({"messages": messages})
        response = result["messages"][-1].content
        if not isinstance(response, str):
            response = str(response)
        recommendation_ids = [
            int(match)
            for match in re.findall(r"\(ID\s*:\s*(\d+)\)", response, flags=re.IGNORECASE)
            if int(match) in products_by_id
        ]
        st.session_state.chat_messages.append(
            {
                "role": "assistant",
                "content": response,
                "recommendation_ids": recommendation_ids,
            }
        )
        st.session_state.chat_error = None

    if prompt := st.chat_input("What are you looking for?"):
        st.session_state.chat_messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            previous_assistant_message = next(
                (
                    message
                    for message in reversed(st.session_state.chat_messages[:-1])
                    if message["role"] == "assistant"
                    and message.get("recommendation_ids")
                ),
                None,
            )
            latest_recommendation_ids = (
                previous_assistant_message.get("recommendation_ids", [])
                if previous_assistant_message
                else st.session_state.get("last_recommendation_ids", [])
            )
            chosen_id = resolve_recommended_product(
                prompt, latest_recommendation_ids
            )
            if chosen_id is not None:
                product = products_by_id[chosen_id]
                if is_add_to_cart_request(prompt):
                    add_to_cart(chosen_id)
                    response = (
                        f"Added **{product['name']}** (${product['price']:.2f}) to your cart. "
                        "You can keep shopping or open Cart to review and confirm your demo order."
                    )
                elif is_explicit_order_request(prompt):
                    try:
                        order = checkout_cart(
                            [{"product_id": chosen_id, "quantity": 1}]
                        )
                        item = order["items"][0]
                        response = (
                            f"Demo order #{order['batch_id']} confirmed: "
                            f"1 × {item['name']} — ${item['price']:.2f}. "
                            f"Total: ${order['total']:.2f}."
                        )
                    except (ValueError, sqlite3.Error) as exc:
                        st.session_state.chat_error = str(exc)
                        st.error("The order could not be completed.")
                        st.caption(str(exc))
                        response = None
                    if previous_assistant_message:
                        previous_assistant_message["recommendation_ids"] = []
                    st.session_state.last_recommendation_ids = []
                else:
                    response = (
                        f"Selected **{product['name']}** (${product['price']:.2f}). "
                        "Say “add it to my cart” to add it, or “order #1” to place a demo order."
                    )
                if response:
                    st.session_state.chat_messages.append(
                        {"role": "assistant", "content": response}
                    )
                    st.markdown(response)
            elif is_add_to_cart_request(prompt):
                response = (
                    "Which recommendation should I add? Say “add #2 to cart” "
                    "or “add the second one to my cart.”"
                )
                st.session_state.chat_messages.append(
                    {"role": "assistant", "content": response}
                )
                st.markdown(response)
            else:
                try:
                    with st.spinner("Searching products and checking ratings…"):
                        request_assistant_response()
                    response_message = st.session_state.chat_messages[-1]
                    st.markdown(response_message["content"])
                    st.session_state.last_recommendation_ids = (
                        response_message["recommendation_ids"]
                    )
                except Exception as exc:
                    st.session_state.chat_error = str(exc)
                    st.error("The assistant could not complete that request.")
                    st.caption(str(exc))

    if st.session_state.get("chat_error"):
        if st.button(
            "Retry last request",
            key="retry_chat",
            icon=":material/refresh:",
        ):
            try:
                with st.spinner("Retrying your request…"):
                    request_assistant_response()
                st.rerun()
            except Exception as exc:
                st.session_state.chat_error = str(exc)
                st.error("The retry did not work. Check the connection or try again.")
                st.caption(str(exc))


def render_image_search(products_by_id, reviews_by_product):
    st.title("Shop by image", icon=":material/image_search:")
    st.write(
        "Upload a product photo to identify it and find similar items in the local catalog."
    )
    uploaded_file = st.file_uploader(
        "Choose a product image",
        type=["jpg", "jpeg", "png", "webp"],
        help="Supported formats: JPG, PNG, and WebP.",
    )
    if uploaded_file:
        st.image(uploaded_file, caption=uploaded_file.name, width=320)

    description_query = st.text_input(
        "Describe the product in the photo",
        placeholder="For example: honey, olive oil, oats, or green tea",
        help="If no vision model is configured, this description is used to search the catalog.",
    )
    vision_configured = bool(os.getenv("GROQ_VISION_MODEL"))
    if uploaded_file and not vision_configured and not description_query.strip():
        st.info(
            "This Groq account has no configured vision model. Add a short product "
            "description above to search the catalog, or configure GROQ_VISION_MODEL."
        )

    if uploaded_file and st.button(
        "Find matching products",
        type="primary",
        icon=":material/search:",
    ):
        suffix = os.path.splitext(uploaded_file.name)[1] or ".jpg"
        image_path = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as image_file:
                image_file.write(uploaded_file.getvalue())
                image_path = image_file.name

            with st.spinner("Looking at the image and searching the catalog…"):
                if description_query.strip():
                    attributes = {
                        "product_type": description_query.strip(),
                        "search_query": description_query.strip(),
                        "is_organic": None,
                        "description": (
                            "Catalog search based on your description; "
                            "the image was not analyzed by a vision model."
                        ),
                    }
                elif vision_configured:
                    description = describe_product_image.invoke(
                        {"image_path": image_path}
                    )
                    attributes = json.loads(description)
                else:
                    st.warning("Add a short product description before searching.")
                    return

                matches = json.loads(
                    search_products.invoke(
                        {
                            "query": attributes["search_query"],
                            "is_organic": attributes.get("is_organic"),
                        }
                    )
                )
            st.session_state.image_search = {
                "attributes": attributes,
                "products": [
                    products_by_id[match["id"]]
                    for match in matches
                    if match["id"] in products_by_id
                ],
            }
        except Exception as exc:
            st.error("Image search could not be completed.")
            if "api.smith.langchain.com" in str(exc) and "403" in str(exc):
                st.caption(
                    "LangSmith rejected the tracing API key (403 Forbidden). "
                    "Replace LANGSMITH_API_KEY in .env with a valid key from "
                    "your LangSmith account. This is separate from Groq vision access."
                )
            elif isinstance(exc, json.JSONDecodeError):
                st.caption(
                    "The vision model returned a response that was not valid JSON. "
                    "Try again or enter a short product description to search by text."
                )
            else:
                st.caption(
                    f"Check that GROQ_VISION_MODEL is an image-capable model available "
                    f"to this Groq account (currently configured: {vision_model}). "
                    "You can also describe the product above and search by text."
                )
            st.caption(str(exc))
        finally:
            if image_path and os.path.exists(image_path):
                os.remove(image_path)

    image_search = st.session_state.get("image_search")
    if image_search:
        attributes = image_search["attributes"]
        st.subheader("Image match")
        st.write(attributes.get("description", "Product details extracted from the image."))
        st.caption(f"Search terms: {attributes.get('search_query', '')}")
        render_product_grid(
            image_search["products"], "image", reviews_by_product
        )


def render_orders(orders):
    st.title("Your demo orders", icon=":material/receipt_long:")
    st.write("Orders placed in this demo are saved to the local SQLite database.")

    if not orders:
        st.info("No orders yet. Confirm an item from the catalog or AI assistant to see it here.")
        return

    total_spent = sum(order["total"] for order in orders)
    metric_columns = st.columns(2)
    metric_columns[0].metric("Orders placed", len(orders))
    metric_columns[1].metric("Demo order total", f"${total_spent:.2f}")

    for order in orders:
        with st.container(border=True):
            order_col, price_col = st.columns([3, 1])
            order_col.subheader(f"Order #{order['id']}")
            order_col.caption(order["ordered_at"])
            for item in order["items"].values():
                order_col.write(
                    f"{item['quantity']} × {item['product_name']} "
                    f"— ${item['price'] * item['quantity']:.2f}"
                )
            price_col.metric("Total", f"${order['total']:.2f}")


def main():
    products = load_catalog()
    products_by_id = {product["id"]: product for product in products}
    orders = load_orders()
    reviews_by_product = load_product_reviews()
    if st.session_state.pop("navigate_to_orders", False):
        st.session_state.navigation = ":material/receipt_long: Orders"
    confirmation_message = st.session_state.pop("order_confirmation_message", None)
    if confirmation_message:
        st.success(confirmation_message)

    cart_count = sum(st.session_state.get("cart", {}).values())
    with st.sidebar:
        st.title("GoodRoots", icon=":material/eco:")
        st.caption("Thoughtful shopping, made simple.")
        page = st.radio(
            "Navigation",
            [
                ":material/home: Overview",
                ":material/storefront: Shop catalog",
                ":material/chat: AI assistant",
                ":material/image_search: Shop by image",
                ":material/shopping_bag: Cart",
                ":material/receipt_long: Orders",
            ],
            label_visibility="collapsed",
            key="navigation",
        )
        st.caption(f"{cart_count} item(s) in cart")
        st.divider()
        st.caption("Demo store · Local catalog · No real payments")

    render_order_confirmation(products_by_id)
    if page.endswith("Overview"):
        render_overview(products, orders, reviews_by_product)
    elif page.endswith("Shop catalog"):
        render_catalog(products, reviews_by_product)
    elif page.endswith("AI assistant"):
        render_assistant(products_by_id)
    elif page.endswith("Shop by image"):
        render_image_search(products_by_id, reviews_by_product)
    elif page == ":material/shopping_bag: Cart":
        render_cart(products_by_id)
    else:
        render_orders(orders)


main()
