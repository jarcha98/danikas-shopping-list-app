from typing import Optional

from pydantic import BaseModel, Field


class ListItemCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=240)
    notes: str = Field(default="", max_length=2000)
    target_price: Optional[float] = None
    category: str = Field(default="", max_length=40)


class ListItemFromUrlRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2048)


class ProductSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=120)


class ProductSearchResultInput(BaseModel):
    title: str = Field(max_length=300)
    url: str = Field(max_length=2048)
    retailer: str = Field(max_length=120)
    snippet: str = Field(default="", max_length=1000)
    image_url: Optional[str] = None
    price: Optional[float] = None
    display_title: str = Field(default="", max_length=300)


class EnrichSearchResultsRequest(BaseModel):
    results: list[ProductSearchResultInput]


class ListItemUpdateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=240)
    checked: bool
    notes: str = Field(default="", max_length=2000)
    target_price: Optional[float] = None
    image_url: str = Field(default="", max_length=2048)
    category: str = Field(default="", max_length=40)


class FetchImageRequest(BaseModel):
    url: Optional[str] = Field(default=None, max_length=2048)


class ItemSourceCreateRequest(BaseModel):
    retailer: str = Field(min_length=1, max_length=120)
    url: str = Field(default="", max_length=2048)
    price_seen: Optional[float] = None


class ItemSourceUpdateRequest(BaseModel):
    retailer: str = Field(min_length=1, max_length=120)
    url: str = Field(default="", max_length=2048)
    price_seen: Optional[float] = None
