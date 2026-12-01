from __future__ import annotations
from datetime import datetime, timezone
from typing import Literal
from pydantic import BaseModel, Field, HttpUrl

Status = Literal[
    "COMPATIBLE_NO_PTF_CONFIRMED", "COMPATIBLE_PTF_REQUIRED",
    "COMPATIBLE_MAINTENANCE_UNCONFIRMED", "VERSION_UPGRADE_REQUIRED",
    "INCOMPATIBLE_OR_UNSUPPORTED", "VALIDATION_IN_PROGRESS",
    "VERSION_DETAIL_INSUFFICIENT", "NOT_VERIFIED", "ACCESS_RESTRICTED",
    "CONFLICTING_EVIDENCE",
]

class Evidence(BaseModel):
    official_vendor: str
    source_title: str
    full_url: HttpUrl
    retrieved_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_official_domain: bool = False
    http_retrieval_status: str = "MODEL_GROUNDED"
    exact_quote_or_table_cell: str
    product_match: bool = False
    version_match: bool = False
    os_match: bool = False
    evidence_type: str = "WEB"
    evidence_location: str = ""
    verified_coverage: bool = False

class PTF(BaseModel):
    ptf_id: str
    applies_to_vendor: str
    applies_to_product: str
    applies_to_version: str
    target_os: str = "IBM z/OS 3.2"
    mandatory_optional_conditional: str = "UNKNOWN"
    purpose: str = ""
    source_url: HttpUrl
    evidence_excerpt: str
    verification_status: str = "UNVERIFIED"

class Assessment(BaseModel):
    inventory_id: int
    original_vendor: str
    original_product: str
    original_version: str = ""
    source_sheet: str = "Sheet2"
    source_row: int
    target_os: str = "IBM z/OS 3.2"
    status: Status
    compatibility_yes_no_unknown: Literal["YES", "NO", "UNKNOWN"] = "UNKNOWN"
    verified: bool = False
    research_summary: str
    proposed_upgrade_version: str | None = None
    ptf_requirement_status: Literal["REQUIRED", "NOT_REQUIRED_VERIFIED", "UNKNOWN", "NOT_APPLICABLE"] = "UNKNOWN"
    ptf_installation_status: str = "UNKNOWN"
    confidence: str = "LOW"
    limitations: list[str] = []
    evidence: list[Evidence] = []
    ptfs: list[PTF] = []
    usage: dict = {}
    research_stage: str = "SAVED"
