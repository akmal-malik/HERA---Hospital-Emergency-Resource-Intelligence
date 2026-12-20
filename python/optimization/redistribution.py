import pandas as pd
import numpy as np


INPUT_FILE = "data/processed/blood_bank_history_2025_processed.csv"


# =========================================================
# HERA REDISTRIBUTION CONFIGURATION
# =========================================================

FORECAST_HORIZON_DAYS = 7

SAFETY_STOCK_DAYS = 2

EMERGENCY_BUFFER_DAYS = 1

SURPLUS_COVERAGE_DAYS = 14

MIN_TRANSFER_QUANTITY = 1

MAX_TRANSFER_QUANTITY = 20


def main():

    # =====================================================
    # 1. LOAD PROCESSED DATASET
    # =====================================================

    df = pd.read_csv(INPUT_FILE)

    df["date"] = pd.to_datetime(df["date"])

    df = (
        df
        .sort_values(
            [
                "hospital_id",
                "blood_group",
                "date"
            ]
        )
        .reset_index(drop=True)
    )

    print(
        f"Dataset loaded: {len(df):,} records"
    )


    # =====================================================
    # 2. CALCULATE LEAKAGE-SAFE DAILY FORECAST
    #
    # Previous 7 days only.
    # The current day's demand is excluded.
    # =====================================================

    df["daily_forecast"] = (
        df
        .groupby(
            [
                "hospital_id",
                "blood_group"
            ]
        )["units_requested"]
        .transform(
            lambda series:
            series
            .shift(1)
            .rolling(
                window=7,
                min_periods=1
            )
            .mean()
        )
    )


    # =====================================================
    # 3. GET LATEST STATE
    #
    # One latest record for every:
    #
    # Hospital × Blood Group
    # =====================================================

    latest = (
        df
        .sort_values("date")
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


    # =====================================================
    # 4. CALCULATE FORECAST AND TARGET STOCK
    # =====================================================

    latest["forecasted_daily_demand"] = (
        latest["daily_forecast"]
    )

    latest["forecasted_7_day_demand"] = (
        latest["forecasted_daily_demand"]
        * FORECAST_HORIZON_DAYS
    )

    latest["safety_stock"] = (
        latest["forecasted_daily_demand"]
        * SAFETY_STOCK_DAYS
    )

    latest["emergency_buffer"] = (
        latest["forecasted_daily_demand"]
        * EMERGENCY_BUFFER_DAYS
    )

    latest["recommended_target_stock"] = (
        latest["forecasted_7_day_demand"]
        + latest["safety_stock"]
        + latest["emergency_buffer"]
    )


    # =====================================================
    # 5. CURRENT STOCK
    # =====================================================

    latest["current_stock"] = (
        latest["closing_stock"]
    )


    # =====================================================
    # 6. STOCK COVERAGE
    #
    # How many days current stock can cover expected demand.
    # =====================================================

    latest["stock_coverage_days"] = np.where(
        latest["forecasted_daily_demand"] > 0,

        latest["current_stock"]
        / latest["forecasted_daily_demand"],

        np.inf
    )


    # =====================================================
    # 7. STOCK GAP
    #
    # Positive = shortage
    # Negative = surplus
    # =====================================================

    latest["stock_gap"] = (
        latest["recommended_target_stock"]
        - latest["current_stock"]
    )


    # =====================================================
    # 8. IDENTIFY SHORTAGE HOSPITALS
    # =====================================================

    shortage_hospitals = (
        latest[
            latest["stock_gap"] > 0
        ]
        .copy()
    )


    # =====================================================
    # 9. IDENTIFY SURPLUS HOSPITALS
    #
    # A hospital is considered a redistribution donor when:
    #
    # - It has at least 14 days of stock coverage
    # - Its current stock is above its target
    # =====================================================

    surplus_hospitals = (
        latest[
            (
                latest["stock_coverage_days"]
                >= SURPLUS_COVERAGE_DAYS
            )
            &
            (
                latest["current_stock"]
                > latest["recommended_target_stock"]
            )
        ]
        .copy()
    )


    # =====================================================
    # 10. CALCULATE TRANSFERABLE SURPLUS
    #
    # This is the maximum quantity that can be transferred
    # while keeping the donor at its recommended target.
    # =====================================================

    surplus_hospitals["transferable_surplus"] = (
        surplus_hospitals["current_stock"]
        - surplus_hospitals["recommended_target_stock"]
    )

    surplus_hospitals["remaining_surplus"] = (
        np.floor(
            surplus_hospitals["transferable_surplus"]
        )
        .astype(int)
    )


    # =====================================================
    # SYSTEM SUMMARY
    # =====================================================

    print()
    print("=" * 70)
    print("HERA INTER-HOSPITAL REDISTRIBUTION INTELLIGENCE")
    print("=" * 70)

    print(
        f"Shortage hospital × blood groups : "
        f"{len(shortage_hospitals)}"
    )

    print(
        f"Surplus hospital × blood groups  : "
        f"{len(surplus_hospitals)}"
    )

    print("=" * 70)


    # =====================================================
    # 11. CALCULATE SHORTAGE SEVERITY
    #
    # Severity:
    #
    #     Stock Gap
    #     ----------
    #     Target Stock
    #
    # Example:
    #
    # Target = 30
    # Current = 2
    # Gap = 28
    #
    # Severity = 28 / 30 = 0.933
    #
    # Higher severity = more critical shortage.
    # =====================================================

    shortage_hospitals["shortage_severity"] = (
        shortage_hospitals["stock_gap"]
        /
        shortage_hospitals[
            "recommended_target_stock"
        ].clip(lower=1)
    )


    # =====================================================
    # 12. PRIORITIZE SHORTAGES
    #
    # Most critical shortages are handled first.
    #
    # This is important because donor inventory is limited.
    # =====================================================

    shortage_hospitals = (
        shortage_hospitals
        .sort_values(
            [
                "shortage_severity",
                "stock_gap"
            ],
            ascending=[
                False,
                False
            ]
        )
        .reset_index(drop=True)
    )


    # =====================================================
    # 13. DISPLAY PRIORITIZED SHORTAGES
    # =====================================================

    print()
    print("Prioritized Shortages")
    print("---------------------")

    shortage_display = (
        shortage_hospitals[
            [
                "hospital_id",
                "blood_group",
                "current_stock",
                "recommended_target_stock",
                "stock_gap",
                "stock_coverage_days",
                "shortage_severity"
            ]
        ]
        .copy()
    )

    shortage_display["shortage_severity"] = (
        shortage_display["shortage_severity"]
        .round(3)
    )

    shortage_display["stock_coverage_days"] = (
        shortage_display["stock_coverage_days"]
        .round(2)
    )

    shortage_display["stock_gap"] = (
        shortage_display["stock_gap"]
        .round(2)
    )

    shortage_display["recommended_target_stock"] = (
        shortage_display["recommended_target_stock"]
        .round(2)
    )

    print(
        shortage_display.to_string(
            index=False
        )
    )


    # =====================================================
    # 14. GENERATE REDISTRIBUTION RECOMMENDATIONS
    # =====================================================

    recommendations = []


    for _, shortage in shortage_hospitals.iterrows():

        blood_group = (
            shortage["blood_group"]
        )

        destination_hospital = (
            shortage["hospital_id"]
        )

        shortage_amount = (
            shortage["stock_gap"]
        )

        remaining_need = (
            shortage_amount
        )


        # =================================================
        # FIND VALID DONORS
        #
        # Donor must:
        #
        # - Have the same blood group
        # - Be a different hospital
        # - Still have transferable capacity
        # =================================================

        donors = surplus_hospitals[
            (
                surplus_hospitals["blood_group"]
                == blood_group
            )
            &
            (
                surplus_hospitals["hospital_id"]
                != destination_hospital
            )
            &
            (
                surplus_hospitals["remaining_surplus"]
                >= MIN_TRANSFER_QUANTITY
            )
        ].copy()


        if donors.empty:
            continue


        # =================================================
        # RANK DONORS
        #
        # Prefer donors with:
        #
        # 1. More stock coverage
        # 2. More remaining surplus
        # =================================================

        donors = (
            donors
            .sort_values(
                [
                    "stock_coverage_days",
                    "remaining_surplus"
                ],
                ascending=[
                    False,
                    False
                ]
            )
        )


        # =================================================
        # 15. ALLOCATE DONOR SURPLUS
        # =================================================

        for donor_index, donor in donors.iterrows():

            if remaining_need <= 0:
                break


            # -------------------------------------------------
            # IMPORTANT:
            #
            # Read the donor's CURRENT remaining capacity.
            #
            # This prevents the same inventory from being
            # recommended to multiple hospitals.
            # -------------------------------------------------

            available_surplus = (
                surplus_hospitals
                .loc[
                    donor_index,
                    "remaining_surplus"
                ]
            )


            if (
                available_surplus
                < MIN_TRANSFER_QUANTITY
            ):
                continue


            # -------------------------------------------------
            # Determine transfer quantity
            # -------------------------------------------------

            transferable = min(
                available_surplus,
                remaining_need,
                MAX_TRANSFER_QUANTITY
            )


            transferable = int(
                np.floor(
                    transferable
                )
            )


            if (
                transferable
                < MIN_TRANSFER_QUANTITY
            ):
                continue


            # =================================================
            # 16. CALCULATE PRIORITY SCORE
            # =================================================

            shortage_severity = (
                shortage["shortage_severity"]
            )


            donor_surplus_ratio = (
                donor[
                    "transferable_surplus"
                ]
                /
                max(
                    donor[
                        "recommended_target_stock"
                    ],
                    1
                )
            )


            priority_score = (
                0.60
                * shortage_severity
            ) + (
                0.40
                * donor_surplus_ratio
            )


            # =================================================
            # 17. GENERATE EXPLANATION
            # =================================================

            reason = (
                f"{blood_group} shortage at hospital "
                f"{int(destination_hospital)}; "
                f"shortage severity "
                f"{shortage_severity:.3f}. "
                f"Donor hospital "
                f"{int(donor['hospital_id'])} has "
                f"{donor['stock_coverage_days']:.1f} "
                f"days of coverage."
            )


            # =================================================
            # 18. SAVE RECOMMENDATION
            # =================================================

            recommendations.append(
                {
                    "source_hospital_id":
                        int(
                            donor["hospital_id"]
                        ),

                    "destination_hospital_id":
                        int(
                            destination_hospital
                        ),

                    "blood_group":
                        blood_group,

                    "recommended_units":
                        transferable,

                    "priority_score":
                        round(
                            priority_score,
                            3
                        ),

                    "shortage_severity":
                        round(
                            shortage_severity,
                            3
                        ),

                    "source_stock":
                        int(
                            donor["current_stock"]
                        ),

                    "source_coverage_days":
                        round(
                            donor[
                                "stock_coverage_days"
                            ],
                            2
                        ),

                    "destination_stock":
                        int(
                            shortage[
                                "current_stock"
                            ]
                        ),

                    "destination_coverage_days":
                        round(
                            shortage[
                                "stock_coverage_days"
                            ],
                            2
                        ),

                    "destination_stock_gap":
                        round(
                            shortage_amount,
                            2
                        ),

                    "reason":
                        reason,
                }
            )


            # =================================================
            # 19. CONSUME DONOR CAPACITY
            #
            # This is the critical capacity fix.
            # =================================================

            surplus_hospitals.loc[
                donor_index,
                "remaining_surplus"
            ] -= transferable


            # =================================================
            # 20. REDUCE DESTINATION NEED
            # =================================================

            remaining_need -= transferable


    # =====================================================
    # 21. CREATE RECOMMENDATION DATAFRAME
    # =====================================================

    recommendations_df = (
        pd.DataFrame(
            recommendations
        )
    )


    print()
    print("Redistribution Recommendations")
    print("------------------------------")


    # =====================================================
    # NO RECOMMENDATIONS
    # =====================================================

    if recommendations_df.empty:

        print(
            "No valid inter-hospital redistribution "
            "recommendations identified."
        )

        return


    # =====================================================
    # 22. SORT FINAL RECOMMENDATIONS
    # =====================================================

    recommendations_df = (
        recommendations_df
        .sort_values(
            [
                "priority_score",
                "shortage_severity"
            ],
            ascending=[
                False,
                False
            ]
        )
        .reset_index(drop=True)
    )


    # =====================================================
    # 23. DISPLAY RECOMMENDATIONS
    # =====================================================

    print(
        recommendations_df.to_string(
            index=False
        )
    )


    # =====================================================
    # 24. SUMMARY
    # =====================================================

    print()
    print("=" * 70)
    print("REDISTRIBUTION SUMMARY")
    print("=" * 70)

    print(
        f"Recommendations generated : "
        f"{len(recommendations_df)}"
    )

    print(
        f"Total units recommended    : "
        f"{recommendations_df['recommended_units'].sum()}"
    )

    print(
        f"Highest priority score     : "
        f"{recommendations_df['priority_score'].max():.3f}"
    )

    print("=" * 70)


    # =====================================================
    # 25. BLOOD GROUP SUMMARY
    # =====================================================

    print()
    print("Recommended Transfers by Blood Group")
    print("-------------------------------------")

    blood_group_summary = (
        recommendations_df
        .groupby(
            "blood_group"
        )["recommended_units"]
        .sum()
        .sort_values(
            ascending=False
        )
    )

    print(
        blood_group_summary.to_string()
    )


    # =====================================================
    # 26. SOURCE HOSPITAL SUMMARY
    # =====================================================

    print()
    print("Units Sent by Source Hospital")
    print("------------------------------")

    source_summary = (
        recommendations_df
        .groupby(
            "source_hospital_id"
        )["recommended_units"]
        .sum()
        .sort_values(
            ascending=False
        )
    )

    print(
        source_summary.to_string()
    )


    # =====================================================
    # 27. DESTINATION HOSPITAL SUMMARY
    # =====================================================

    print()
    print("Units Received by Destination Hospital")
    print("---------------------------------------")

    destination_summary = (
        recommendations_df
        .groupby(
            "destination_hospital_id"
        )["recommended_units"]
        .sum()
        .sort_values(
            ascending=False
        )
    )

    print(
        destination_summary.to_string()
    )


    # =====================================================
    # 28. DONOR CAPACITY VALIDATION
    #
    # Verify that total recommended transfers from each
    # donor never exceed its original transferable surplus.
    # =====================================================

    print()
    print("Donor Capacity Validation")
    print("--------------------------")

    validation_passed = True


    for _, donor in surplus_hospitals.iterrows():

        donor_id = (
            donor["hospital_id"]
        )

        blood_group = (
            donor["blood_group"]
        )

        original_surplus = (
            donor["transferable_surplus"]
        )


        transferred = (
            recommendations_df[
                (
                    recommendations_df[
                        "source_hospital_id"
                    ]
                    == donor_id
                )
                &
                (
                    recommendations_df[
                        "blood_group"
                    ]
                    == blood_group
                )
            ]["recommended_units"]
            .sum()
        )


        if transferred <= original_surplus:

            print(
                f"[PASS] Hospital "
                f"{int(donor_id)} "
                f"{blood_group}: "
                f"{transferred} transferred / "
                f"{original_surplus:.2f} available"
            )

        else:

            print(
                f"[FAIL] Hospital "
                f"{int(donor_id)} "
                f"{blood_group}: "
                f"{transferred} transferred / "
                f"{original_surplus:.2f} available"
            )

            validation_passed = False


    # =====================================================
    # 29. FINAL VALIDATION STATUS
    # =====================================================

    print()

    if validation_passed:

        print(
            "[PASS] All donor-capacity constraints satisfied."
        )

    else:

        print(
            "[FAIL] One or more donor-capacity constraints "
            "were violated."
        )


if __name__ == "__main__":
    main()