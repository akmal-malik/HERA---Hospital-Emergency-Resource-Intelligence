import pandas as pd
import numpy as np


INPUT_FILE = "data/processed/blood_bank_history_2025_processed.csv"


# ---------------------------------------------------------
# HERA Inventory Optimization Configuration
# ---------------------------------------------------------

FORECAST_HORIZON_DAYS = 7

SAFETY_STOCK_DAYS = 2

EMERGENCY_BUFFER_DAYS = 1

REORDER_THRESHOLD_RATIO = 0.80

MINIMUM_REORDER_QUANTITY = 2


def calculate_7_day_forecast(group):
    """
    Calculate a leakage-safe 7-day moving-average forecast.

    For each hospital × blood group, the forecast uses
    only demand from previous days.
    """

    group = group.sort_values("date").copy()

    group["daily_forecast"] = (
        group["units_requested"]
        .shift(1)
        .rolling(
            window=7,
            min_periods=1
        )
        .mean()
    )

    return group


def main():

    # ---------------------------------------------------------
    # 1. Load processed dataset
    # ---------------------------------------------------------

    df = pd.read_csv(INPUT_FILE)

    df["date"] = pd.to_datetime(df["date"])

    df = df.sort_values(
        [
            "hospital_id",
            "blood_group",
            "date"
        ]
    ).reset_index(drop=True)

    print(
        f"Dataset loaded: {len(df):,} records"
    )


    # ---------------------------------------------------------
    # 2. Generate leakage-safe daily forecasts
    # ---------------------------------------------------------

    df["daily_forecast"] = (
        df.groupby(
            [
                "hospital_id",
                "blood_group"
            ]
        )["units_requested"]
        .transform(
            lambda series:
            series.shift(1)
            .rolling(
                window=7,
                min_periods=1
            )
            .mean()
        )
    )


    # ---------------------------------------------------------
    # 3. Get the latest historical record for each
    #    hospital × blood group
    # ---------------------------------------------------------

    latest_forecasts = (
        df.sort_values("date")
        .groupby(
            [
                "hospital_id",
                "blood_group"
            ],
            as_index=False
        )
        .tail(1)
        .copy()
    )


    # ---------------------------------------------------------
    # 4. Calculate forecasted daily demand
    # ---------------------------------------------------------

    latest_forecasts["forecasted_daily_demand"] = (
        latest_forecasts["daily_forecast"]
    )


    # ---------------------------------------------------------
    # 5. Calculate 7-day forecast
    # ---------------------------------------------------------

    latest_forecasts["forecasted_7_day_demand"] = (
        latest_forecasts["forecasted_daily_demand"]
        * FORECAST_HORIZON_DAYS
    )


    # ---------------------------------------------------------
    # 6. Calculate safety stock
    # ---------------------------------------------------------

    latest_forecasts["safety_stock"] = (
        latest_forecasts["forecasted_daily_demand"]
        * SAFETY_STOCK_DAYS
    )


    # ---------------------------------------------------------
    # 7. Calculate emergency buffer
    # ---------------------------------------------------------

    latest_forecasts["emergency_buffer"] = (
        latest_forecasts["forecasted_daily_demand"]
        * EMERGENCY_BUFFER_DAYS
    )


    # ---------------------------------------------------------
    # 8. Calculate recommended target stock
    #
    # Target =
    # 7-day forecast
    # + safety stock
    # + emergency buffer
    # ---------------------------------------------------------

    latest_forecasts["recommended_target_stock"] = (
        latest_forecasts["forecasted_7_day_demand"]
        + latest_forecasts["safety_stock"]
        + latest_forecasts["emergency_buffer"]
    )


    # ---------------------------------------------------------
    # 9. Current inventory
    # ---------------------------------------------------------

    latest_forecasts["current_stock"] = (
        latest_forecasts["closing_stock"]
    )


    # ---------------------------------------------------------
    # 10. Calculate stock gap
    #
    # Positive = additional inventory needed
    # Negative = inventory above target
    # ---------------------------------------------------------

    latest_forecasts["stock_gap"] = (
        latest_forecasts["recommended_target_stock"]
        - latest_forecasts["current_stock"]
    )


    # ---------------------------------------------------------
    # 11. Calculate current stock coverage
    # ---------------------------------------------------------

    latest_forecasts[
        "current_stock_coverage_days"
    ] = np.where(
        latest_forecasts["forecasted_daily_demand"] > 0,

        latest_forecasts["current_stock"]
        / latest_forecasts["forecasted_daily_demand"],

        0
    )


    # ---------------------------------------------------------
    # 12. Determine recommendation
    # ---------------------------------------------------------

    def determine_recommendation(row):

        target = row["recommended_target_stock"]
        current = row["current_stock"]

        if current <= 0:
            return "CRITICAL_REPLENISH"

        if current < target * REORDER_THRESHOLD_RATIO:
            return "REPLENISH"

        if current > target * 1.50:
            return "SURPLUS"

        if current > target:
            return "HOLD_SURPLUS"

        return "HOLD"


    latest_forecasts["recommendation_type"] = (
        latest_forecasts.apply(
            determine_recommendation,
            axis=1
        )
    )


    # ---------------------------------------------------------
    # 13. Recommended replenishment quantity
    # ---------------------------------------------------------

    latest_forecasts[
        "recommended_replenishment"
    ] = (
        np.maximum(
            np.ceil(
                latest_forecasts["stock_gap"]
            ),
            0
        )
    ).astype(int)


    # ---------------------------------------------------------
    # 14. Create final optimization table
    # ---------------------------------------------------------

    results = latest_forecasts[
        [
            "date",
            "hospital_id",
            "blood_group",

            "forecasted_daily_demand",
            "forecasted_7_day_demand",

            "safety_stock",
            "emergency_buffer",

            "recommended_target_stock",
            "current_stock",

            "current_stock_coverage_days",

            "stock_gap",
            "recommended_replenishment",

            "recommendation_type",
        ]
    ].copy()


    # ---------------------------------------------------------
    # 15. Round numerical values
    # ---------------------------------------------------------

    numeric_columns = [
        "forecasted_daily_demand",
        "forecasted_7_day_demand",
        "safety_stock",
        "emergency_buffer",
        "recommended_target_stock",
        "current_stock_coverage_days",
        "stock_gap",
    ]

    results[numeric_columns] = (
        results[numeric_columns]
        .round(2)
    )


    # ---------------------------------------------------------
    # 16. Display summary
    # ---------------------------------------------------------

    print()
    print("=" * 70)
    print("HERA INVENTORY OPTIMIZATION")
    print("=" * 70)

    print(
        f"Forecast horizon       : "
        f"{FORECAST_HORIZON_DAYS} days"
    )

    print(
        f"Safety stock            : "
        f"{SAFETY_STOCK_DAYS} days"
    )

    print(
        f"Emergency buffer        : "
        f"{EMERGENCY_BUFFER_DAYS} day"
    )

    print(
        f"Hospital × Blood Groups : "
        f"{len(results)}"
    )

    print("=" * 70)


    # ---------------------------------------------------------
    # 17. Recommendation summary
    # ---------------------------------------------------------

    print()
    print("Recommendation Summary")
    print("----------------------")

    recommendation_counts = (
        results["recommendation_type"]
        .value_counts()
    )

    print(
        recommendation_counts.to_string()
    )


    # ---------------------------------------------------------
    # 18. Replenishment cases
    # ---------------------------------------------------------

    action_required = results[
        results["recommendation_type"].isin(
            [
                "CRITICAL_REPLENISH",
                "REPLENISH"
            ]
        )
    ].copy()

    print()
    print("Cases Requiring Replenishment")
    print("-----------------------------")

    if action_required.empty:

        print(
            "No replenishment cases identified."
        )

    else:

        print(
            action_required.to_string(
                index=False
            )
        )


    # ---------------------------------------------------------
    # 19. Surplus cases
    # ---------------------------------------------------------

    surplus = results[
        results["recommendation_type"].isin(
            [
                "SURPLUS",
                "HOLD_SURPLUS"
            ]
        )
    ].copy()

    print()
    print("Surplus Inventory Cases")
    print("-----------------------")

    if surplus.empty:

        print(
            "No significant surplus cases identified."
        )

    else:

        print(
            surplus.to_string(
                index=False
            )
        )


    # ---------------------------------------------------------
    # 20. Full optimization table
    # ---------------------------------------------------------

    print()
    print("Full Optimization Results")
    print("-------------------------")

    print(
        results.to_string(
            index=False
        )
    )


if __name__ == "__main__":
    main()