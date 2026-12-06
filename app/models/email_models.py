from pydantic import BaseModel
from typing import Optional, List, Dict, Any

class EmailVerificationRequest(BaseModel):
    """
    Model representing an email verification request.

    Attributes:
        email (str): The email address to be verified.
    """
    email: str

class EmailVerificationResult(BaseModel):
    """
    Model representing the result of an email verification.

    Attributes:
        email (str): The email address that was verified.
        is_valid_syntax (bool): Whether the email has valid syntax.
        is_valid_domain (bool): Whether the email's domain is valid.
        has_mx_record (bool): Whether the email's domain has MX records.
        is_disposable (bool): Whether the email is from a disposable domain.
        verification_date (str): The date and time when the verification was performed.
        mx_details (List[Dict[str, Any]]): Details of the MX records associated with the email's domain.
    """
    email: str
    is_valid_syntax: bool
    is_valid_domain: bool
    has_mx_record: bool
    is_disposable: bool
    verification_date: str
    mx_details: List[Dict[str, Any]] = []

class EmailVerificationHistory(BaseModel):
    """
    Model representing the verification history of an email.

    Attributes:
        email (str): The email address whose verification history is being stored.
        verifications (list[EmailVerificationResult]): A list of verification results for the email.
    """
    email: str
    verifications: list[EmailVerificationResult]
