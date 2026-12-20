import pandas as pd
import numpy as np

from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error


INPUT_FILE = "data/processed/blood_bank_history_2025_processed.csv"

TEST_START_DATE = "2025-12-02"


def calculate_mape(actual, predicted):
    """
    Calculate MAPE while ignoring zero-demand observations.
    """
    actual = np.array(actual)
    predicted = np.array(predicted)

    mask = actual != 0

    if mask.sum() == 0:
        return 0.0

    return np.mean(
        np.abs(
            (actual[mask] - predicted[mask])
            / actual[mask]
        )
    ) * 100


def main():

    # ---------------------------------------------------------
    # 1. Load processed dataset
    # ---------------------------------------------------------

    df = pd.read_csv(INPUT_FILE)

    df["date"] = pd.to_datetime(df["date"])

    df = df.sort_values(
        ["hospital_id", "blood_group", "date"]
    ).reset_index(drop=True)

    print(f"Dataset loaded: {len(df):,} records")


    # ---------------------------------------------------------
    # 2. Create leakage-safe demand lag features
    # ---------------------------------------------------------

    group_cols = [
        "hospital_id",
        "blood_group"
    ]

    df["lag_1_demand"] = (
        df.groupby(group_cols)["units_requested"]
        .shift(1)
    )

    df["lag_7_demand"] = (
        df.groupby(group_cols)["units_requested"]
        .shift(7)
    )

    df["lag_14_demand"] = (
        df.groupby(group_cols)["units_requested"]
        .shift(14)
    )

    df["lag_30_demand"] = (
        df.groupby(group_cols)["units_requested"]
        .shift(30)
    )


    # ---------------------------------------------------------
    # 3. Lag emergency ratio
    #
    # Current emergency_ratio depends on current demand,
    # therefore use only the previous day's value.
    # ---------------------------------------------------------

    df["lag_1_emergency_ratio"] = (
        df.groupby(group_cols)["emergency_ratio"]
        .shift(1)
    )


    # ---------------------------------------------------------
    # 4. Lag stock coverage
    #
    # Use previous day's stock coverage to avoid same-day
    # information leakage.
    # ---------------------------------------------------------

    df["lag_1_stock_coverage"] = (
        df.groupby(group_cols)["stock_coverage_days"]
        .shift(1)
    )


    # ---------------------------------------------------------
    # 5. Remove rows without sufficient historical data
    # ---------------------------------------------------------

    df_model = df.dropna(
        subset=[
            "lag_1_demand",
            "lag_7_demand",
            "lag_14_demand",
            "lag_30_demand",
            "lag_1_emergency_ratio",
            "lag_1_stock_coverage",
        ]
    ).copy()


    # ---------------------------------------------------------
    # 6. Preserve identifiers for final prediction output
    #
    # These columns are NOT used as model features.
    # ---------------------------------------------------------

    df_model["hospital_id_original"] = df_model["hospital_id"]
    df_model["blood_group_original"] = df_model["blood_group"]


    # ---------------------------------------------------------
    # 7. Encode day of week
    # ---------------------------------------------------------

    day_mapping = {
        "Monday": 0,
        "Tuesday": 1,
        "Wednesday": 2,
        "Thursday": 3,
        "Friday": 4,
        "Saturday": 5,
        "Sunday": 6,
    }

    df_model["day_of_week"] = (
        df_model["day_of_week"]
        .map(day_mapping)
    )


    # ---------------------------------------------------------
    # 8. One-hot encode hospital and blood group
    # ---------------------------------------------------------

    df_model = pd.get_dummies(
        df_model,
        columns=[
            "hospital_id",
            "blood_group"
        ],
        dtype=int
    )


    # ---------------------------------------------------------
    # 9. Explicitly select encoded categorical features
    #
    # IMPORTANT:
    # Do NOT use startswith("blood_group_") because that
    # would also accidentally include blood_group_original.
    # ---------------------------------------------------------

    hospital_features = [
        column
        for column in df_model.columns
        if column.startswith("hospital_id_")
        and column != "hospital_id_original"
    ]

    blood_group_features = [
        column
        for column in df_model.columns
        if column.startswith("blood_group_")
        and column != "blood_group_original"
    ]


    categorical_features = (
        hospital_features
        + blood_group_features
    )


    # ---------------------------------------------------------
    # 10. Final model features
    # ---------------------------------------------------------

    final_features = [
        "lag_1_demand",
        "lag_7_demand",
        "lag_14_demand",
        "lag_30_demand",

        "lag_1_emergency_ratio",
        "lag_1_stock_coverage",

        "rolling_7_day_demand",
        "rolling_30_day_demand",
        "demand_growth",

        "day_of_week",
        "month",
        "week_of_year",
    ] + categorical_features


    target_column = "units_requested"


    # ---------------------------------------------------------
    # 11. Safety check
    #
    # Make sure no object/string columns accidentally enter
    # the Random Forest.
    # ---------------------------------------------------------

    non_numeric_features = [
        column
        for column in final_features
        if not pd.api.types.is_numeric_dtype(
            df_model[column]
        )
    ]

    if non_numeric_features:
        raise ValueError(
            "Non-numeric model features detected: "
            + str(non_numeric_features)
        )


    # ---------------------------------------------------------
    # 12. Time-aware train/test split
    # ---------------------------------------------------------

    train = df_model[
        df_model["date"] < TEST_START_DATE
    ].copy()

    test = df_model[
        df_model["date"] >= TEST_START_DATE
    ].copy()


    X_train = train[final_features]
    y_train = train[target_column]

    X_test = test[final_features]
    y_test = test[target_column]


    print()
    print("Time-aware split")
    print("----------------")

    print(
        f"Training records : {len(train):,}"
    )

    print(
        f"Testing records  : {len(test):,}"
    )

    print(
        f"Training period  : "
        f"{train['date'].min().date()} → "
        f"{train['date'].max().date()}"
    )

    print(
        f"Testing period   : "
        f"{test['date'].min().date()} → "
        f"{test['date'].max().date()}"
    )


    # ---------------------------------------------------------
    # 13. Train Random Forest
    # ---------------------------------------------------------

    model = RandomForestRegressor(
        n_estimators=300,
        max_depth=12,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    )


    print()
    print("Training Random Forest...")


    model.fit(
        X_train,
        y_train
    )


    # ---------------------------------------------------------
    # 14. Generate predictions
    # ---------------------------------------------------------

    predictions = model.predict(
        X_test
    )

    predictions = np.maximum(
        predictions,
        0
    )


    # ---------------------------------------------------------
    # 15. Evaluate model
    # ---------------------------------------------------------

    mae = mean_absolute_error(
        y_test,
        predictions
    )

    rmse = np.sqrt(
        mean_squared_error(
            y_test,
            predictions
        )
    )

    mape = calculate_mape(
        y_test,
        predictions
    )


    # ---------------------------------------------------------
    # 16. Display results
    # ---------------------------------------------------------

    print()
    print("=" * 55)
    print("RANDOM FOREST FORECASTING RESULTS")
    print("=" * 55)

    print(
        f"MAE  : {mae:.4f}"
    )

    print(
        f"RMSE : {rmse:.4f}"
    )

    print(
        f"MAPE : {mape:.2f}%"
    )

    print("=" * 55)


    # ---------------------------------------------------------
    # 17. Compare against 7-Day Moving Average
    # ---------------------------------------------------------

    moving_average_mae = 1.8770
    moving_average_rmse = 2.5881

    mae_improvement = (
        (moving_average_mae - mae)
        / moving_average_mae
    ) * 100

    rmse_improvement = (
        (moving_average_rmse - rmse)
        / moving_average_rmse
    ) * 100


    print()
    print("Comparison with 7-Day Moving Average")
    print("-------------------------------------")

    print(
        f"MAE improvement  : "
        f"{mae_improvement:.2f}%"
    )

    print(
        f"RMSE improvement : "
        f"{rmse_improvement:.2f}%"
    )


    # ---------------------------------------------------------
    # 18. Feature importance
    # ---------------------------------------------------------

    importance = pd.DataFrame({
        "feature": final_features,
        "importance": model.feature_importances_
    })

    importance = importance.sort_values(
        "importance",
        ascending=False
    )


    print()
    print("Top 15 Feature Importances")
    print("---------------------------")

    print(
        importance.head(15).to_string(
            index=False
        )
    )


    # ---------------------------------------------------------
    # 19. Sample predictions
    # ---------------------------------------------------------

    results = test[
        [
            "date",
            "hospital_id_original",
            "blood_group_original",
            "units_requested",
        ]
    ].copy()

    results = results.rename(
        columns={
            "hospital_id_original": "hospital_id",
            "blood_group_original": "blood_group",
        }
    )

    results["predicted_demand"] = predictions


    print()
    print("Sample Predictions")
    print("------------------")

    print(
        results.head(15).to_string(
            index=False
        )
    )


if __name__ == "__main__":
    main()