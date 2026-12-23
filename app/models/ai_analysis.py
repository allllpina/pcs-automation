from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class BusinessFit(StrEnum):
    FITS = "fits"
    DOES_NOT_FIT = "does_not_fit"
    UNCERTAIN = "uncertain"


class BookingStatus(StrEnum):
    DIRECT_BOOKING = "direct_booking"
    BOOKING_REQUEST = "booking_request"
    CALLBACK_ONLY = "callback_only"
    CONTACT_FORM_ONLY = "contact_form_only"
    EXTERNAL_BOOKING = "external_booking"
    NO_BOOKING_SIGNAL_DETECTED = "no_booking_signal_detected"
    UNKNOWN = "unknown"


class FormType(StrEnum):
    DIRECT_BOOKING = "direct_booking"
    BOOKING_REQUEST = "booking_request"
    CALLBACK_REQUEST = "callback_request"
    GENERAL_CONTACT = "general_contact"
    UNKNOWN = "unknown"


class EvidenceType(StrEnum):
    PAGE_TEXT = "page_text"
    LINK = "link"
    FORM = "form"
    CONTACT_DETAIL = "contact_detail"


class DigitalGapType(StrEnum):
    NO_DIRECT_BOOKING_DETECTED = "no_direct_booking_detected"
    MANUAL_INQUIRY_FLOW = "manual_inquiry_flow"
    LIMITED_PRICING_INFORMATION = "limited_pricing_information"
    LIMITED_SERVICE_INFORMATION = "limited_service_information"
    LIMITED_CONTACT_OPTIONS = "limited_contact_options"
    UNCLEAR_BOOKING_PROCESS = "unclear_booking_process"


# Final, backend-resolved evidence reference.
class EvidenceReference(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_id: str
    page_url: str
    evidence_type: EvidenceType

    excerpt: str | None = Field(default=None, max_length=500)
    # Backend-owned source values (especially booking URLs) must remain intact.
    observed_value: str | None = None
    form_index: int | None = Field(default=None, ge=0)


class FormAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    form_index: int = Field(ge=0)
    classification: FormType
    explanation: str = Field(min_length=1, max_length=500)
    evidence: list[EvidenceReference] = Field(min_length=1)


class DigitalGap(BaseModel):
    model_config = ConfigDict(extra="forbid")

    gap_type: DigitalGapType
    description: str = Field(min_length=1, max_length=500)
    confidence: float = Field(ge=0.0, le=1.0)
    evidence: list[EvidenceReference] = Field(min_length=1)


class AIAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    business_fit: BusinessFit
    fit_explanation: str = Field(min_length=1, max_length=1000)

    booking_status: BookingStatus
    form_assessments: list[FormAssessment] = Field(default_factory=list)

    digital_gaps: list[DigitalGap] = Field(default_factory=list)

    summary: str = Field(min_length=1, max_length=1500)
    confidence: float = Field(ge=0.0, le=1.0)

    uncertainty_reasons: list[str] = Field(default_factory=list)
    evidence: list[EvidenceReference] = Field(default_factory=list)


# These models are used only for the LLM response.
# The backend resolves evidence_ids into EvidenceReference objects.


class FormAssessmentDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    form_index: int = Field(ge=0)
    classification: FormType
    explanation: str = Field(min_length=1, max_length=500)
    evidence_ids: list[str] = Field(min_length=1)


class DigitalGapDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    gap_type: DigitalGapType
    description: str = Field(min_length=1, max_length=500)
    confidence: float = Field(ge=0.0, le=1.0)
    evidence_ids: list[str] = Field(min_length=1)


class AIAnalysisDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    business_fit: BusinessFit
    fit_explanation: str = Field(min_length=1, max_length=1000)

    booking_status: BookingStatus
    form_assessments: list[FormAssessmentDraft] = Field(default_factory=list)

    digital_gaps: list[DigitalGapDraft] = Field(default_factory=list)

    summary: str = Field(min_length=1, max_length=1500)
    confidence: float = Field(ge=0.0, le=1.0)

    uncertainty_reasons: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
