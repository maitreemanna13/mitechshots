"""Runs every course lab and checks its output against the recorded expected output.

The course chapters display the recorded output files (tools/course_code/<lab>/expected/<script>.out),
so a chapter can only show output that this runner actually produced.

    python tools/test_course_code.py            run everything, compare with the recorded output
    python tools/test_course_code.py --update   run everything and re-record the output

PySpark labs need PySpark and Java; they are skipped (and reported as skipped) where those are missing,
for example in the daily GitHub build, which never runs this file.
"""
import importlib.util
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.join(HERE, 'course_code')

# lab folder -> [(command, output name, needs pyspark)]
LABS = {
    'spark_skew': [(['profile_keys.py'], 'profile_keys', True), (['fix_skew.py'], 'fix_skew', True)],
    'togaf_gap': [(['gap_analysis.py'], 'gap_analysis', False), (['-m', 'unittest', 'test_gap.py'], None, False)],
    'sql_analytics': [(['run_queries.py'], 'run_queries', False), (['-m', 'unittest', 'test_queries.py'], None, False)],
    'sql_joins': [(['run_queries.py'], 'run_queries', False), (['-m', 'unittest', 'test_queries.py'], None, False)],
    'sql_plans': [(['plan_lab.py'], 'plan_lab', False), (['-m', 'unittest', 'test_plans.py'], None, False)],
    'data_layout': [(['layout_lab.py'], 'layout_lab', False), (['-m', 'unittest', 'test_layout.py'], None, False)],
    'model_levels': [(['model_lab.py'], 'model_lab', False), (['-m', 'unittest', 'test_model.py'], None, False)],
    'dim_model': [(['star_lab.py'], 'star_lab', False), (['-m', 'unittest', 'test_star.py'], None, False)],
    'fact_types': [(['fact_types_lab.py'], 'fact_types_lab', False), (['-m', 'unittest', 'test_fact_types.py'], None, False)],
    'conformed_dims': [(['conformed_lab.py'], 'conformed_lab', False), (['-m', 'unittest', 'test_conformed.py'], None, False)],
    'scd': [(['scd_lab.py'], 'scd_lab', False), (['-m', 'unittest', 'test_scd.py'], None, False)],
    'data_vault': [(['dv_lab.py'], 'dv_lab', False), (['-m', 'unittest', 'test_dv.py'], None, False)],
    'temporal': [(['temporal_lab.py'], 'temporal_lab', False), (['-m', 'unittest', 'test_temporal.py'], None, False)],
    'mdm': [(['mdm_lab.py'], 'mdm_lab', False), (['-m', 'unittest', 'test_mdm.py'], None, False)],
    'bank_case': [(['bank_model.py'], 'bank_model', False), (['-m', 'unittest', 'test_bank_model.py'], None, False)],
    'spark_exec': [(['exec_lab.py'], 'exec_lab', True), (['-m', 'unittest', 'test_exec.py'], None, True)],
    'spark_plans': [(['plans_lab.py'], 'plans_lab', True), (['-m', 'unittest', 'test_plans_lab.py'], None, True)],
    'spark_shuffle': [(['shuffle_lab.py'], 'shuffle_lab', True), (['-m', 'unittest', 'test_shuffle_lab.py'], None, True)],
    'spark_joins': [(['joins_lab.py'], 'joins_lab', True), (['-m', 'unittest', 'test_joins_lab.py'], None, True)],
    'spark_aqe': [(['aqe_lab.py'], 'aqe_lab', True), (['-m', 'unittest', 'test_aqe_lab.py'], None, True)],
    'spark_memory': [(['memory_lab.py'], 'memory_lab', True), (['-m', 'unittest', 'test_memory_lab.py'], None, True)],
    'spark_files': [(['files_lab.py'], 'files_lab', True), (['-m', 'unittest', 'test_files_lab.py'], None, True)],
    'spark_sizing': [(['sizing.py'], 'sizing', False), (['-m', 'unittest', 'test_sizing.py'], None, False)],
    'spark_ui': [(['diagnose_lab.py'], 'diagnose_lab', True), (['-m', 'unittest', 'test_diagnose_lab.py'], None, True)],
    'spark_failures': [(['failures_lab.py'], 'failures_lab', True), (['-m', 'unittest', 'test_failures_lab.py'], None, True)],
    'spark_benchmark': [(['benchmark_lab.py'], 'benchmark_lab', True), (['-m', 'unittest', 'test_benchmark_lab.py'], None, True)],
    'spark_case': [(['case_lab.py'], 'case_lab', True), (['-m', 'unittest', 'test_case_lab.py'], None, True)],
    'kafka_internals': [(['log_lab.py'], 'log_lab', False), (['-m', 'unittest', 'test_kafka_model.py'], None, False)],
    'kafka_consumers': [(['group_lab.py'], 'group_lab', False), (['-m', 'unittest', 'test_group_model.py'], None, False)],
    'kafka_connect': [(['connect_lab.py'], 'connect_lab', False), (['-m', 'unittest', 'test_connect.py'], None, False)],
    'cdc_apply': [(['cdc_lab.py'], 'cdc_lab', False), (['-m', 'unittest', 'test_cdc.py'], None, False)],
    'spark_streaming': [(['stream_lab.py'], 'stream_lab', True), (['-m', 'unittest', 'test_stream_lab.py'], None, True)],
    'flink_model': [(['flink_lab.py'], 'flink_lab', False), (['-m', 'unittest', 'test_flink_model.py'], None, False)],
    'spark_watermarks': [(['watermark_lab.py'], 'watermark_lab', True), (['-m', 'unittest', 'test_windows.py'], None, False)],
    'stream_state': [(['state_lab.py'], 'state_lab', False), (['-m', 'unittest', 'test_checkpoint_model.py'], None, False)],
    'exactly_once': [(['eo_lab.py'], 'eo_lab', False), (['-m', 'unittest', 'test_pipeline.py'], None, False)],
    'backpressure_dlq': [(['bp_lab.py'], 'bp_lab', False), (['-m', 'unittest', 'test_sim.py'], None, False)],
    'spark_joins_stream': [(['join_lab.py'], 'join_lab', True), (['-m', 'unittest', 'test_reference.py'], None, False)],
    'processing_models': [(['spark_modes.py'], 'spark_modes', True), (['models_lab.py'], 'models_lab', False),
                          (['-m', 'unittest', 'test_models.py'], None, False)],
    'local_stack': [(['stack_lab.py'], 'stack_lab', False), (['-m', 'unittest', 'test_pipeline.py'], None, False)],
    'txn_monitoring': [(['monitor_lab.py'], 'monitor_lab', False), (['-m', 'unittest', 'test_monitor.py'], None, False)],
    'lakehouse_basics': [(['lake_lab.py'], 'lake_lab', True)],
    'delta_log': [(['log_lab.py'], 'log_lab', False), (['real_log.py'], 'real_log', True),
                  (['-m', 'unittest', 'test_deltalog.py'], None, False)],
    'table_formats': [(['rowlevel_lab.py'], 'rowlevel_lab', False), (['iceberg_lab.py'], 'iceberg_lab', True),
                      (['-m', 'unittest', 'test_rowlevel.py'], None, False)],
    'delta_schema': [(['schema_lab.py'], 'schema_lab', True)],
    'delta_merge': [(['merge_lab.py'], 'merge_lab', True)],
    'delta_maintenance': [(['maint_lab.py'], 'maint_lab', True)],
    'compute_model': [(['compute_lab.py'], 'compute_lab', False), (['-m', 'unittest', 'test_compute.py'], None, False)],
    'autoloader_model': [(['autoloader_lab.py'], 'autoloader_lab', False),
                         (['-m', 'unittest', 'test_autoloader.py'], None, False)],
    'uc_model': [(['uc_lab.py'], 'uc_lab', False), (['-m', 'unittest', 'test_catalog.py'], None, False)],
    'ops_model': [(['ops_lab.py'], 'ops_lab', False), (['-m', 'unittest', 'test_ops.py'], None, False)],
    'billing_model': [(['billing_lab.py'], 'billing_lab', False), (['-m', 'unittest', 'test_billing.py'], None, False)],
    'platform_decision': [(['decision_lab.py'], 'decision_lab', False),
                          (['-m', 'unittest', 'test_decision.py'], None, False)],
    'hadoop_migration': [(['migrate_lab.py'], 'migrate_lab', True)],
    'lakehouse_pipeline': [(['ingest_lab.py'], 'ingest_lab', True), (['nightly_lab.py'], 'nightly_lab', True),
                           (['governed_lab.py'], 'governed_lab', True), (['usage_lab.py'], 'usage_lab', True),
                           (['-m', 'unittest', 'test_pipeline.py'], None, True)],
    'estate_review': [(['review_lab.py'], 'review_lab', False), (['-m', 'unittest', 'test_estate.py'], None, False)],
    'nfr_checks': [(['nfr_lab.py'], 'nfr_lab', False), (['-m', 'unittest', 'test_nfr.py'], None, False)],
    'capability_map': [(['capability_lab.py'], 'capability_lab', False), (['-m', 'unittest', 'test_capability.py'], None, False)],
    'architecture_states': [(['states_lab.py'], 'states_lab', False), (['-m', 'unittest', 'test_arch.py'], None, False)],
    'arch_principles': [(['principles_lab.py'], 'principles_lab', False), (['-m', 'unittest', 'test_principles.py'], None, False)],
    'decision_records': [(['adr_lab.py'], 'adr_lab', False), (['-m', 'unittest', 'test_adr.py'], None, False)],
    'build_buy': [(['buy_lab.py'], 'buy_lab', False), (['-m', 'unittest', 'test_buy.py'], None, False)],
    'living_docs': [(['docs_lab.py'], 'docs_lab', False), (['-m', 'unittest', 'test_docs.py'], None, False)],
    'risk_review': [(['risk_lab.py'], 'risk_lab', False), (['-m', 'unittest', 'test_risk.py'], None, False)],
    'quality_attributes': [(['quality_lab.py'], 'quality_lab', False), (['-m', 'unittest', 'test_quality.py'], None, False)],
    'standards_check': [(['standards_lab.py'], 'standards_lab', False), (['-m', 'unittest', 'test_standards.py'], None, False)],
    'greenfield_platform': [(['greenfield_lab.py'], 'greenfield_lab', False), (['-m', 'unittest', 'test_greenfield.py'], None, False)],
    'ea_landscape': [(['landscape_lab.py'], 'landscape_lab', False), (['-m', 'unittest', 'test_landscape.py'], None, False)],
    'adm_vision': [(['vision_lab.py'], 'vision_lab', False), (['-m', 'unittest', 'test_scope.py'], None, False)],
    'is_architecture': [(['is_lab.py'], 'is_lab', False), (['-m', 'unittest', 'test_is.py'], None, False)],
    'migration_waves': [(['waves_lab.py'], 'waves_lab', False), (['-m', 'unittest', 'test_waves.py'], None, False)],
    'parallel_run': [(['run_lab.py'], 'run_lab', False), (['-m', 'unittest', 'test_run.py'], None, False)],
    'building_blocks': [(['blocks_lab.py'], 'blocks_lab', False), (['-m', 'unittest', 'test_blocks.py'], None, False)],
    'continuum_layers': [(['continuum_lab.py'], 'continuum_lab', False), (['-m', 'unittest', 'test_layers.py'], None, False)],
    'stakeholder_views': [(['views_lab.py'], 'views_lab', False), (['-m', 'unittest', 'test_views.py'], None, False)],
    'data_gaps': [(['gaps_lab.py'], 'gaps_lab', False), (['-m', 'unittest', 'test_gaps.py'], None, False)],
    'compliance_levels': [(['compliance_lab.py'], 'compliance_lab', False), (['-m', 'unittest', 'test_levels.py'], None, False)],
    'archimate_model': [(['archimate_lab.py'], 'archimate_lab', False), (['-m', 'unittest', 'test_model.py'], None, False)],
    'guardrails_ai': [(['agile_lab.py'], 'agile_lab', False), (['-m', 'unittest', 'test_agile.py'], None, False)],
    'arch_templates': [(['templates_lab.py'], 'templates_lab', False), (['-m', 'unittest', 'test_templates.py'], None, False)],
    'northmoor_case': [(['case_lab.py'], 'case_lab', False), (['-m', 'unittest', 'test_case.py'], None, False)],
    'medallion_layers': [(['medallion_lab.py'], 'medallion_lab', False), (['-m', 'unittest', 'test_layers.py'], None, False)],
    'lambda_kappa': [(['arch_lab.py'], 'arch_lab', False), (['-m', 'unittest', 'test_arch.py'], None, False)],
    'event_driven': [(['events_lab.py'], 'events_lab', False), (['-m', 'unittest', 'test_events.py'], None, False)],
    'data_mesh': [(['mesh_lab.py'], 'mesh_lab', False), (['-m', 'unittest', 'test_mesh.py'], None, False)],
    'data_contracts': [(['contract_lab.py'], 'contract_lab', False), (['-m', 'unittest', 'test_contracts.py'], None, False)],
    'fabric_virtual': [(['fabric_lab.py'], 'fabric_lab', False), (['-m', 'unittest', 'test_fabric.py'], None, False)],
    'warehouse_ods': [(['warehouse_lab.py'], 'warehouse_lab', False), (['-m', 'unittest', 'test_warehouse.py'], None, False)],
    'serverless': [(['serverless_lab.py'], 'serverless_lab', False), (['-m', 'unittest', 'test_serverless.py'], None, False)],
    'multitenant': [(['tenant_lab.py'], 'tenant_lab', False), (['-m', 'unittest', 'test_tenant.py'], None, False)],
    'ddd_data': [(['ddd_lab.py'], 'ddd_lab', False), (['-m', 'unittest', 'test_ddd.py'], None, False)],
    'batch_stream_share': [(['share_lab.py'], 'share_lab', False), (['-m', 'unittest', 'test_share.py'], None, False)],
    'pattern_selection': [(['selection_lab.py'], 'selection_lab', False), (['-m', 'unittest', 'test_selection.py'], None, False)],
    'metadata_why': [(['why_lab.py'], 'why_lab', False), (['-m', 'unittest', 'test_why.py'], None, False)],
    'metadata_repo': [(['repo_lab.py'], 'repo_lab', False), (['-m', 'unittest', 'test_repo.py'], None, False)],
    'onboarding': [(['onboard_lab.py'], 'onboard_lab', False), (['-m', 'unittest', 'test_onboard.py'], None, False)],
    'watermarks': [(['watermark_lab.py'], 'watermark_lab', False), (['-m', 'unittest', 'test_watermarks.py'], None, False)],
    'dynschema': [(['dynschema_lab.py'], 'dynschema_lab', False), (['-m', 'unittest', 'test_dynschema.py'], None, False)],
    'dqrules': [(['dq_lab.py'], 'dq_lab', False), (['-m', 'unittest', 'test_dq.py'], None, False)],
    'recon': [(['recon_lab.py'], 'recon_lab', False), (['-m', 'unittest', 'test_recon.py'], None, False)],
    'restart': [(['restart_lab.py'], 'restart_lab', False), (['-m', 'unittest', 'test_restart.py'], None, False)],
    'dyndag': [(['dyndag_lab.py'], 'dyndag_lab', False), (['-m', 'unittest', 'test_dyndag.py'], None, False)],
    'errors': [(['errors_lab.py'], 'errors_lab', False), (['-m', 'unittest', 'test_errors.py'], None, False)],
    'fwtest': [(['fwtest_lab.py'], 'fwtest_lab', False), (['-m', 'unittest', 'test_fwtest.py'], None, False)],
    'hundred': [(['hundred_lab.py'], 'hundred_lab', False), (['-m', 'unittest', 'test_hundred.py'], None, False)],
    'cap_sim': [(['cap_lab.py'], 'cap_lab', False), (['-m', 'unittest', 'test_cap.py'], None, False)],
    'consistency': [(['consistency_lab.py'], 'consistency_lab', False), (['-m', 'unittest', 'test_consistency.py'], None, False)],
    'sharding': [(['sharding_lab.py'], 'sharding_lab', False), (['-m', 'unittest', 'test_sharding.py'], None, False)],
    'raft': [(['raft_lab.py'], 'raft_lab', False), (['-m', 'unittest', 'test_raft.py'], None, False)],
    'txn': [(['txn_lab.py'], 'txn_lab', False), (['-m', 'unittest', 'test_txn.py'], None, False)],
    'mvcc': [(['mvcc_lab.py'], 'mvcc_lab', False), (['-m', 'unittest', 'test_mvcc.py'], None, False)],
    'storage': [(['storage_lab.py'], 'storage_lab', False), (['-m', 'unittest', 'test_storage.py'], None, False)],
    'columnar': [(['columnar_lab.py'], 'columnar_lab', False), (['-m', 'unittest', 'test_columnar.py'], None, False)],
    'encoding': [(['encoding_lab.py'], 'encoding_lab', False), (['-m', 'unittest', 'test_encoding.py'], None, False)],
    'queryexec': [(['queryexec_lab.py'], 'queryexec_lab', False), (['-m', 'unittest', 'test_queryexec.py'], None, False)],
    'failure': [(['failure_lab.py'], 'failure_lab', False), (['-m', 'unittest', 'test_failure.py'], None, False)],
    'avail_case': [(['avail_lab.py'], 'avail_lab', False), (['-m', 'unittest', 'test_avail.py'], None, False)],
    'reqdesign': [(['reqdesign_lab.py'], 'reqdesign_lab', False), (['-m', 'unittest', 'test_reqdesign.py'], None, False)],
    'capacity': [(['capacity_lab.py'], 'capacity_lab', False), (['-m', 'unittest', 'test_capacity.py'], None, False)],
    'dataslo': [(['dataslo_lab.py'], 'dataslo_lab', False), (['-m', 'unittest', 'test_dataslo.py'], None, False)],
    'scaling': [(['scaling_lab.py'], 'scaling_lab', False), (['-m', 'unittest', 'test_scaling.py'], None, False)],
    'dr': [(['dr_lab.py'], 'dr_lab', False), (['-m', 'unittest', 'test_dr.py'], None, False)],
    'isolation': [(['isolation_lab.py'], 'isolation_lab', False), (['-m', 'unittest', 'test_isolation.py'], None, False)],
    'serving': [(['serving_lab.py'], 'serving_lab', False), (['-m', 'unittest', 'test_serving.py'], None, False)],
    'semantic': [(['semantic_lab.py'], 'semantic_lab', False), (['-m', 'unittest', 'test_semantic.py'], None, False)],
    'design_1tb': [(['design_lab.py'], 'design_lab', False), (['-m', 'unittest', 'test_designer.py'], None, False)],
    'design_10tb': [(['scale_lab.py'], 'scale_lab', False), (['-m', 'unittest', 'test_scale.py'], None, False)],
    'pb_stream': [(['pb_lab.py'], 'pb_lab', False), (['-m', 'unittest', 'test_pb.py'], None, False)],
    'support': [(['support_lab.py'], 'support_lab', False), (['-m', 'unittest', 'test_support.py'], None, False)],
    'tentb_case': [(['case_lab.py'], 'case_lab', False), (['-m', 'unittest', 'test_case10.py'], None, False)],
    'aws_storage': [(['storage_lab.py'], 'storage_lab', 'moto'), (['-m', 'unittest', 'test_ingest.py'], None, 'moto')],
    'aws_analytics': [(['analytics_lab.py'], 'analytics_lab', 'moto'), (['-m', 'unittest', 'test_analytics.py'], None, 'moto')],
    'aws_streaming': [(['streaming_lab.py'], 'streaming_lab', 'moto'), (['-m', 'unittest', 'test_streaming.py'], None, 'moto')],
    'aws_governance': [(['governance_lab.py'], 'governance_lab', 'moto'), (['-m', 'unittest', 'test_governance.py'], None, 'moto')],
    'aws_security': [(['security_lab.py'], 'security_lab', 'moto'), (['-m', 'unittest', 'test_security.py'], None, 'moto')],
    'aws_network': [(['network_lab.py'], 'network_lab', 'moto'), (['-m', 'unittest', 'test_network.py'], None, 'moto')],
    'aws_observe': [(['observe_lab.py'], 'observe_lab', 'moto'), (['-m', 'unittest', 'test_observe.py'], None, 'moto')],
    'aws_cost': [(['cost_lab.py'], 'cost_lab', 'moto'), (['-m', 'unittest', 'test_cost.py'], None, 'moto')],
    'aws_resilience': [(['resilience_lab.py'], 'resilience_lab', 'moto'), (['-m', 'unittest', 'test_resilience.py'], None, 'moto')],
    'multicloud': [(['multicloud_lab.py'], 'multicloud_lab', False), (['-m', 'unittest', 'test_equivalents.py'], None, False)],
    'decisions': [(['decisions_lab.py'], 'decisions_lab', False), (['-m', 'unittest', 'test_matrix.py'], None, False)],
    'aws_org': [(['org_lab.py'], 'org_lab', 'moto'), (['-m', 'unittest', 'test_org.py'], None, 'moto')],
    'legacy_assess': [(['assess_lab.py'], 'assess_lab', False), (['-m', 'unittest', 'test_assess.py'], None, False)],
    'strategies': [(['strategy_lab.py'], 'strategy_lab', False), (['-m', 'unittest', 'test_strategy.py'], None, False)],
    'waves': [(['waves_lab.py'], 'waves_lab', False), (['-m', 'unittest', 'test_deps.py'], None, False)],
    'cdc': [(['cdc_lab.py'], 'cdc_lab', False), (['-m', 'unittest', 'test_cdc.py'], None, False)],
    'types': [(['types_lab.py'], 'types_lab', False), (['-m', 'unittest', 'test_typemap.py'], None, False)],
    'mig_recon': [(['recon_lab.py'], 'recon_lab', False), (['-m', 'unittest', 'test_recon.py'], None, False)],
    'etl_modern': [(['etl_lab.py'], 'etl_lab', False), (['-m', 'unittest', 'test_etl.py'], None, False)],
    'bench': [(['bench_lab.py'], 'bench_lab', False), (['-m', 'unittest', 'test_bench.py'], None, False)],
    'cutover': [(['cutover_lab.py'], 'cutover_lab', False), (['-m', 'unittest', 'test_runbook.py'], None, False)],
    'mig_security': [(['secure_lab.py'], 'secure_lab', False), (['-m', 'unittest', 'test_secure.py'], None, False)],
    'decom': [(['decom_lab.py'], 'decom_lab', False), (['-m', 'unittest', 'test_decom.py'], None, False)],
    'case100tb': [(['plan_lab.py'], 'plan_lab', False), (['-m', 'unittest', 'test_plan.py'], None, False)],
    'gov_model': [(['gov_lab.py'], 'gov_lab', False), (['-m', 'unittest', 'test_gov.py'], None, False)],
    'de_agent': [(['run_demo.py'], 'run_demo', False), (['-m', 'unittest', 'test_agent.py'], None, False)],
    'stewardship': [(['owners_lab.py'], 'owners_lab', False), (['-m', 'unittest', 'test_owners.py'], None, False)],
    'glossary': [(['catalog_lab.py'], 'catalog_lab', False), (['-m', 'unittest', 'test_catalog.py'], None, False)],
    'cde': [(['cde_lab.py'], 'cde_lab', False), (['-m', 'unittest', 'test_cde.py'], None, False)],
    'mdm_match': [(['match_lab.py'], 'match_lab', False), (['-m', 'unittest', 'test_match.py'], None, False)],
    'col_lineage': [(['lineage_lab.py'], 'lineage_lab', False), (['-m', 'unittest', 'test_lineage.py'], None, False)],
    'classify': [(['protect_lab.py'], 'protect_lab', 'moto'), (['-m', 'unittest', 'test_protect.py'], None, 'moto')],
    'access_policy': [(['policy_lab.py'], 'policy_lab', False), (['-m', 'unittest', 'test_policy.py'], None, False)],
    'retention': [(['retain_lab.py'], 'retain_lab', False), (['-m', 'unittest', 'test_retain.py'], None, False)],
    'regmap': [(['reg_lab.py'], 'reg_lab', False), (['-m', 'unittest', 'test_reg.py'], None, False)],
    'ai_gov': [(['aigov_lab.py'], 'aigov_lab', False), (['-m', 'unittest', 'test_aigov.py'], None, False)],
    'bank_truth': [(['truth_lab.py'], 'truth_lab', False), (['-m', 'unittest', 'test_truth.py'], None, False)],
    'dq_profile': [(['profile_lab.py'], 'profile_lab', False), (['-m', 'unittest', 'test_profile.py'], None, False)],
    'rule_engine': [(['engine_lab.py'], 'engine_lab', False), (['-m', 'unittest', 'test_engine.py'], None, False)],
    's2t_recon': [(['recon_lab.py'], 'recon_lab', False), (['-m', 'unittest', 'test_recon.py'], None, False)],
    'drift': [(['drift_lab.py'], 'drift_lab', False), (['-m', 'unittest', 'test_drift.py'], None, False)],
    'observability': [(['obs_lab.py'], 'obs_lab', False), (['-m', 'unittest', 'test_obs.py'], None, False)],
    'missing_files': [(['files_lab.py'], 'files_lab', False), (['-m', 'unittest', 'test_files.py'], None, False)],
    'audit_fw': [(['audit_lab.py'], 'audit_lab', False), (['-m', 'unittest', 'test_audit.py'], None, False)],
    'incident_rca': [(['rca_lab.py'], 'rca_lab', False), (['-m', 'unittest', 'test_rca.py'], None, False)],
    'recovery': [(['recover_lab.py'], 'recover_lab', False), (['-m', 'unittest', 'test_recover.py'], None, False)],
    'scorecards': [(['score_lab.py'], 'score_lab', False), (['-m', 'unittest', 'test_score.py'], None, False)],
    'wrong_totals': [(['case_lab.py'], 'case_lab', False), (['-m', 'unittest', 'test_case.py'], None, False)],
    'git_branch': [(['gitflow_lab.py'], 'gitflow_lab', False), (['-m', 'unittest', 'test_gitflow.py'], None, False)],
    'ci_runner': [(['ci_lab.py'], 'ci_lab', 'yaml'), (['-m', 'unittest', 'test_ci.py'], None, 'yaml')],
    'tf_state': [(['iac_lab.py'], 'iac_lab', 'moto'), (['-m', 'unittest', 'test_iac.py'], None, 'moto')],
    'containers': [(['k8s_lab.py'], 'k8s_lab', False), (['-m', 'unittest', 'test_k8s.py'], None, False)],
    'bundles': [(['bundle_lab.py'], 'bundle_lab', 'yaml'), (['-m', 'unittest', 'test_bundle.py'], None, 'yaml')],
    'env_isolation': [(['envs_lab.py'], 'envs_lab', False), (['-m', 'unittest', 'test_envs.py'], None, False)],
    'pipeline_tests': [(['pipeline_lab.py'], 'pipeline_lab', False), (['-m', 'unittest', 'test_ptest.py'], None, False)],
    'release_rollback': [(['release_lab.py'], 'release_lab', False), (['-m', 'unittest', 'test_release.py'], None, False)],
    'platform_golden': [(['golden_lab.py'], 'golden_lab', False), (['-m', 'unittest', 'test_golden.py'], None, False)],
    'cost_gov': [(['cost_lab.py'], 'cost_lab', False), (['-m', 'unittest', 'test_cost.py'], None, False)],
    'deploy_framework': [(['framework_lab.py'], 'framework_lab', False), (['-m', 'unittest', 'test_framework.py'], None, False)],
    'genai_basics': [(['basics_lab.py'], 'basics_lab', 'numpy'), (['-m', 'unittest', 'test_basics.py'], None, 'numpy')],
    'attention': [(['tfm_lab.py'], 'tfm_lab', 'numpy'), (['-m', 'unittest', 'test_tfm.py'], None, 'numpy')],
    'embeddings': [(['emb_lab.py'], 'emb_lab', 'numpy'), (['-m', 'unittest', 'test_emb.py'], None, 'numpy')],
    'structured_output': [(['structured_lab.py'], 'structured_lab', False), (['-m', 'unittest', 'test_structured.py'], None, False)],
    'tool_calling': [(['tools_lab.py'], 'tools_lab', False), (['-m', 'unittest', 'test_tools.py'], None, False)],
    'model_routing': [(['router_lab.py'], 'router_lab', False), (['-m', 'unittest', 'test_router.py'], None, False)],
    'finetune_rag': [(['ftrag_lab.py'], 'ftrag_lab', False), (['-m', 'unittest', 'test_ftrag.py'], None, False)],
    'llm_eval': [(['evalh_lab.py'], 'evalh_lab', False), (['-m', 'unittest', 'test_evalh.py'], None, False)],
    'llm_cost': [(['llmcost_lab.py'], 'llmcost_lab', False), (['-m', 'unittest', 'test_llmcost.py'], None, False)],
    'ai_guardrails': [(['guard_lab.py'], 'guard_lab', False), (['-m', 'unittest', 'test_guard.py'], None, False)],
    'llm_gateway': [(['gateway_lab.py'], 'gateway_lab', False), (['-m', 'unittest', 'test_gateway.py'], None, False)],
    'arch_recommender': [(['recommender_lab.py'], 'recommender_lab', False), (['-m', 'unittest', 'test_recommender.py'], None, False)],
    'rag_basics': [(['rag_lab.py'], 'rag_lab', 'numpy'), (['-m', 'unittest', 'test_rag.py'], None, 'numpy')],
    'doc_ingest': [(['ingest_lab.py'], 'ingest_lab', False), (['-m', 'unittest', 'test_ingest.py'], None, False)],
    'vector_store': [(['vstore_lab.py'], 'vstore_lab', 'numpy'), (['-m', 'unittest', 'test_vstore.py'], None, 'numpy')],
    'ann_index': [(['ann_lab.py'], 'ann_lab', 'numpy'), (['-m', 'unittest', 'test_ann.py'], None, 'numpy')],
    'hybrid_search': [(['hybrid_lab.py'], 'hybrid_lab', False), (['-m', 'unittest', 'test_hybrid.py'], None, False)],
    'graph_rag': [(['graphrag_lab.py'], 'graphrag_lab', False), (['-m', 'unittest', 'test_graphrag.py'], None, False)],
    'multimodal_rag': [(['mmrag_lab.py'], 'mmrag_lab', False), (['-m', 'unittest', 'test_mmrag.py'], None, False)],
    'acl_retrieval': [(['acl_lab.py'], 'acl_lab', False), (['-m', 'unittest', 'test_acl.py'], None, False)],
    'incremental_index': [(['incr_lab.py'], 'incr_lab', False), (['-m', 'unittest', 'test_incr.py'], None, False)],
    'rag_eval': [(['rageval_lab.py'], 'rageval_lab', False), (['-m', 'unittest', 'test_rageval.py'], None, False)],
    'bedrock_kb': [(['kb_lab.py'], 'kb_lab', 'moto'), (['-m', 'unittest', 'test_kb.py'], None, 'moto')],
    'llmops_rag': [(['ops_lab.py'], 'ops_lab', False), (['-m', 'unittest', 'test_ops.py'], None, False)],
    'knowledge_assistant': [(['assistant_lab.py'], 'assistant_lab', False), (['-m', 'unittest', 'test_assistant.py'], None, False)],
    'agent_vs_workflow': [(['triage_lab.py'], 'triage_lab', False), (['-m', 'unittest', 'test_triage.py'], None, False)],
    'agent_planning': [(['planner_lab.py'], 'planner_lab', False), (['-m', 'unittest', 'test_planner.py'], None, False)],
    'agent_memory': [(['memory_lab.py'], 'memory_lab', False), (['-m', 'unittest', 'test_memory.py'], None, False)],
    'agent_graph': [(['graph_lab.py'], 'graph_lab', False), (['-m', 'unittest', 'test_graph.py'], None, False)],
    'agent_sdks': [(['agents_lab.py'], 'agents_lab', False), (['-m', 'unittest', 'test_agents.py'], None, False)],
    'multi_agent': [(['multiagent_lab.py'], 'multiagent_lab', False), (['-m', 'unittest', 'test_multiagent.py'], None, False)],
    'mcp_basics': [(['mcp_lab.py'], 'mcp_lab', False), (['-m', 'unittest', 'test_mcpwire.py'], None, False)],
    'mcp_server': [(['server_lab.py'], 'server_lab', False), (['-m', 'unittest', 'test_server.py'], None, False)],
    'a2a_basics': [(['a2a_lab.py'], 'a2a_lab', False), (['-m', 'unittest', 'test_a2a.py'], None, False)],
    'agentic_rag': [(['arag_lab.py'], 'arag_lab', False), (['-m', 'unittest', 'test_arag.py'], None, False)],
    'agent_security': [(['agentsec_lab.py'], 'agentsec_lab', False), (['-m', 'unittest', 'test_agentsec.py'], None, False)],
    'hitl': [(['hitl_lab.py'], 'hitl_lab', False), (['-m', 'unittest', 'test_hitl.py'], None, False)],
    'agent_eval': [(['eval_lab.py'], 'eval_lab', False), (['-m', 'unittest', 'test_evalkit.py'], None, False)],
    'agent_cost': [(['cost_lab.py'], 'cost_lab', False), (['-m', 'unittest', 'test_agentcost.py'], None, False)],
    'pipeline_doctor': [(['doctor_lab.py'], 'doctor_lab', False), (['-m', 'unittest', 'test_doctor.py'], None, False)],
    'dataops_case': [(['dataops_lab.py'], 'dataops_lab', False), (['-m', 'unittest', 'test_dataops.py'], None, False)],
    'tech_lead': [(['lead_lab.py'], 'lead_lab', False), (['-m', 'unittest', 'test_teamhealth.py'], None, False)],
    'stakeholders': [(['stake_lab.py'], 'stake_lab', False), (['-m', 'unittest', 'test_stakemap.py'], None, False)],
    'arch_defence': [(['defence_lab.py'], 'defence_lab', False), (['-m', 'unittest', 'test_defence.py'], None, False)],
    'vendor_select': [(['rfp_lab.py'], 'rfp_lab', False), (['-m', 'unittest', 'test_rfp.py'], None, False)],
    'tco_roi': [(['tco_lab.py'], 'tco_lab', False), (['-m', 'unittest', 'test_tco.py'], None, False)],
    'finops': [(['finops_lab.py'], 'finops_lab', False), (['-m', 'unittest', 'test_finops.py'], None, False)],
    'risk_debt': [(['riskdebt_lab.py'], 'riskdebt_lab', False), (['-m', 'unittest', 'test_riskdebt.py'], None, False)],
    'roadmap': [(['roadmap_lab.py'], 'roadmap_lab', False), (['-m', 'unittest', 'test_roadmap.py'], None, False)],
    'arch_review': [(['review_lab.py'], 'review_lab', False), (['-m', 'unittest', 'test_review.py'], None, False)],
    'mentoring': [(['mentor_lab.py'], 'mentor_lab', False), (['-m', 'unittest', 'test_mentor.py'], None, False)],
    'exec_comm': [(['comm_lab.py'], 'comm_lab', False), (['-m', 'unittest', 'test_execcomm.py'], None, False)],
    'lead_scenarios': [(['scenarios_lab.py'], 'scenarios_lab', False), (['-m', 'unittest', 'test_scenarios.py'], None, False)],
    'capstone_guide': [(['capstone_lab.py'], 'capstone_lab', False), (['-m', 'unittest', 'test_capstone.py'], None, False)],
    'banking_risk': [(['risk_lab.py'], 'risk_lab', False), (['-m', 'unittest', 'test_riskreport.py'], None, False)],
    'realtime_tx': [(['stream_lab.py'], 'stream_lab', False), (['-m', 'unittest', 'test_stream.py'], None, False)],
    'metadata_framework': [(['framework_lab.py'], 'framework_lab', False), (['-m', 'unittest', 'test_framework.py'], None, False)],
    'capstone_migration': [(['migrate_lab.py'], 'migrate_lab', False), (['-m', 'unittest', 'test_migrate.py'], None, False)],
    'capstone_rag': [(['rag_lab.py'], 'rag_lab', False), (['-m', 'unittest', 'test_kb.py'], None, False)],
    'capstone_dataops': [(['dataops_lab.py'], 'dataops_lab', False), (['-m', 'unittest', 'test_investigate.py'], None, False)],
    'interview_de': [(['interview_lab.py'], 'interview_lab', False), (['-m', 'unittest', 'test_signals.py'], None, False)],
    'interview_architect': [(['estimate_lab.py'], 'estimate_lab', False), (['-m', 'unittest', 'test_estimate.py'], None, False)],
    'interview_manager': [(['stories_lab.py'], 'stories_lab', False), (['-m', 'unittest', 'test_stories.py'], None, False)],
    'interview_ai': [(['budget_lab.py'], 'budget_lab', False), (['-m', 'unittest', 'test_budget.py'], None, False)],
    'mock_interviews': [(['mock_lab.py'], 'mock_lab', False), (['-m', 'unittest', 'test_mock.py'], None, False)],
}


def main(update: bool) -> int:
    def missing(need):                             # need: False, True (PySpark) or a module name such as 'moto'
        mod = 'pyspark' if need is True else need
        return bool(mod) and importlib.util.find_spec(mod) is None
    failures, skipped = 0, 0
    for lab, runs in LABS.items():
        folder = os.path.join(CODE, lab)
        os.makedirs(os.path.join(folder, 'expected'), exist_ok=True)
        for args, name, spark in runs:
            label = f'{lab}/{" ".join(args)}'
            if missing(spark):
                print(f'SKIP  {label} ({"PySpark" if spark is True else spark} is not installed)')
                skipped += 1
                continue
            env = dict(os.environ, PYSPARK_PYTHON=sys.executable, PYTHONIOENCODING='utf-8', PYTHONUNBUFFERED='1')
            p = subprocess.run([sys.executable] + args, cwd=folder, capture_output=True, text=True,
                               encoding='utf-8', env=env, timeout=900)
            if p.returncode != 0:
                print(f'FAIL  {label} exited {p.returncode}\n{p.stderr[-2000:]}')
                failures += 1
                continue
            if name is None:                       # a test suite: passing is enough
                print(f'PASS  {label}')
                continue
            out = p.stdout.replace('\r\n', '\n')
            # PySpark's shutdown on Windows prints taskkill confirmations to stdout; they are not lab output
            # spark.jars.packages makes Ivy print its settings path (a local path) to stdout; also not lab output
            out = ''.join(l for l in out.splitlines(True)
                          if not l.startswith(('SUCCESS: The process with PID', ':: loading settings ::')))
            path = os.path.join(folder, 'expected', name + '.out')
            if update or not os.path.exists(path):
                open(path, 'w', encoding='utf-8', newline='\n').write(out)
                print(f'REC   {label} -> expected/{name}.out')
            elif open(path, encoding='utf-8').read() == out:
                print(f'PASS  {label} (output matches expected/{name}.out)')
            else:
                open(path[:-4] + '.actual', 'w', encoding='utf-8', newline='\n').write(out)
                print(f'FAIL  {label}: output differs from expected/{name}.out (see expected/{name}.actual)')
                failures += 1
    print(f'\n{failures} failed, {skipped} skipped')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main('--update' in sys.argv))
