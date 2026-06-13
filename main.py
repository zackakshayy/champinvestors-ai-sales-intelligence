"""
ChampInvestors LLP — AI-Powered Sales Intelligence Loop
Full 5-Layer Pipeline Orchestrator

Run:  python main.py
"""

import os
import sys
import json
import warnings
from datetime import datetime

warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(__file__))

from src.utils import (
    setup_logger, print_banner, print_section,
    print_success, print_warning, print_info,
    ensure_dirs, save_json,
)
from src.layer1_foundations import ConfigManager, DataGovernancePolicy
from src.layer2_data import SyntheticDataGenerator, DataNormalizer, DataQualityMonitor
from src.layer3_models import (
    FeatureEngineer, PropensityModel,
    ProductRecommendationModel, ModelInterpretability, ModelMetricsReporter,
)
from src.layer4_agent import PitchGenerator, SalesforceClient, FeedbackHandler, SalesAgent, AgentContext
from src.layer5_improvement import PilotRunner, FeedbackLoopAnalyzer, ModelRetrainer

from loguru import logger
from rich.table import Table
from rich.console import Console

console = Console()


def run_pipeline():
    start_time = datetime.now()

    # ─────────────────────────────────────────────────────────
    #  LAYER 1 — FOUNDATIONS & ARCHITECTURE
    # ─────────────────────────────────────────────────────────
    print_banner(
        "ChampInvestors LLP — AI Sales Intelligence Loop",
        "Continuous Iteration for Financial Advisor Engagement | POC v1.0",
    )

    print_section("LAYER 1 — FOUNDATIONS & ARCHITECTURE")
    cfg = ConfigManager("config.yaml")
    cfg.validate()
    print_success(f"Config loaded: {cfg.get('project.name')}")

    governance = DataGovernancePolicy()
    governance.validate_purpose("sales_pitch_generation")
    governance.validate_purpose("model_training")
    print_success("Data governance policy validated — all purposes approved")

    paths_cfg = cfg.get_section("paths")
    ensure_dirs([
        paths_cfg["raw_data"], paths_cfg["processed_data"],
        paths_cfg["models"], paths_cfg["pitches"],
        paths_cfg["reports"], paths_cfg["feedback"],
    ])
    print_success("Directory structure verified")

    setup_logger(log_file=cfg.get("logging.file"), level=cfg.get("logging.level", "INFO"))

    # ─────────────────────────────────────────────────────────
    #  LAYER 2 — MULTI-SOURCE DATA ACQUISITION
    # ─────────────────────────────────────────────────────────
    print_section("LAYER 2 — MULTI-SOURCE DATA ACQUISITION")

    print_info("Generating synthetic advisor, product, and customer data...")
    generator = SyntheticDataGenerator(cfg.get_section("data"), seed=cfg.get("data.seed", 42))
    data_paths = generator.generate_all(paths_cfg["raw_data"])
    summary = generator.summary()

    t = Table(title="Synthetic Data Summary", show_header=True, header_style="bold cyan")
    t.add_column("Dataset", style="cyan")
    t.add_column("Records", justify="right", style="green")
    for k, v in summary.items():
        if isinstance(v, int) and "value" not in k:
            t.add_row(k.replace("_", " ").title(), f"{v:,}")
    console.print(t)
    print_success(f"Conversion rate in synthetic history: {summary['overall_conversion_rate']:.1f}%")

    print_info("Running data quality checks...")
    qm = DataQualityMonitor()
    adv_checks = qm.run_advisor_checks(generator.advisors_df)
    prod_checks = qm.run_product_checks(generator.products_df)
    hist_checks = qm.run_sales_history_checks(
        generator.sales_history_df, generator.advisors_df, generator.products_df
    )
    adv_report = qm.report(adv_checks)
    prod_report = qm.report(prod_checks)
    hist_report = qm.report(hist_checks)

    for name, rpt in [("Advisors", adv_report), ("Products", prod_report), ("Sales History", hist_report)]:
        status_style = "green" if rpt["status"] == "PASS" else "red"
        console.print(
            f"  [{status_style}]{rpt['status']}[/{status_style}] {name}: "
            f"{rpt['passed']}/{rpt['total_checks']} checks passed, "
            f"{rpt['warnings']} warnings"
        )

    print_info("Normalising and building unified schema...")
    normalizer = DataNormalizer()
    advisors_norm = normalizer.normalize_advisors(generator.advisors_df)
    products_norm = normalizer.normalize_products(generator.products_df)
    cross_df = normalizer.build_interaction_features(
        advisors_norm, products_norm, generator.sales_history_df
    )
    normalizer.save(advisors_norm, paths_cfg["processed_data"], "advisors_normalised")
    normalizer.save(products_norm, paths_cfg["processed_data"], "products_normalised")
    normalizer.save(cross_df, paths_cfg["processed_data"], "cross_features")
    print_success(f"Cross-feature matrix: {len(cross_df):,} advisor-product pairs")

    # ─────────────────────────────────────────────────────────
    #  LAYER 3 — CORE ML MODELS & INTERPRETABILITY
    # ─────────────────────────────────────────────────────────
    print_section("LAYER 3 — CORE ML MODELS & INTERPRETABILITY")

    print_info("Engineering features...")
    fe = FeatureEngineer()
    X, y = fe.build(cross_df)
    print_success(f"Feature matrix: {X.shape[0]:,} rows × {X.shape[1]} features")

    retrainer = ModelRetrainer()
    X_train, X_val, X_test, y_train, y_val, y_test = retrainer.get_train_val_test_split(X, y)

    print_info("Training propensity-to-sell model (XGBoost)...")
    propensity = PropensityModel(cfg.get_section("model")["propensity"])
    propensity.build()
    train_metrics = propensity.train(X_train, y_train, X_val, y_val)
    print_success(f"Model trained — Val ROC-AUC: {train_metrics['roc_auc']:.4f} | Threshold: {train_metrics['optimal_threshold']:.2f}")

    print_info("Running 5-fold cross-validation...")
    cv_metrics = propensity.cross_validate(X_train, y_train, n_folds=5)
    print_success(f"CV ROC-AUC: {cv_metrics['cv_roc_auc_mean']:.4f} ± {cv_metrics['cv_roc_auc_std']:.4f}")

    print_info("Computing test-set metrics...")
    reporter = ModelMetricsReporter("PropensityModel")
    y_proba_test = propensity.predict_proba(X_test)
    y_pred_test = propensity.predict(X_test)
    metrics_report = reporter.compute_full_report(y_test, y_proba_test, y_pred_test, "test", cv_metrics)
    reporter.print_report(metrics_report)
    score_dist = reporter.score_distribution(y_proba_test)
    print_info(f"Score dist — P50: {score_dist['p50']:.3f} | P90: {score_dist['p90']:.3f} | High confidence (>70%): {score_dist['high_confidence_pct']:.1f}%")

    print_info("Scoring all advisor-product pairs...")
    scored_pairs = propensity.score_all_pairs(cross_df, X)
    print_success(f"Scored {len(scored_pairs):,} pairs — High/Very High tier: {(scored_pairs['propensity_tier'].isin(['High','Very High'])).sum():,}")

    print_info("Generating product recommendations...")
    rec_model = ProductRecommendationModel(cfg.get_section("model")["recommendation"])
    recommendations = rec_model.recommend(
        scored_pairs, generator.advisors_df, generator.products_df, generator.customers_df
    )
    normalizer.save(recommendations, paths_cfg["processed_data"], "recommendations")
    print_success(f"Generated {len(recommendations):,} recommendations across {recommendations['advisor_id'].nunique():,} advisors")

    print_info("Computing SHAP explanations for top pairs...")
    interp = ModelInterpretability(
        propensity.model, fe.get_feature_names(),
        sample_size=cfg.get("model.interpretability.shap_sample_size", 200),
    )
    interp.fit_explainer(X_train)
    global_importance = interp.global_feature_importance(X_val)

    imp_table = Table(title="Top 10 SHAP Feature Importances", show_header=True)
    imp_table.add_column("Rank", style="dim", width=4)
    imp_table.add_column("Feature", style="cyan")
    imp_table.add_column("Mean |SHAP|", justify="right", style="green")
    for _, row in global_importance.head(10).iterrows():
        imp_table.add_row(str(int(row["rank"])), row["display_name"], f"{row['mean_abs_shap']:.4f}")
    console.print(imp_table)

    explanations = interp.batch_explain(cross_df, X, scored_pairs, top_n_pairs=100)
    print_success(f"Generated {len(explanations)} individual SHAP explanations")

    model_paths = propensity.save(paths_cfg["models"])
    reporter.save_report(metrics_report, paths_cfg["reports"])
    interp.save_global_importance(global_importance, os.path.join(paths_cfg["reports"], "shap_importance.csv"))

    # ─────────────────────────────────────────────────────────
    #  LAYER 4 — AI AGENT & SALESFORCE INTEGRATION
    # ─────────────────────────────────────────────────────────
    print_section("LAYER 4 — AGENTIC AI & SALESFORCE INTEGRATION")

    print_info("Initialising pitch generation engine + Salesforce client...")
    pitcher = PitchGenerator(cfg.get_section("llm"))
    sf = SalesforceClient(cfg.get_section("salesforce"))

    # Build the explanation lookup the agent's tools will read
    explanations_by_pair = {(e["advisor_id"], e["product_id"]): e for e in explanations}

    print_info("Dispatching autonomous Sales Agent (perceive → reason → decide → act → reflect)...")
    agent_ctx = AgentContext(
        advisors=generator.advisors_df,
        products=generator.products_df,
        recommendations=recommendations,
        scored_pairs=scored_pairs,
        explanations_by_pair=explanations_by_pair,
        sales_history=generator.sales_history_df,
        pitcher=pitcher,
        salesforce=sf,
    )
    agent = SalesAgent(
        agent_ctx,
        use_mock=cfg.get("llm.use_mock", True),
        model=cfg.get("llm.model", "claude-sonnet-4-6"),
    )
    agent.run_batch()
    agent_summary = agent.summary()
    agent.save(paths_cfg["reports"])

    a_table = Table(title="Autonomous Agent — Decision Breakdown", show_header=True)
    a_table.add_column("Action", style="cyan")
    a_table.add_column("Count", justify="right", style="green")
    for act, cnt in agent_summary["action_breakdown"].items():
        a_table.add_row(act, str(cnt))
    console.print(a_table)
    print_success(
        f"Agent reasoner: {agent_summary['reasoner']} | "
        f"{agent_summary['total_tool_calls']:,} tool calls "
        f"({agent_summary['avg_tool_calls_per_advisor']}/advisor) | "
        f"{agent_summary['escalations']} escalations, {agent_summary['followups_scheduled']} follow-ups"
    )

    # Pitches the agent autonomously chose to generate
    pitches = agent.generated_pitches
    pitch_path = pitcher.save_pitches(pitches, paths_cfg["pitches"])
    print_success(f"Agent generated {len(pitches)} personalised pitches → {pitch_path}")

    if agent.decisions:
        sample_dec = next((d for d in agent.decisions if d["final_action"] in ("PITCH", "FOLLOW_UP")), agent.decisions[0])
        console.print(f"\n[bold yellow]  Sample Agent Decision Trace — {sample_dec['advisor_name']}:[/bold yellow]")
        for st in sample_dec["steps"]:
            ph = st.get("phase")
            if ph == "PERCEIVE":
                console.print(f"  [cyan]PERCEIVE[/cyan] {st['observation']}")
            elif ph == "REASON":
                console.print(f"  [magenta]REASON[/magenta]   {st['thought']}")
            elif ph == "DECIDE":
                console.print(f"  [bold green]DECIDE[/bold green]   {st['action']} → {st.get('product_name','-')} :: {st['rationale']}")
            elif ph == "ACT":
                console.print(f"  [yellow]ACT[/yellow]      tool={st['tool']}")
            elif ph == "REFLECT":
                console.print(f"  [blue]REFLECT[/blue]  {st.get('outcome','')} → {st.get('next_action','')}")

    sf_result = {"pushed": sum(1 for d in agent.decisions if "push_to_salesforce" in d["tools_called"]),
                 "failed": 0}
    print_success(f"Salesforce: {sf_result['pushed']} leads created by agent, {sf_result['failed']} failed")

    print_info("Simulating advisor feedback capture...")
    feedback_handler = FeedbackHandler(
        capture_rate=cfg.get("pilot.feedback_capture_rate", 0.85)
    )
    feedback_handler.simulate_feedback_for_pitches(pitches)
    fb_summary = feedback_handler.aggregate_feedback()
    print_success(
        f"Feedback captured: {fb_summary.get('total_feedback', 0)} responses | "
        f"Thumbs-up: {fb_summary.get('thumbs_up_rate', 0):.1%} | "
        f"Avg score: {fb_summary.get('avg_score', 0):.1f}/5"
    )

    # ─────────────────────────────────────────────────────────
    #  LAYER 5 — PILOT, FEEDBACK & CONTINUOUS IMPROVEMENT
    # ─────────────────────────────────────────────────────────
    print_section("LAYER 5 — PILOT DEPLOYMENT & CONTINUOUS IMPROVEMENT LOOP")

    print_info(f"Running {cfg.get('pilot.sales_reps_count', 10)}-rep pilot simulation ({cfg.get('pilot.simulation_days', 30)} days)...")
    pilot = PilotRunner(cfg.get_section("pilot"))
    activity_df = pilot.run_simulation(pitches, feedback_handler)
    pilot_summary = pilot.pilot_summary(activity_df)

    p_table = Table(title="Pilot Simulation Results", show_header=True)
    p_table.add_column("Metric", style="cyan")
    p_table.add_column("Value", justify="right", style="green")
    p_table.add_row("Pitches Sent", f"{pilot_summary.get('pitches_sent', 0):,}")
    p_table.add_row("Total Conversions", f"{pilot_summary.get('total_conversions', 0):,}")
    p_table.add_row("AI Pitch Conversion Rate", f"{pilot_summary.get('ai_pitch_conversion_rate', 0):.1%}")
    p_table.add_row("Overall Conversion Rate", f"{pilot_summary.get('overall_conversion_rate', 0):.1%}")
    p_table.add_row("Avg Propensity (Converts)", f"{pilot_summary.get('avg_propensity_of_converts', 0):.3f}")
    if pilot_summary.get("top_rep"):
        p_table.add_row("Top Rep", str(pilot_summary["top_rep"].get("rep_name", "")))
    console.print(p_table)

    print_info("Running feedback loop analysis...")
    fb_df = feedback_handler.to_dataframe()
    feedback_handler.save(paths_cfg["feedback"])
    activity_df.to_csv(os.path.join(paths_cfg["reports"], "pilot_activity.csv"), index=False)

    analyzer = FeedbackLoopAnalyzer()
    retrain_signals = analyzer.identify_retraining_signals(fb_df, scored_pairs)
    shap_quality = analyzer.shap_quality_analysis(fb_df, explanations)
    prompt_suggestions = analyzer.prompt_improvement_suggestions(fb_df)

    cycle_report = analyzer.cycle_report(
        cycle=1,
        pilot_summary=pilot_summary,
        feedback_summary=fb_summary,
        retraining_signals=retrain_signals,
        suggestions=prompt_suggestions,
    )
    save_json(cycle_report, os.path.join(paths_cfg["reports"], "cycle_1_report.json"))

    action = cycle_report["recommended_action"]
    style = "red" if action == "RETRAIN_MODEL" else "green"
    console.print(f"\n  [bold {style}]Recommended Action: {action}[/bold {style}]")

    if retrain_signals.get("needs_retraining"):
        for trigger in retrain_signals.get("triggers", []):
            print_warning(f"Retrain trigger: {trigger}")
    else:
        print_success("Model health: STABLE — no retraining required this cycle")

    console.print("\n  [bold yellow]Prompt Improvement Suggestions:[/bold yellow]")
    for s in prompt_suggestions:
        print_info(s)

    # ─────────────────────────────────────────────────────────
    #  PIPELINE COMPLETE
    # ─────────────────────────────────────────────────────────
    elapsed = (datetime.now() - start_time).total_seconds()
    print_section("PIPELINE COMPLETE")
    print_success(f"Total runtime: {elapsed:.1f}s")
    print_success(f"Advisors scored: {generator.advisors_df['advisor_id'].nunique():,}")
    print_success(f"Pitches generated: {len(pitches)}")
    print_success(f"Salesforce records: {sf_result['pushed']}")
    print_success(f"Model ROC-AUC: {metrics_report['roc_auc']:.4f}")
    print_success(f"Cycle 1 report: {paths_cfg['reports']}/cycle_1_report.json")

    console.print("\n[dim]  Output files:[/dim]")
    console.print(f"  [dim]Raw data     → {paths_cfg['raw_data']}[/dim]")
    console.print(f"  [dim]Processed    → {paths_cfg['processed_data']}[/dim]")
    console.print(f"  [dim]Models       → {paths_cfg['models']}[/dim]")
    console.print(f"  [dim]Pitches      → {paths_cfg['pitches']}[/dim]")
    console.print(f"  [dim]Reports      → {paths_cfg['reports']}[/dim]")
    console.print(f"  [dim]Feedback     → {paths_cfg['feedback']}[/dim]")
    console.print("")

    return {
        "status": "success",
        "elapsed_seconds": elapsed,
        "pitches_generated": len(pitches),
        "model_roc_auc": metrics_report["roc_auc"],
        "pilot_conversion_rate": pilot_summary.get("ai_pitch_conversion_rate", 0),
    }


if __name__ == "__main__":
    result = run_pipeline()
    sys.exit(0 if result["status"] == "success" else 1)
