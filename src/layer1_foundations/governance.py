from dataclasses import dataclass, field
from typing import List, Dict
from datetime import datetime
import hashlib


@dataclass
class DataGovernancePolicy:
    """Defines PII handling, retention, and data lineage rules for ChampInvestors."""

    pii_fields: List[str] = field(default_factory=lambda: [
        "advisor_name", "advisor_email", "advisor_phone",
        "customer_name", "customer_ssn", "customer_email",
        "customer_phone", "customer_address",
    ])

    sensitive_financial_fields: List[str] = field(default_factory=lambda: [
        "customer_net_worth", "customer_portfolio_value",
        "advisor_compensation", "advisor_book_value",
    ])

    retention_days: Dict[str, int] = field(default_factory=lambda: {
        "raw_advisor_data": 365,
        "raw_customer_data": 2 * 365,
        "sales_interactions": 3 * 365,
        "model_artifacts": 5 * 365,
        "audit_logs": 7 * 365,
    })

    allowed_purposes: List[str] = field(default_factory=lambda: [
        "sales_pitch_generation",
        "propensity_scoring",
        "product_recommendation",
        "performance_reporting",
        "model_training",
    ])

    def mask_pii(self, record: Dict) -> Dict:
        masked = record.copy()
        for field_name in self.pii_fields:
            if field_name in masked:
                raw_val = str(masked[field_name])
                masked[field_name] = self._pseudonymize(raw_val)
        return masked

    def _pseudonymize(self, value: str) -> str:
        hashed = hashlib.sha256(value.encode()).hexdigest()[:12]
        return f"MASKED-{hashed}"

    def validate_purpose(self, purpose: str) -> bool:
        if purpose not in self.allowed_purposes:
            raise PermissionError(
                f"Data use purpose '{purpose}' not in approved list: {self.allowed_purposes}"
            )
        return True

    def audit_log_entry(self, user: str, action: str, dataset: str, purpose: str) -> Dict:
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "user": user,
            "action": action,
            "dataset": dataset,
            "purpose": purpose,
            "approved": purpose in self.allowed_purposes,
        }

    def get_retention_policy(self, dataset: str) -> int:
        return self.retention_days.get(dataset, 365)
