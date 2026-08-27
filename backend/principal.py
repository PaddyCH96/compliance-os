from dataclasses import dataclass, field
from typing import List, Union


@dataclass
class ApiKeyPrincipal:
    api_key_id: str
    org_id: str
    scopes: List[str] = field(default_factory=lambda: ["*"])
    rate_limit: int = 60


@dataclass
class UserPrincipal:
    user_id: str
    org_id: str
    role: str = "VIEWER"


Principal = Union[ApiKeyPrincipal, UserPrincipal]
