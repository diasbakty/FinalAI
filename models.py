from typing import TypedDict, Optional, Literal
from pydantic import BaseModel, Field

# --- GMAIL LABEL CONFIGURATION ---
# Mapping category names to their unique Gmail API IDs
LABEL_MAPPING = {
    "Auth": "Label_2115536118040970091",
    "Receipts": "Label_6405027117155605508",
    "Newsletter": "Label_2732447679086661745",
    "Personal": "Label_6404081650789613399",
    "Other": None # Emails in this category will remain in the general Inbox
}

# --- DATA EXTRACTION MODELS ---

class EmailFeatures(BaseModel):
    """Features helping the AI to distinguish between email categories."""
    contains_security_codes: bool = Field(
        description="Does the email contain 2FA codes, one-time codes, password reset links, new device logins or similar alerts, related to the authentication and security?"
    )
    is_transactional: bool = Field(
        description="Is this a receipt, invoice, order confirmation, or shipping/delivery update for a specific purchase?"
    )
    has_marketing_elements: bool = Field(
        description="Does it contain promotional offers, newsletters, unsubscribe buttons, generic system notification (e.g. 'Storage full') or other features, identifying a newsletter?"
    )
    is_personal_tone: bool = Field(
        description="Does the email look like it was written by a human for a specific person?"
    )

class EmailCategory(BaseModel):
    """The final decision of the AI Organizer."""
    category: Literal["Auth", "Receipts", "Newsletter", "Personal", "Other"] = Field(
        description="The target category for the email based on its intent."
    )
    priority_level: int = Field(
        description="How important is this email? 1 (low) to 5 (critical/time-sensitive).",
        ge=1, le=5
    )
    summary: str = Field(
        description="A very brief summary of what this email is about (for logs)."
    )

# --- LANGGRAPH STATE ---

class EmailState(TypedDict):
    """The memory of our Smart Organizer agent."""
    email_id: str
    sender: str
    subject: str
    body: str
    features: Optional[EmailFeatures]
    category_verdict: Optional[EmailCategory]
    label_to_apply: Optional[str]