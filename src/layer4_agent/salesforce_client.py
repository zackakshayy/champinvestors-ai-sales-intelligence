"""
Layer 4 — Salesforce Dashboard Integration (Mock)
Pushes pitches, scores, and feedback to Salesforce CRM objects.
"""

import json
import os
import random
import uuid
from datetime import datetime
from typing import Dict, List


class SalesforceClient:
    """Mock Salesforce client. Replace _api_call with real simple_salesforce in production."""

    def __init__(self, config: Dict):
        self.mock_mode = config.get("mock_mode", True)
        self.org_url = config.get("org_url", "https://champinvestors.my.salesforce.com")
        self.api_version = config.get("api_version", "v58.0")
        self._session_token = "MOCK_TOKEN_" + uuid.uuid4().hex[:16].upper()
        self._records: List[Dict] = []

    def push_pitch(self, pitch: Dict) -> Dict:
        """Creates / updates a Salesforce Lead or Opportunity with the pitch."""
        sf_record = {
            "sf_id": "00Q" + uuid.uuid4().hex[:15].upper(),
            "object_type": "Lead",
            "advisor_id": pitch.get("advisor_id"),
            "advisor_name": pitch.get("advisor_name"),
            "company": pitch.get("advisor_firm"),
            "product_pitched__c": pitch.get("product_name"),
            "propensity_score__c": pitch.get("propensity_score"),
            "pitch_subject__c": pitch.get("subject_line"),
            "pitch_body__c": pitch.get("pitch_body", "")[:255],  # truncated for SF field limit
            "pitch_id__c": pitch.get("pitch_id"),
            "status": "Open - Not Contacted",
            "lead_source": "AI Sales Intelligence",
            "created_date": datetime.utcnow().isoformat(),
            "pushed_at": datetime.utcnow().isoformat(),
            "mock": self.mock_mode,
        }
        result = self._api_call("POST", f"/services/data/{self.api_version}/sobjects/Lead/", sf_record)
        self._records.append(sf_record)
        return result

    def push_batch_pitches(self, pitches: List[Dict]) -> Dict:
        results = {"pushed": 0, "failed": 0, "sf_ids": []}
        for p in pitches:
            try:
                res = self.push_pitch(p)
                results["pushed"] += 1
                results["sf_ids"].append(res.get("id", "MOCK"))
            except Exception:
                results["failed"] += 1
        return results

    def update_opportunity_score(self, advisor_id: str, product_id: str, score: float) -> Dict:
        payload = {
            "advisor_id__c": advisor_id,
            "product_id__c": product_id,
            "propensity_score__c": score,
            "score_updated_at__c": datetime.utcnow().isoformat(),
        }
        return self._api_call("PATCH", f"/services/data/{self.api_version}/sobjects/Opportunity/advisor_{advisor_id}/", payload)

    def log_feedback(self, pitch_id: str, score: int, comment: str = "") -> Dict:
        payload = {
            "pitch_id__c": pitch_id,
            "feedback_score__c": score,
            "feedback_comment__c": comment,
            "captured_at__c": datetime.utcnow().isoformat(),
        }
        return self._api_call("POST", f"/services/data/{self.api_version}/sobjects/ChampFeedback__c/", payload)

    def get_dashboard_summary(self) -> Dict:
        return {
            "total_pitches_pushed": len(self._records),
            "avg_propensity_score": round(
                sum(r.get("propensity_score__c", 0) for r in self._records) / max(len(self._records), 1), 3
            ),
            "org_url": self.org_url,
            "api_version": self.api_version,
            "session_token": self._session_token[:20] + "...",
            "as_of": datetime.utcnow().isoformat(),
        }

    def export_pushed_records(self, output_path: str) -> str:
        import pandas as pd
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        pd.DataFrame(self._records).to_csv(output_path, index=False)
        return output_path

    def _api_call(self, method: str, endpoint: str, payload: Dict) -> Dict:
        if self.mock_mode:
            return {
                "id": "00Q" + uuid.uuid4().hex[:15].upper(),
                "success": True,
                "errors": [],
                "mock": True,
                "endpoint": endpoint,
                "method": method,
            }
        raise NotImplementedError("Live Salesforce integration requires simple_salesforce and credentials in .env")
