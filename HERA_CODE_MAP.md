# HERA Python Code Map

## dashboard/app/Home.py
Imports: pandas, plotly.express, streamlit, theme, utils.data_loader
Definitions: No top-level definitions

## dashboard/app/pages/1_Blood_Inventory.py
Imports: __future__, contextlib, datetime, os, pandas, pathlib, plotly.express, python.database.db_connection, streamlit, subprocess, sys, theme, utils.data_loader
Definitions: function test_db_connection(), function load_test_inventory(), function fetch_test_active_hospitals(), function fetch_test_blood_groups(), function run_inventory_cli(), function expect_cli_token(), function queue_flash(), function show_flash(), function metric_row(), function prepare_history_df()

## dashboard/app/pages/2_CPP_Engine_FEFO.py
Imports: datetime, dotenv, os, pandas, pathlib, python.database.db_connection, streamlit, subprocess, sys, theme
Definitions: function test_db_environment(), function load_test_reference_data(), function load_test_inventory(), function load_test_lifecycle_data(), function run_cpp_fefo(), function run_cpp_request(), function run_cpp_release(), function run_cpp_complete(), function days_until(), function urgency_badge(), function format_location(), function render_reservation_banner(), function render_preview_card()

## dashboard/app/pages/3_Admin_Panel.py
Imports: pandas, pathlib, python.database.db_connection, streamlit, sys, theme
Definitions: function get_connection(), function load_database_overview(), function export_table_csv(), function load_hospitals(), function hospital_dependency_counts(), function set_hospital_active(), function delete_hospital_if_unreferenced(), function load_hospital_inventory(), function blood_unit_dependencies(), function load_blood_unit_dependency_details(), function delete_blood_unit_if_unreferenced()

## dashboard/app/pages/3_Demand_Forecasting.py
Imports: numpy, pandas, plotly.express, streamlit, theme, utils.data_loader
Definitions: No top-level definitions

## dashboard/app/pages/4_Blood_Intelligence.py
Imports: datetime, dotenv, numpy, pandas, pathlib, plotly.express, python.database.db_connection, streamlit, sys, theme, utils.data_loader
Definitions: function load_live_inventory(), function load_historical_snapshot(), function recommend_action()

## dashboard/app/pages/4_Shortage_Expiry_Risk.py
Imports: numpy, pandas, plotly.express, streamlit, theme, utils.data_loader
Definitions: No top-level definitions

## dashboard/app/pages/5_Recommendations.py
Imports: numpy, pandas, plotly.express, streamlit, theme, utils.data_loader
Definitions: No top-level definitions

## dashboard/app/pages/6_Data_Experiments.py
Imports: pandas, plotly.express, streamlit, theme, utils.data_loader
Definitions: No top-level definitions

## dashboard/app/theme.py
Imports: streamlit
Definitions: function apply_hera_theme()

## dashboard/app/utils/data_loader.py
Imports: pandas, pathlib
Definitions: function get_project_root(), function get_data_path(), function source_status(), function load_csv(), function load_blood_history(), function load_rolling_predictions(), function load_monthly_forecast_metrics(), function load_overall_forecast_metrics(), function load_operational_risk(), function load_operational_summary(), function load_high_risk_cases()

## python/__init__.py
Imports:
Definitions: No top-level definitions

## python/analysis/compare_research_and_synthetic.py
Imports: pandas, pathlib
Definitions: function load_data(), function validate_synthetic_data(), function safe_rate(), function make_synthetic_summary(), function make_group_summary(), function markdown_table(), function build_report(), function main()

## python/analysis/compare_transfer_policies.py
Imports: math, pandas, pathlib, python.data.generate_dataset, python.utils.config, random, sys
Definitions: function cell_rng(), function poisson_like_demand(), function emergency_demand(), function replenishment(), function expiry(), function probabilistic_reference_transfers(), function simulate(), function validate_results(), function summarize(), function main()

## python/analysis/day12_spike_model_comparison.py
Imports: numpy, pandas, pathlib
Definitions: function calculate_metrics(), function summarize_by_group(), function main()

## python/analysis/day13_hybrid_forecasting.py
Imports: numpy, pandas, pathlib
Definitions: function calculate_metrics(), function main()

## python/analysis/day15_operational_risk_analysis.py
Imports: numpy, pandas, pathlib, sklearn.metrics
Definitions: function calculate_metrics(), function main()

## python/analysis/day8_inventory_experiment.py
Imports: collections, pandas, pathlib, python.analysis.compare_transfer_policies, sys
Definitions: function simulate(), function validate(), function main()

## python/analysis/delayed_delivery_experiment.py
Imports: collections, pandas, pathlib, python.analysis.compare_transfer_policies, sys, tokenize, turtle
Definitions: function simulate_delivery_mode(), function validate_experiment(), function main()

## python/analysis/demand_spike_analysis.py
Imports: numpy, pandas, pathlib
Definitions: function main()

## python/analysis/diagnose_transfer_divergence.py
Imports: pandas, pathlib, python.analysis.compare_transfer_policies, python.data.generate_dataset
Definitions: function run_case(), function main()

## python/analysis/eda.py
Imports: pandas, python.utils.config
Definitions: function load_data(), function analyze_overview(), function analyze_blood_groups(), function analyze_hospitals(), function analyze_emergency_demand(), function analyze_shortages(), function analyze_overstock(), function analyze_expiry(), function analyze_transfers(), function analyze_weekly_pattern(), function analyze_monthly_pattern(), function main()

## python/analysis/forecast_error_analysis.py
Imports: numpy, pandas, pathlib
Definitions: function calculate_metrics(), function main()

## python/analysis/real_world_research_analysis.py
Imports: matplotlib.pyplot, pandas, pathlib
Definitions: function load_data(), function create_component_demand_chart(), function create_supply_utilization_chart(), function create_specialty_demand_chart(), function build_report(), function main()

## python/analysis/replenishment_policy_experiment.py
Imports: math, pandas, pathlib, python.analysis.compare_transfer_policies, python.data.generate_dataset, random
Definitions: function replenishment_for_strategy(), function simulate_strategy(), function main()

## python/analysis/trace_inventory_history.py
Imports: pandas, pathlib, python.analysis.compare_transfer_policies, python.data.generate_dataset
Definitions: function main()

## python/analysis/transfer_impact_breakdown.py
Imports: pandas, pathlib, python.analysis.compare_transfer_policies, python.data.generate_dataset, sys
Definitions: function summarize_groups(), function run_experiments(), function create_paired_differences(), function main()

## python/analysis/transfer_threshold_multiseed.py
Imports: pandas, pathlib, python.analysis.compare_transfer_policies, python.data.generate_dataset, sys
Definitions: function main()

## python/analysis/transfer_threshold_sensitivity.py
Imports: pandas, pathlib, python.analysis, python.data.generate_dataset, sys
Definitions: function main()

## python/data/__init__.py
Imports:
Definitions: No top-level definitions

## python/data/generate_dataset.py
Imports: datetime, math, pandas, pathlib, python.utils.config, random
Definitions: function get_seasonal_factor(), function calculate_expected_demand(), function generate_regular_demand(), function generate_emergency_demand(), function calculate_initial_stock(), function calculate_replenishment(), function calculate_expiry(), function generate_transfer_candidates(), function generate_dataset(), function save_dataset()

## python/data/preprocess_dataset.py
Imports: pandas, python.utils.config
Definitions: function safe_divide(), function preprocess_dataset()

## python/data/test_transfer_generator.py
Imports: python.data.generate_dataset, python.utils.config
Definitions: function run_test(), function main()

## python/data/validate_dataset.py
Imports: pandas, pathlib, python.utils.config
Definitions: function report_pass(), function report_fail(), function load_dataset(), function validate_columns(), function validate_row_count(), function validate_dates(), function validate_hospitals(), function validate_blood_groups(), function validate_duplicates(), function validate_missing_values(), function validate_non_negative_values(), function validate_demand_relationships(), function validate_inventory_balance(), function validate_stock_continuity(), function validate_transfer_balance(), function validate_dataset()

## python/data/validate_processed_dataset.py
Imports: numpy, pandas, python.utils.config
Definitions: function check(), function validate_processed_dataset()

## python/data/validate_real_world_data.py
Imports: pandas, pathlib, sys
Definitions: function check(), function load_csv(), function check_columns(), function check_numeric()

## python/database/db_connection.py
Imports: dotenv, mysql.connector, os, pandas, pathlib
Definitions: function get_db_connection(), function get_test_db_connection(), function load_live_inventory()

## python/forecasting/baseline.py
Imports: numpy, pandas, python.utils.config
Definitions: function load_data(), function create_naive_forecast(), function create_test_set(), function calculate_metrics(), function calculate_group_metrics(), function main()

## python/forecasting/compare_models.py
Imports: numpy, pandas, pathlib, sklearn.ensemble, sklearn.metrics, warnings, xgboost
Definitions: function load_data(), function add_lag_features(), function exponential_smoothing_forecast(), function add_predictions(), function prepare_ml_features(), function metrics(), function main()

## python/forecasting/day14_validation.py
Imports: numpy, pandas, pathlib, sklearn.ensemble, xgboost
Definitions: function metrics(), function add_features(), function exponential_smoothing_predictions(), function main()

## python/forecasting/exponential_smoothing.py
Imports: numpy, pandas, python.utils.config
Definitions: function load_data(), function exponential_smoothing(), function create_forecast(), function create_test_set(), function calculate_metrics(), function calculate_group_metrics(), function main()

## python/forecasting/moving_average.py
Imports: numpy, pandas, python.utils.config
Definitions: function load_data(), function create_forecast(), function create_test_set(), function calculate_metrics(), function calculate_group_metrics(), function main()

## python/forecasting/random_forest.py
Imports: numpy, pandas, sklearn.ensemble, sklearn.metrics
Definitions: function calculate_mape(), function main()

## python/forecasting/rolling_monthly_validation.py
Imports: numpy, pandas, pathlib, sklearn.ensemble, sklearn.metrics, xgboost
Definitions: function calculate_metrics(), function prepare_data(), function add_baseline_predictions(), function make_models(), function main()

## python/forecasting/xgboost_model.py
Imports: numpy, pandas, sklearn.metrics, xgboost
Definitions: function calculate_mape(), function main()

## python/optimization/inventory_optimizer.py
Imports: numpy, pandas
Definitions: function calculate_7_day_forecast(), function main()

## python/optimization/redistribution.py
Imports: numpy, pandas
Definitions: function main()

## python/optimization/validate_optimization.py
Imports: math
Definitions: function calculate_target_stock(), function calculate_inventory_state(), function calculate_transferable_surplus(), function calculate_shortage_severity(), function assert_test(), function test_normal_inventory(), function test_severe_shortage(), function test_mild_shortage(), function test_large_surplus(), function test_multiple_donors(), function test_one_donor_multiple_shortages(), function test_no_compatible_donor(), function test_insufficient_donor(), function test_capacity_conservation(), function test_recommendation_determinism(), function main()

## python/services/inventory_service.py
Imports: datetime, python.database.db_connection
Definitions: function get_active_hospitals(), function get_blood_groups(), function add_blood_unit(), function get_blood_inventory()

## python/utils/__init__.py
Imports:
Definitions: No top-level definitions

## python/utils/config.py
Imports: datetime
Definitions: No top-level definitions

## python/visualization/dashboard.py
Imports: matplotlib.pyplot, os, pandas, python.utils.config
Definitions: function load_data(), function save_figure(), function plot_blood_group_demand(), function plot_hospital_demand(), function plot_shortage_rate(), function plot_emergency_demand(), function plot_stock_coverage(), function plot_expiry(), function plot_weekly_demand(), function plot_monthly_demand(), function plot_shortage_vs_expiry(), function plot_demand_over_time(), function main()
