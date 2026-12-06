from pydantic import BaseModel
from typing import Optional, List, Dict, Any

# This is for the mx_details that are saved in the database and returned in the response 
class MXDetails(BaseModel):
    mx_server: str
    preference: int
    ip_address: str
    company_name: Optional[str]