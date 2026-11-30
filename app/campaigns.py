"""Campaign intake endpoints.

This module deliberately does not scrape campaign pages or infer access rights.
It validates the supplied URL, identifies a known host, and returns a safe
intake checklist. Provider API integrations can be added behind this contract
once their official API, scopes, and account permissions are configured.
"""
from enum import Enum
from typing import Optional
from urllib.parse import urlparse

from fastapi import APIRouter
from pydantic import AnyHttpUrl, BaseModel, Field


router = APIRouter(tags=["campaigns"])


class CampaignProvider(str, Enum):
    WHOP = "whop"
    GENERIC = "generic"


class CampaignInspectRequest(BaseModel):
    url: AnyHttpUrl
    title: Optional[str] = Field(default=None, max_length=160)
    brief: Optional[str] = Field(default=None, max_length=12000)
    authorized_source_urls: list[AnyHttpUrl] = Field(default_factory=list, max_length=30)


class CampaignInspectResponse(BaseModel):
    provider: CampaignProvider
    campaign_url: str
    title: Optional[str]
    brief: Optional[str]
    authorized_source_urls: list[str]
    inspection_status: str
    access_note: str
    next_steps: list[str]


def classify_campaign_provider(url: str) -> CampaignProvider:
    """Classify only by exact host/suffix; never fetch the supplied URL."""
    hostname = (urlparse(url).hostname or "").lower().rstrip(".")
    if hostname == "whop.com" or hostname.endswith(".whop.com"):
        return CampaignProvider.WHOP
    return CampaignProvider.GENERIC


@router.post("/campaigns/inspect", response_model=CampaignInspectResponse)
def inspect_campaign(request: CampaignInspectRequest) -> CampaignInspectResponse:
    campaign_url = str(request.url)
    provider = classify_campaign_provider(campaign_url)
    has_brief = bool((request.brief or "").strip())

    if provider == CampaignProvider.WHOP:
        access_note = (
            "This is a Whop URL. A public experience URL does not grant access "
            "to private campaign content. Official authenticated API access and "
            "the required account scopes must be configured before automatic "
            "campaign details can be imported."
        )
        next_steps = [
            "Confirm that you own or are authorized to access this Whop experience.",
            "Add the campaign brief and any reference links you are permitted to use.",
            "Connect an official Whop API integration when its credentials and scopes are available.",
            "Review campaign rules and source permissions before generating clips.",
        ]
        status = "manual_review_required"
    else:
        access_note = (
            "The URL was accepted as a campaign reference, but its page was not "
            "scraped. Supply the campaign brief and authorized source links below."
        )
        next_steps = [
            "Paste the campaign requirements and prohibited-content rules.",
            "Add only source videos you own, licensed, or are otherwise authorized to process.",
            "Review the supplied campaign details before starting a clipping job.",
        ]
        status = "brief_required" if not has_brief else "ready_for_review"

    return CampaignInspectResponse(
        provider=provider,
        campaign_url=campaign_url,
        title=request.title,
        brief=request.brief,
        authorized_source_urls=[str(item) for item in request.authorized_source_urls],
        inspection_status=status,
        access_note=access_note,
        next_steps=next_steps,
    )
