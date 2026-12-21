"""Declare each callable tool once. Its schema also validates incoming arguments."""

from dataclasses import dataclass
from typing import Callable, Literal

from pydantic import BaseModel, ConfigDict, Field

from tools.retrieval import search_knowledge
from tools.species import planting_guide, recommend_species, seedling_calculator


@dataclass(frozen=True)
class Tool:
    description: str
    inputs: type[BaseModel]
    run: Callable

    def declaration(self, name):
        schema = self.inputs.model_json_schema()
        # Gemini ignores this key with a warning; Pydantic still rejects extra arguments.
        schema.pop("additionalProperties", None)
        return {"name": name, "description": self.description, "parameters": schema}


class Inputs(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class SearchInput(Inputs):
    query: str = Field(min_length=2, max_length=300, description="Search words in English")
    species: str = Field("", max_length=100, description="Scientific or local species name, if any")


class SiteInput(Inputs):
    salinity_ppt: float | None = Field(None, ge=0, le=100, description="Water salinity in ppt, if known")
    tidal_zone: Literal["low", "mid", "high"] | None = Field(None, description="Intertidal position of the site")
    substrate: Literal["soft_mud", "firm_mud", "sandy", "coral_rock"] | None = None
    setting: Literal["riverine", "estuarine", "fringe", "interior"] | None = Field(
        None, description="riverine=river bank, estuarine=river mouth, fringe=open coast, interior=back of forest")
    new_site: bool = Field(False, description="True only when the user is now describing a different place")


class GuideInput(Inputs):
    species: str = Field(min_length=3, max_length=100, description="Scientific, genus or local name")


class SeedlingInput(Inputs):
    area_hectares: float = Field(gt=0, le=1000, description="Planting area in hectares (1 ha = 10,000 m2)")
    spacing_m: float | None = Field(None, ge=0.25, le=20, description="Distance between seedlings in metres")
    expected_loss_percent: float = Field(0, ge=0, le=95, description="Extra allowance the user asks for")


TOOLS: dict[str, Tool] = {
    "search_knowledge": Tool(
        "Search the cited species profiles and general mangrove notes. Use for facts about a species, ecology, "
        "zonation, threats, site assessment, restoration practice and why plantings fail.",
        SearchInput, search_knowledge),
    "recommend_species": Tool(
        "Rank mangrove species for a planting site. Use when asked what to plant or whether a site suits species. "
        "Conditions given earlier in the conversation are filled in automatically.",
        SiteInput, recommend_species),
    "planting_guide": Tool(
        "Page-checked planting and nursery points for a species or genus. Use for how-to-plant questions.",
        GuideInput, planting_guide),
    "seedling_calculator": Tool(
        "Calculate how many seedlings an area needs. Use for any seedling count or planting quantity.",
        SeedlingInput, seedling_calculator),
}