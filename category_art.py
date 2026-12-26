import base64
from functools import lru_cache
from pathlib import Path

RESOURCE_DIR = Path(__file__).resolve().parent / "resources" / "categories"

CATEGORY_IMAGES = {
    "honey": "honey.svg",
    "oil": "oil.svg",
    "nuts": "nuts.svg",
    "seeds": "seeds.svg",
    "grains": "grains.svg",
    "tea": "tea.svg",
    "coffee": "coffee.svg",
    "snacks": "snacks.svg",
    "dairy-alt": "dairy.svg",
}


@lru_cache(maxsize=len(CATEGORY_IMAGES))
def category_image_data_uri(category: str) -> str:
    """Return a self-contained category illustration for a product card."""
    filename = CATEGORY_IMAGES.get(category, "pantry.svg")
    image = (RESOURCE_DIR / filename).read_bytes()
    encoded = base64.b64encode(image).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"
