# AI Shopping Agent

A conversational AI shopping assistant that searches a local product catalog, retrieves customer ratings, supports product-image identification, and places an order only after explicit confirmation.

## Features

- Text-based product search with price and organic-product filters
- Customer rating lookup for matching products
- Product-image recognition and similar-product search
- SQLite-backed catalog, reviews, and orders
- Streamlit chat interface
- Confirmation-based checkout flow that prevents unconfirmed purchases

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
├── reviews_api.py       # Product rating queries
├── setup_db.py          # Creates and seeds the SQLite database
├── store.db             # Product, review, and order database
└── resources/           # Example product images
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

3. Create a `.env` file in the project directory:

```dotenv
GROQ_API_KEY=your_groq_api_key_here
```

4. Initialize the SQLite database:

```bash
python setup_db.py
```

## Run

Start the Streamlit application:

```bash
streamlit run app.py
```

Open `http://localhost:8501` in your browser.

You can also run the agent with the sample prompt in `shopping_agent.py`:

```bash
python shopping_agent.py
```

## Usage

- Search naturally: `I want organic honey under $20 with a 4.5+ rating.`
- Upload a product image and select **Find similar products** to search visually.
- The agent displays matching products with their product IDs and ratings.
- It creates an order only after you explicitly confirm a product.

## Database

`setup_db.py` creates `store.db` with three tables:

- `products` — the local shopping catalog
- `reviews` — customer ratings and comments
- `orders` — confirmed purchases

## Safety and Data

This project uses a local SQLite database and does not process real payments. The `checkout` tool creates a demo order record and should be replaced with a real payment and order-management integration before production use.
