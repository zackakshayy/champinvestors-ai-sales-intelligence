"""
Layer 4 — Agentic Sales Agent
=============================================================================
A GENUINELY AGENTIC orchestrator (not a single LLM call).

For each financial advisor the agent runs an autonomous loop:

    PERCEIVE  →  REASON  →  DECIDE  →  ACT (tool use)  →  REFLECT

It has a registry of real, callable TOOLS and chooses which to invoke based
on the state it observes. It can decide to:
    • PITCH now (and which product + which template tier)
    • FOLLOW_UP (advisor previously engaged / shows pitch fatigue)
    • DEFER (propensity below action floor — revisit next cycle)
    • ESCALATE to a human (conflicting signals / compliance risk)

Two reasoning back-ends, same tool-using loop:
    • mock  = deterministic decision policy that narrates its reasoning
              (runs with no API key — used for the demo)
    • live  = Anthropic Claude with tool-calling (set llm.use_mock: false)

The agent emits a full DECISION TRACE per advisor for auditability — this is
what makes the system explainable *and* agentic.
=============================================================================
"""

import os
import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from .pitch_generator import PitchGenerator
from .salesforce_client import SalesforceClient


# ─────────────────────────────────────────────────────────────────────────────
#  Decision policy constants
# ─────────────────────────────────────────────────────────────────────────────
ACTION_FLOOR        = 0.40   # below this adjusted score → DEFER
HIGH_CONVICTION     = 0.75   # at/above → high-conviction template
FATIGUE_PITCH_COUNT = 6      # historical pitches that signal advisor fatigue
RECENT_PITCH_DAYS   = 21     # a pitch this recent → prefer a follow-up tone
ESCALATE_RISK_TIER  = 5      # product risk rating that needs human sign-off
                             # when paired with a conservative advisor


@dataclass
class AgentContext:
    """All data + service handles the agent's tools operate on."""
    advisors: pd.DataFrame
    products: pd.DataFrame
    recommendations: pd.DataFrame
    scored_pairs: pd.DataFrame
    explanations_by_pair: Dict[Tuple[str, str], Dict]
    sales_history: pd.DataFrame
    pitcher: PitchGenerator
    salesforce: SalesforceClient

    # derived caches (built lazily)
    _adv_index: Dict[str, Dict] = field(default_factory=dict)
    _prod_index: Dict[str, Dict] = field(default_factory=dict)
    _history_by_advisor: Dict[str, pd.DataFrame] = field(default_factory=dict)

    def build_indexes(self) -> None:
        self._adv_index = self.advisors.set_index("advisor_id").to_dict("index")
        self._prod_index = self.products.set_index("product_id").to_dict("index")
        for adv_id, grp in self.sales_history.groupby("advisor_id"):
            self._history_by_advisor[adv_id] = grp


# ─────────────────────────────────────────────────────────────────────────────
#  The agent
# ─────────────────────────────────────────────────────────────────────────────
class SalesAgent:
    """Autonomous, tool-using sales agent."""

    def __init__(self, ctx: AgentContext, use_mock: bool = True, model: str = "claude-sonnet-4-6"):
        self.ctx = ctx
        self.use_mock = use_mock
        self.model = model
        self._client = None
        self.ctx.build_indexes()

        # bind the tool registry (real callables)
        self.tools = {
            "perceive_advisor":   self._tool_perceive_advisor,
            "list_recommendations": self._tool_list_recommendations,
            "get_explanation":    self._tool_get_explanation,
            "check_pitch_history": self._tool_check_pitch_history,
            "generate_pitch":     self._tool_generate_pitch,
            "push_to_salesforce": self._tool_push_to_salesforce,
            "schedule_followup":  self._tool_schedule_followup,
            "escalate_to_human":  self._tool_escalate_to_human,
        }

        self.decisions: List[Dict] = []
        self.generated_pitches: List[Dict] = []
        self.followups: List[Dict] = []
        self.escalations: List[Dict] = []

        if not use_mock:
            self._init_llm()

    def _init_llm(self):
        try:
            import anthropic
            key = os.getenv("ANTHROPIC_API_KEY")
            if not key:
                self.use_mock = True
                return
            self._client = anthropic.Anthropic(api_key=key)
        except Exception:
            self.use_mock = True

    # ═════════════════════════════════════════════════════════════════════════
    #  TOOLS  (each returns a JSON-serialisable observation)
    # ═════════════════════════════════════════════════════════════════════════
    def _tool_perceive_advisor(self, advisor_id: str) -> Dict:
        adv = self.ctx._adv_index.get(advisor_id, {})
        return {
            "advisor_id": advisor_id,
            "name": adv.get("advisor_name"),
            "firm": adv.get("firm"),
            "specialization": adv.get("primary_specialization"),
            "aum_managed": float(adv.get("aum_managed", 0)),
            "engagement_score": float(adv.get("engagement_score", 0)),
            "risk_preference": adv.get("preferred_risk_profile"),
            "last_login_days_ago": int(adv.get("last_login_days_ago", 99)),
            "preferred_channel": adv.get("preferred_contact", "Email"),
        }

    def _tool_list_recommendations(self, advisor_id: str, k: int = 3) -> List[Dict]:
        recs = self.ctx.recommendations
        sub = recs[recs["advisor_id"] == advisor_id].sort_values(
            "recommendation_rank"
        ).head(k)
        out = []
        for _, r in sub.iterrows():
            out.append({
                "product_id": r["product_id"],
                "product_name": r.get("product_name"),
                "category": r.get("category"),
                "propensity_score": float(r.get("propensity_score", 0)),
                "adjusted_score": float(r.get("adjusted_score", 0)),
                "risk_rating": int(r.get("risk_rating", 3)),
                "rank": int(r.get("recommendation_rank", 99)),
            })
        return out

    def _tool_get_explanation(self, advisor_id: str, product_id: str) -> Dict:
        exp = self.ctx.explanations_by_pair.get((advisor_id, product_id))
        if not exp:
            return {"top_drivers": []}
        return {"top_drivers": exp.get("top_drivers", [])[:4]}

    def _tool_check_pitch_history(self, advisor_id: str) -> Dict:
        hist = self.ctx._history_by_advisor.get(advisor_id)
        if hist is None or hist.empty:
            return {"total_pitches": 0, "days_since_last": 999, "ever_sold": False,
                    "recent_outcome": None, "sold_product_ids": []}
        hist = hist.copy()
        hist["pitch_date"] = pd.to_datetime(hist["pitch_date"], errors="coerce")
        last_date = hist["pitch_date"].max()
        days_since = (datetime.now() - last_date).days if pd.notnull(last_date) else 999
        last_row = hist.sort_values("pitch_date").iloc[-1]
        return {
            "total_pitches": int(len(hist)),
            "days_since_last": int(days_since),
            "ever_sold": bool(hist["sold"].sum() > 0),
            "recent_outcome": str(last_row.get("outcome")),
            "sold_product_ids": hist[hist["sold"] == 1]["product_id"].unique().tolist(),
        }

    def _tool_generate_pitch(self, advisor_id: str, product_id: str,
                             template_hint: Optional[str], previous_outcome: Optional[str]) -> Dict:
        adv = pd.Series(self.ctx._adv_index.get(advisor_id, {}))
        adv["advisor_id"] = advisor_id
        prod = pd.Series(self.ctx._prod_index.get(product_id, {}))
        prod["product_id"] = product_id
        exp = self.ctx.explanations_by_pair.get((advisor_id, product_id), {"top_drivers": []})
        score = float(self.ctx.recommendations[
            (self.ctx.recommendations["advisor_id"] == advisor_id)
            & (self.ctx.recommendations["product_id"] == product_id)
        ]["adjusted_score"].iloc[0]) if len(self.ctx.recommendations[
            (self.ctx.recommendations["advisor_id"] == advisor_id)
            & (self.ctx.recommendations["product_id"] == product_id)
        ]) else 0.5

        pitch = self.ctx.pitcher.generate_pitch(
            adv, prod, exp, score, previous_outcome=previous_outcome
        )
        self.generated_pitches.append(pitch)
        return {"pitch_id": pitch["pitch_id"], "subject": pitch["subject_line"],
                "template_used": pitch["template_used"]}

    def _tool_push_to_salesforce(self, pitch_id: str) -> Dict:
        pitch = next((p for p in self.generated_pitches if p["pitch_id"] == pitch_id), None)
        if not pitch:
            return {"success": False, "reason": "pitch not found"}
        res = self.ctx.salesforce.push_pitch(pitch)
        return {"success": res.get("success", True), "sf_id": res.get("id")}

    def _tool_schedule_followup(self, advisor_id: str, product_id: str,
                                days: int, reason: str) -> Dict:
        entry = {
            "advisor_id": advisor_id, "product_id": product_id,
            "follow_up_on": (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d"),
            "reason": reason,
        }
        self.followups.append(entry)
        return entry

    def _tool_escalate_to_human(self, advisor_id: str, reason: str) -> Dict:
        entry = {"advisor_id": advisor_id, "reason": reason,
                 "raised_at": datetime.utcnow().isoformat()}
        self.escalations.append(entry)
        return entry

    # ═════════════════════════════════════════════════════════════════════════
    #  AGENT LOOP  (per advisor)
    # ═════════════════════════════════════════════════════════════════════════
    def run_for_advisor(self, advisor_id: str) -> Dict:
        if self.use_mock:
            return self._run_policy_agent(advisor_id)
        return self._run_llm_agent(advisor_id)

    # ── Policy-driven agent (deterministic reasoner, real tool use) ──────────
    def _run_policy_agent(self, advisor_id: str) -> Dict:
        steps: List[Dict] = []
        tools_called: List[str] = []

        def call(tool_name: str, **kwargs):
            tools_called.append(tool_name)
            result = self.tools[tool_name](**kwargs)
            steps.append({"phase": "ACT", "tool": tool_name,
                          "args": {k: v for k, v in kwargs.items() if k != "previous_outcome"},
                          "result": _truncate(result)})
            return result

        # 1 ── PERCEIVE
        ctx = self.tools["perceive_advisor"](advisor_id=advisor_id)
        steps.append({"phase": "PERCEIVE",
                      "observation": f"{ctx['name']} ({ctx['specialization']}) at {ctx['firm']}; "
                                     f"AUM {_money(ctx['aum_managed'])}; "
                                     f"engagement {ctx['engagement_score']:.0f}/100; "
                                     f"risk pref {ctx['risk_preference']}.",
                      "data": ctx})
        tools_called.append("perceive_advisor")

        recs = call("list_recommendations", advisor_id=advisor_id, k=3)
        history = call("check_pitch_history", advisor_id=advisor_id)

        if not recs:
            steps.append({"phase": "DECIDE", "action": "DEFER",
                          "rationale": "No qualifying product recommendation for this advisor."})
            return self._finalise(advisor_id, ctx, "DEFER", None, steps, tools_called)

        top = recs[0]
        # skip products the advisor already sold (avoid re-pitching held positions)
        for r in recs:
            if r["product_id"] not in history["sold_product_ids"]:
                top = r
                break

        # 2 ── REASON
        thoughts = []
        thoughts.append(f"Top opportunity is {top['product_name']} "
                        f"(adjusted score {top['adjusted_score']:.2f}, risk {top['risk_rating']}/5).")
        risk_conflict = (ctx["risk_preference"] in ("Conservative", "Moderate-Conservative")
                         and top["risk_rating"] >= ESCALATE_RISK_TIER)
        if history["total_pitches"] >= FATIGUE_PITCH_COUNT:
            thoughts.append(f"Advisor has {history['total_pitches']} prior pitches — fatigue risk.")
        if history["recent_outcome"] in ("Interested - Follow-up", "Under Review"):
            thoughts.append(f"Last interaction was '{history['recent_outcome']}' — warm lead.")
        steps.append({"phase": "REASON", "thought": " ".join(thoughts),
                      "considered": [r["product_name"] for r in recs]})

        # 3 ── DECIDE  (autonomous branching)
        if risk_conflict:
            action, template, prev = "ESCALATE", None, None
            rationale = (f"Risk mismatch: {top['risk_rating']}/5 product vs "
                         f"{ctx['risk_preference']} advisor — route to human for suitability sign-off.")
        elif top["adjusted_score"] < ACTION_FLOOR:
            action, template, prev = "DEFER", None, None
            rationale = (f"Adjusted score {top['adjusted_score']:.2f} below action floor "
                         f"{ACTION_FLOOR:.2f}; defer to next cycle to protect advisor goodwill.")
        elif history["recent_outcome"] in ("Interested - Follow-up", "Under Review") \
                and history["days_since_last"] <= RECENT_PITCH_DAYS:
            action, template, prev = "FOLLOW_UP", "follow_up", history["recent_outcome"]
            rationale = ("Warm lead pitched recently — send a concise follow-up with one new "
                         "data point rather than a fresh cold pitch.")
        elif top["adjusted_score"] >= HIGH_CONVICTION:
            action, template, prev = "PITCH", "high_conviction", None
            rationale = (f"High conviction ({top['adjusted_score']:.2f} ≥ {HIGH_CONVICTION}); "
                         "lead boldly with the strongest SHAP signal.")
        else:
            action, template, prev = "PITCH", "standard", None
            rationale = "Solid opportunity — send a standard SHAP-grounded pitch."

        steps.append({"phase": "DECIDE", "action": action,
                      "product_id": top["product_id"], "product_name": top["product_name"],
                      "template": template, "rationale": rationale})

        # 4 ── ACT  (execute the decision via tools)
        if action in ("PITCH", "FOLLOW_UP"):
            self.tools["get_explanation"](advisor_id=advisor_id, product_id=top["product_id"])
            tools_called.append("get_explanation")
            pitch_res = call("generate_pitch", advisor_id=advisor_id,
                             product_id=top["product_id"], template_hint=template,
                             previous_outcome=prev)
            call("push_to_salesforce", pitch_id=pitch_res["pitch_id"])
            if action == "FOLLOW_UP" or ctx["engagement_score"] < 40:
                call("schedule_followup", advisor_id=advisor_id, product_id=top["product_id"],
                     days=7, reason="Low engagement / warm lead — proactive nudge.")
        elif action == "ESCALATE":
            call("escalate_to_human", advisor_id=advisor_id, reason=rationale)
        # DEFER → no tool action

        # 5 ── REFLECT
        reflect = self._reflect(action, top, ctx)
        steps.append({"phase": "REFLECT", **reflect})

        return self._finalise(advisor_id, ctx, action, top, steps, tools_called)

    def _reflect(self, action: str, top: Optional[Dict], ctx: Dict) -> Dict:
        if action == "DEFER":
            return {"outcome": "No outreach this cycle.",
                    "next_action": "Re-score next cycle; watch for engagement uptick."}
        if action == "ESCALATE":
            return {"outcome": "Suitability review requested from human advisor-desk.",
                    "next_action": "Hold outreach until compliance clears the pairing."}
        return {"outcome": f"Pitch dispatched for {top['product_name']}.",
                "next_action": "Capture feedback; if thumbs-down, re-template once then escalate."}

    def _finalise(self, advisor_id, ctx, action, top, steps, tools_called) -> Dict:
        decision = {
            "advisor_id": advisor_id,
            "advisor_name": ctx.get("name"),
            "firm": ctx.get("firm"),
            "final_action": action,
            "chosen_product": top["product_name"] if top else None,
            "chosen_product_id": top["product_id"] if top else None,
            "decision_score": round(top["adjusted_score"], 4) if top else None,
            "tools_called": tools_called,
            "n_tool_calls": len(tools_called),
            "steps": steps,
            "reasoner": "policy" if self.use_mock else "llm",
            "decided_at": datetime.utcnow().isoformat(),
        }
        self.decisions.append(decision)
        return decision

    # ── LLM-driven agent (real Claude tool-calling loop) ─────────────────────
    def _run_llm_agent(self, advisor_id: str) -> Dict:
        """Genuine tool-use loop. Falls back to policy agent if the SDK errors."""
        try:
            tool_schemas = self._tool_schemas()
            messages = [{
                "role": "user",
                "content": (
                    f"You are an autonomous B2B sales agent for ChampInvestors. "
                    f"Decide and execute the best next action for advisor {advisor_id}. "
                    f"Use the tools to perceive context, review recommendations and pitch "
                    f"history, then either generate+push a pitch, schedule a follow-up, "
                    f"or escalate. Think step by step and call tools; finish with a one-line "
                    f"summary of your decision."
                ),
            }]
            steps, tools_called = [], []
            for _ in range(8):  # bounded agent loop
                resp = self._client.messages.create(
                    model=self.model, max_tokens=1024,
                    tools=tool_schemas, messages=messages,
                )
                if resp.stop_reason != "tool_use":
                    steps.append({"phase": "REFLECT", "outcome": _first_text(resp)})
                    break
                messages.append({"role": "assistant", "content": resp.content})
                tool_results = []
                for block in resp.content:
                    if block.type == "tool_use":
                        tools_called.append(block.name)
                        result = self.tools[block.name](**block.input)
                        steps.append({"phase": "ACT", "tool": block.name,
                                      "args": block.input, "result": _truncate(result)})
                        tool_results.append({"type": "tool_result", "tool_use_id": block.id,
                                             "content": json.dumps(result, default=str)})
                messages.append({"role": "user", "content": tool_results})

            ctx = self.tools["perceive_advisor"](advisor_id=advisor_id)
            action = "PITCH" if "generate_pitch" in tools_called else (
                "ESCALATE" if "escalate_to_human" in tools_called else "DEFER")
            return self._finalise(advisor_id, ctx, action, None, steps, tools_called)
        except Exception:
            self.use_mock = True
            return self._run_policy_agent(advisor_id)

    def _tool_schemas(self) -> List[Dict]:
        return [
            {"name": "perceive_advisor", "description": "Get advisor profile + context.",
             "input_schema": {"type": "object", "properties": {"advisor_id": {"type": "string"}},
                              "required": ["advisor_id"]}},
            {"name": "list_recommendations", "description": "Top product recommendations for an advisor.",
             "input_schema": {"type": "object", "properties": {"advisor_id": {"type": "string"},
                              "k": {"type": "integer"}}, "required": ["advisor_id"]}},
            {"name": "get_explanation", "description": "SHAP drivers for an advisor-product pair.",
             "input_schema": {"type": "object", "properties": {"advisor_id": {"type": "string"},
                              "product_id": {"type": "string"}}, "required": ["advisor_id", "product_id"]}},
            {"name": "check_pitch_history", "description": "Past pitch history + fatigue signals.",
             "input_schema": {"type": "object", "properties": {"advisor_id": {"type": "string"}},
                              "required": ["advisor_id"]}},
            {"name": "generate_pitch", "description": "Generate a personalised pitch.",
             "input_schema": {"type": "object", "properties": {"advisor_id": {"type": "string"},
                              "product_id": {"type": "string"},
                              "template_hint": {"type": "string"},
                              "previous_outcome": {"type": "string"}},
                              "required": ["advisor_id", "product_id"]}},
            {"name": "push_to_salesforce", "description": "Push a generated pitch to Salesforce.",
             "input_schema": {"type": "object", "properties": {"pitch_id": {"type": "string"}},
                              "required": ["pitch_id"]}},
            {"name": "schedule_followup", "description": "Schedule a future follow-up.",
             "input_schema": {"type": "object", "properties": {"advisor_id": {"type": "string"},
                              "product_id": {"type": "string"}, "days": {"type": "integer"},
                              "reason": {"type": "string"}},
                              "required": ["advisor_id", "product_id", "days", "reason"]}},
            {"name": "escalate_to_human", "description": "Escalate to a human for sign-off.",
             "input_schema": {"type": "object", "properties": {"advisor_id": {"type": "string"},
                              "reason": {"type": "string"}}, "required": ["advisor_id", "reason"]}},
        ]

    # ═════════════════════════════════════════════════════════════════════════
    #  BATCH RUN
    # ═════════════════════════════════════════════════════════════════════════
    def run_batch(self, advisor_ids: Optional[List[str]] = None,
                  limit: Optional[int] = None) -> List[Dict]:
        if advisor_ids is None:
            advisor_ids = self.ctx.recommendations["advisor_id"].unique().tolist()
        if limit:
            advisor_ids = advisor_ids[:limit]
        for aid in advisor_ids:
            self.run_for_advisor(aid)
        return self.decisions

    def summary(self) -> Dict:
        actions = pd.Series([d["final_action"] for d in self.decisions])
        action_counts = actions.value_counts().to_dict()
        total_tool_calls = sum(d["n_tool_calls"] for d in self.decisions)
        return {
            "advisors_processed": len(self.decisions),
            "reasoner": "llm" if not self.use_mock else "policy",
            "action_breakdown": {k: int(v) for k, v in action_counts.items()},
            "pitches_generated": len(self.generated_pitches),
            "followups_scheduled": len(self.followups),
            "escalations": len(self.escalations),
            "total_tool_calls": int(total_tool_calls),
            "avg_tool_calls_per_advisor": round(total_tool_calls / max(len(self.decisions), 1), 2),
            "autonomy_note": ("Each advisor was handled by an autonomous perceive→reason→"
                              "decide→act→reflect loop with real tool use — no hard-coded "
                              "one-size pitch path."),
        }

    def save(self, output_dir: str) -> Dict[str, str]:
        os.makedirs(output_dir, exist_ok=True)
        paths = {}
        p = os.path.join(output_dir, "agent_decisions.json")
        with open(p, "w") as f:
            json.dump({"summary": self.summary(),
                       "decisions": self.decisions[:200],   # cap file size
                       "followups": self.followups,
                       "escalations": self.escalations}, f, indent=2, default=str)
        paths["agent_decisions"] = p
        return paths


# ─────────────────────────────────────────────────────────────────────────────
#  helpers
# ─────────────────────────────────────────────────────────────────────────────
def _money(v: float) -> str:
    if v >= 1e9:
        return f"${v/1e9:.1f}B"
    if v >= 1e6:
        return f"${v/1e6:.0f}M"
    return f"${v:,.0f}"


def _truncate(obj: Any, n: int = 240) -> Any:
    s = json.dumps(obj, default=str)
    if len(s) <= n:
        return obj
    return s[:n] + "…"


def _first_text(resp) -> str:
    for block in resp.content:
        if getattr(block, "type", None) == "text":
            return block.text.strip()
    return ""
