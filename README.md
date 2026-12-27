# AI Shopping Agent

A conversational AI shopping assistant that searches a local product catalog, retrieves customer ratings, supports product-image identification, and places an order only after explicit confirmation.

## Features

- Searchable, filterable catalog with price, category, rating, and organic filters
- Compact, consistent product cards with original illustrations for every category, customer ratings, and written reviews
- AI shopping recommendations with natural-language cart additions such as `add #2 to cart`
- Direct demo-order checkout from explicit AI chat commands such as `order #2`
- Image upload search using an available vision model or a typed description fallback
- Quantity-aware cart and explicit multi-item demo-order confirmation
- Local order history, subtotals, and overview metrics
- Responsive Streamlit layouts for desktop and smaller screens
- Animated 3D-inspired storefront hero, subtle product-card motion, and reduced-motion support
- No payment collection; orders are demo records in SQLite

## Tech Stack

- Python
- Streamlit
- LangChain Agents
- Groq LLM and vision models
- SQLite
- Python dotenv

## Project Structure

```text
Shopping_agent/
├── app.py               # Streamlit web interface
├── shopping_agent.py    # Agent, tools, and system prompt
├── settings.py          # Environment-backed application settings
├── .env.example         # Environment variable template
├── chat_selection.py    # Explicit product selection from assistant results
├── reviews_api.py       # Product rating queries
├── setup_db.py          # Creates and seeds the SQLite database
├── store.db             # Product, review, and order database
├── resources/            # Example product images
└── tests/                # Streamlit UI and checkout tests
```

## Prerequisites

- Python 3.10+
- A [Groq API key](https://console.groq.com)

## Setup

1. Create and activate a virtual environment:

```bash
python -m venv .venv
.venv\Scripts\activate
```

2. Install the required packages:

```bash
pip install python-dotenv langchain langchain-groq streamlit
```

3. Create `.env` from the template and set your API keys:

```powershell
Copy-Item .env.example .env
```

Set `GROQ_API_KEY` to your Groq key in `.env`. LangSmith tracing is disabled by
default and is not required to run the shopping agent. To enable it later, set
`LANGSMITH_TRACING=true` and `LANGCHAIN_TRACING_V2=true`, then add a valid
`LANGSMITH_API_KEY`. The `.env` file is local and excluded from Git. Adjust the
model, token, and database settings in `.env` as needed.

4. Initialize the SQLite database:

```bash
python setup_db.py
```

## Run

Start the full shopping experience:

```bash
python -m streamlit run app.py
```

Open `http://localhost:8501` in your browser.

The app includes an overview dashboard, searchable and filterable product catalog,
AI shopping chat, product reviews, image-based product search, a quantity-aware cart,
explicit order confirmation, and local order history. Product cards use a consistent
category illustration; uploaded/sample photos remain available for image search.
Orders are demo records only; no payment is collected.

Image searches work without a vision model when you type a short description of the
uploaded product. To enable automatic image identification, set `GROQ_VISION_MODEL`
in `.env` to an image-capable model available to your Groq account. The default is
`qwen/qwen3.8-27b`, which supports image input on Groq.

You can also run the agent in an interactive terminal:

```bash
python shopping_agent.py
```

Enter a product request, then reply with an explicit confirmation or product number
to place an order. Type `exit` to end the session.

## Shopping features

- Search naturally: `I want organic honey under $20 with a 4.5+ rating.`
- Filter the catalog by category, maximum price, minimum rating, and organic status.
- Expand **Product details and reviews** to read customer feedback.
- Use the AI assistant to compare products; add a recommendation to the cart from its product button or say which listed option to add.
- Upload a product image in **Shop by image** and enter a brief description if automatic vision is not configured.
- Adjust product quantities in **Cart**, review the full subtotal, then confirm the demo order.
- Review order totals and past line items in **Orders**.

Run the headless UI and checkout tests with:

```bash
python -m unittest discover -s tests
```

## Database

`setup_db.py` creates or migrates `store.db` with these tables:

- `products` — the local shopping catalog, including optional local image paths
- `reviews` — customer ratings and comments
- `orders` — confirmed order line items
- `order_batches` — multi-item order totals

## Safety and Data

This project uses a local SQLite database and does not process real payments. The `checkout` tool creates a demo order record and should be replaced with a real payment and order-management integration before production use.
