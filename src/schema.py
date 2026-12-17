"""The brief's fixed format. The model fills this in; code checks it."""
from pydantic import BaseModel, Field


class Figure(BaseModel):
    name: str = Field(description="What the figure is, e.g. 'Free cash flow'")
    value: str = Field(description="The number exactly as printed in the report, e.g. '-1,040'")
    unit: str = Field(description="e.g. 'million €', '%', '€ per share'")
    period: str = Field(description="e.g. 'Q3 2026' or 'January–September 2026'")
    page: int = Field(description="Page where the figure appears")


class Statement(BaseModel):
    text: str = Field(description="A short statement in your own words")
    page: int = Field(description="Page that supports it")


class IssuerBrief(BaseModel):
    issuer: str
    summary: str = Field(description="Two or three sentences on the issuer's credit picture")
    key_figures: list[Figure]
    outlook: list[Statement]
    risks: list[Statement]
    open_questions: list[str] = Field(
        description="Anything unclear or not found in the evidence")