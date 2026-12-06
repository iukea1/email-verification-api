# email-verification-api

A FastAPI service that checks whether an email address is worth sending to:

- **Syntax**: is the address well-formed?
- **Domain**: does the domain resolve?
- **MX records**: does it accept mail, which servers, their IPs, and who owns them (WHOIS)?
- **Disposable**: is it a throwaway inbox (10minutemail and friends)?

Every check is saved to SQLite so you can pull an address's verification history.

## Run it

```bash
pip install -r requirements.txt
cd app && uvicorn main:app --reload
```

```bash
curl -X POST localhost:8000/verify-email -H 'Content-Type: application/json' -d '{"email": "someone@example.com"}'
curl localhost:8000/verification-history/someone@example.com
```

## Design notes
### Usage of `pydantic` Models for Data Validation and Serialization

In this repository, `pydantic` models are used for data validation and serialization. `pydantic` provides a way to define data models with type annotations and validation rules. It ensures that the data being processed is valid and conforms to the expected structure.

### Examples of `pydantic` Models

#### `app/models/dns_lookup_module.py`

```python
from pydantic import BaseModel
from typing import Optional

class MXDetails(BaseModel):
    mx_server: str
    preference: int
    ip_address: str
    company_name: Optional[str]
```

#### `app/models/email_models.py`

```python
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

class EmailVerificationRequest(BaseModel):
    email: str

class EmailVerificationResult(BaseModel):
    email: str
    is_valid_syntax: bool
    is_valid_domain: bool
    has_mx_record: bool
    is_disposable: bool
    verification_date: str
    mx_details: List[Dict[str, Any]] = []
```

### Benefits of Using `pydantic`

- **Data Validation**: Ensures that the data being processed is valid and conforms to the expected structure.
- **Serialization**: Provides easy serialization and deserialization of data to and from JSON.
- **Type Safety**: Enforces type safety and helps catch errors early in the development process.

### Use of Type Hinting in the Repository

Type hinting is used throughout the repository to improve code readability, maintainability, and to catch potential errors early. It provides information about the expected types of variables, function parameters, and return values.

### Examples of Type Hinting

#### `app/database/db.py`

```python
from typing import Dict, Any

async def get_verification_history(self, email: str) -> Dict[str, Any]:
    # Function implementation
```

#### `app/models/dns_lookup_module.py`

```python
from typing import Optional

class MXDetails(BaseModel):
    mx_server: str
    preference: int
    ip_address: str
    company_name: Optional[str]
```

#### `app/models/email_models.py`

```python
from typing import Optional, List, Dict, Any

class EmailVerificationResult(BaseModel):
    email: str
    is_valid_syntax: bool
    is_valid_domain: bool
    has_mx_record: bool
    is_disposable: bool
    verification_date: str
    mx_details: List[Dict[str, Any]] = []
```

#### `app/services/email_verifier_service.py`

```python
from typing import Dict, Any, List, Union

async def verify_email(self, email: str) -> EmailVerificationResult:
    # Function implementation
```

### Benefits of Using Type Hinting

- **Code Readability**: Makes the code more readable and easier to understand.
- **Error Detection**: Helps catch potential errors early in the development process.
- **IDE Support**: Provides better support for code completion and type checking in modern IDEs.
