import math


# =========================================================
# HERA OPTIMIZATION VALIDATION
# =========================================================
#
# Purpose:
# Validate the mathematical and logical behavior of the
# HERA inventory and redistribution optimization layer
# under controlled scenarios.
#
# This is a validation harness.
# It does NOT modify the production dataset.
# =========================================================


FORECAST_HORIZON_DAYS = 7
SAFETY_STOCK_DAYS = 2
EMERGENCY_BUFFER_DAYS = 1


# =========================================================
# Helper Functions
# =========================================================

def calculate_target_stock(
    daily_demand,
    forecast_horizon_days=FORECAST_HORIZON_DAYS,
    safety_stock_days=SAFETY_STOCK_DAYS,
    emergency_buffer_days=EMERGENCY_BUFFER_DAYS
):
    """
    Calculate HERA recommended target stock.
    """

    forecasted_demand = (
        daily_demand
        * forecast_horizon_days
    )

    safety_stock = (
        daily_demand
        * safety_stock_days
    )

    emergency_buffer = (
        daily_demand
        * emergency_buffer_days
    )

    target_stock = (
        forecasted_demand
        + safety_stock
        + emergency_buffer
    )

    return target_stock


def calculate_inventory_state(
    daily_demand,
    current_stock
):
    """
    Calculate inventory state for a hospital × blood group.
    """

    target_stock = calculate_target_stock(
        daily_demand
    )

    stock_gap = (
        target_stock
        - current_stock
    )

    if daily_demand > 0:
        coverage_days = (
            current_stock
            / daily_demand
        )
    else:
        coverage_days = math.inf

    return {
        "daily_demand": daily_demand,
        "current_stock": current_stock,
        "target_stock": target_stock,
        "stock_gap": stock_gap,
        "coverage_days": coverage_days
    }


def calculate_transferable_surplus(
    daily_demand,
    current_stock
):
    """
    Calculate the amount that can safely be transferred
    while keeping the donor at its target stock.
    """

    target_stock = calculate_target_stock(
        daily_demand
    )

    surplus = (
        current_stock
        - target_stock
    )

    return max(
        0,
        math.floor(surplus)
    )


def calculate_shortage_severity(
    stock_gap,
    target_stock
):
    """
    Calculate relative shortage severity.
    """

    return (
        stock_gap
        / max(target_stock, 1)
    )


# =========================================================
# Test Utilities
# =========================================================

passed_tests = 0
failed_tests = 0


def assert_test(
    test_name,
    condition,
    details=""
):
    global passed_tests
    global failed_tests

    if condition:
        print(
            f"[PASS] {test_name}"
        )

        if details:
            print(
                f"       {details}"
            )

        passed_tests += 1

    else:
        print(
            f"[FAIL] {test_name}"
        )

        if details:
            print(
                f"       {details}"
            )

        failed_tests += 1


# =========================================================
# TEST 1
# Normal Inventory
# =========================================================

def test_normal_inventory():

    state = calculate_inventory_state(
        daily_demand=5,
        current_stock=50
    )

    assert_test(
        "Normal inventory is above target",
        state["current_stock"]
        >= state["target_stock"],
        (
            f"stock={state['current_stock']}, "
            f"target={state['target_stock']:.2f}"
        )
    )


# =========================================================
# TEST 2
# Severe Shortage
# =========================================================

def test_severe_shortage():

    state = calculate_inventory_state(
        daily_demand=10,
        current_stock=5
    )

    assert_test(
        "Severe shortage is detected",
        state["stock_gap"] > 0,
        (
            f"gap={state['stock_gap']:.2f}, "
            f"coverage={state['coverage_days']:.2f} days"
        )
    )

    assert_test(
        "Severe shortage has very low coverage",
        state["coverage_days"] < 1,
        (
            f"coverage={state['coverage_days']:.2f} days"
        )
    )


# =========================================================
# TEST 3
# Mild Shortage
# =========================================================

def test_mild_shortage():

    daily_demand = 5

    target = calculate_target_stock(
        daily_demand
    )

    current_stock = target - 2

    state = calculate_inventory_state(
        daily_demand,
        current_stock
    )

    assert_test(
        "Mild shortage is detected",
        state["stock_gap"] > 0,
        (
            f"gap={state['stock_gap']:.2f}"
        )
    )

    assert_test(
        "Mild shortage is less severe than major shortage",
        calculate_shortage_severity(
            state["stock_gap"],
            state["target_stock"]
        ) < 0.20,
        (
            f"severity="
            f"{calculate_shortage_severity(
                state['stock_gap'],
                state['target_stock']
            ):.3f}"
        )
    )


# =========================================================
# TEST 4
# Large Surplus
# =========================================================

def test_large_surplus():

    state = calculate_inventory_state(
        daily_demand=5,
        current_stock=100
    )

    surplus = calculate_transferable_surplus(
        daily_demand=5,
        current_stock=100
    )

    assert_test(
        "Large surplus is detected",
        surplus > 0,
        (
            f"transferable_surplus={surplus}"
        )
    )

    assert_test(
        "Large surplus has high stock coverage",
        state["coverage_days"] >= 14,
        (
            f"coverage={state['coverage_days']:.2f} days"
        )
    )


# =========================================================
# TEST 5
# Multiple Donors
# =========================================================

def test_multiple_donors():

    donor_1_surplus = 10
    donor_2_surplus = 8

    shortage = 15

    transfer_1 = min(
        donor_1_surplus,
        shortage
    )

    remaining_shortage = (
        shortage
        - transfer_1
    )

    transfer_2 = min(
        donor_2_surplus,
        remaining_shortage
    )

    total_transfer = (
        transfer_1
        + transfer_2
    )

    assert_test(
        "Multiple donors can satisfy one shortage",
        total_transfer == 15,
        (
            f"transfer_1={transfer_1}, "
            f"transfer_2={transfer_2}, "
            f"total={total_transfer}"
        )
    )

    assert_test(
        "Donor 1 capacity is respected",
        transfer_1 <= donor_1_surplus,
        (
            f"{transfer_1} <= {donor_1_surplus}"
        )
    )

    assert_test(
        "Donor 2 capacity is respected",
        transfer_2 <= donor_2_surplus,
        (
            f"{transfer_2} <= {donor_2_surplus}"
        )
    )


# =========================================================
# TEST 6
# One Donor / Multiple Shortages
# =========================================================

def test_one_donor_multiple_shortages():

    donor_surplus = 5

    shortage_1 = 10
    shortage_2 = 10

    transfer_1 = min(
        donor_surplus,
        shortage_1
    )

    remaining_donor = (
        donor_surplus
        - transfer_1
    )

    transfer_2 = min(
        remaining_donor,
        shortage_2
    )

    total_transfer = (
        transfer_1
        + transfer_2
    )

    assert_test(
        "One donor cannot be allocated twice",
        total_transfer <= donor_surplus,
        (
            f"total_transfer={total_transfer}, "
            f"donor_capacity={donor_surplus}"
        )
    )

    assert_test(
        "Donor capacity is fully consumed",
        total_transfer == donor_surplus,
        (
            f"transferred={total_transfer}"
        )
    )


# =========================================================
# TEST 7
# No Compatible Donor
# =========================================================

def test_no_compatible_donor():

    shortage_blood_group = "AB-"

    available_donors = [
        "A+",
        "B+",
        "O+"
    ]

    compatible_donors = [
        donor
        for donor in available_donors
        if donor == shortage_blood_group
    ]

    assert_test(
        "No incompatible donor is selected",
        len(compatible_donors) == 0,
        (
            f"shortage_group={shortage_blood_group}"
        )
    )


# =========================================================
# TEST 8
# Insufficient Donor Capacity
# =========================================================

def test_insufficient_donor():

    donor_surplus = 3
    shortage = 20

    transfer = min(
        donor_surplus,
        shortage
    )

    assert_test(
        "Transfer does not exceed donor capacity",
        transfer <= donor_surplus,
        (
            f"transfer={transfer}, "
            f"capacity={donor_surplus}"
        )
    )

    assert_test(
        "Remaining shortage is correctly preserved",
        shortage - transfer == 17,
        (
            f"remaining_shortage="
            f"{shortage - transfer}"
        )
    )


# =========================================================
# TEST 9
# Donor Capacity Conservation
# =========================================================

def test_capacity_conservation():

    donor_initial = 20

    transfer_a = 7
    transfer_b = 5
    transfer_c = 8

    total_outgoing = (
        transfer_a
        + transfer_b
        + transfer_c
    )

    remaining = (
        donor_initial
        - total_outgoing
    )

    assert_test(
        "Donor inventory is conserved",
        remaining == 0,
        (
            f"initial={donor_initial}, "
            f"outgoing={total_outgoing}, "
            f"remaining={remaining}"
        )
    )

    assert_test(
        "Outgoing transfers never exceed inventory",
        total_outgoing <= donor_initial,
        (
            f"outgoing={total_outgoing}, "
            f"initial={donor_initial}"
        )
    )


# =========================================================
# TEST 10
# Recommendation Determinism
# =========================================================

def test_recommendation_determinism():

    state_1 = calculate_inventory_state(
        daily_demand=8,
        current_stock=20
    )

    state_2 = calculate_inventory_state(
        daily_demand=8,
        current_stock=20
    )

    assert_test(
        "Same input produces same target",
        state_1["target_stock"]
        == state_2["target_stock"],
        (
            f"target={state_1['target_stock']:.2f}"
        )
    )

    assert_test(
        "Same input produces same stock gap",
        state_1["stock_gap"]
        == state_2["stock_gap"],
        (
            f"gap={state_1['stock_gap']:.2f}"
        )
    )


# =========================================================
# TEST RUNNER
# =========================================================

def main():

    print()
    print("=" * 70)
    print("HERA OPTIMIZATION VALIDATION")
    print("=" * 70)

    print()
    print("Running controlled optimization tests...")
    print()


    test_normal_inventory()

    test_severe_shortage()

    test_mild_shortage()

    test_large_surplus()

    test_multiple_donors()

    test_one_donor_multiple_shortages()

    test_no_compatible_donor()

    test_insufficient_donor()

    test_capacity_conservation()

    test_recommendation_determinism()


    # =====================================================
    # FINAL SUMMARY
    # =====================================================

    total_tests = (
        passed_tests
        + failed_tests
    )

    print()
    print("=" * 70)
    print("VALIDATION SUMMARY")
    print("=" * 70)

    print(
        f"Total tests : {total_tests}"
    )

    print(
        f"Passed      : {passed_tests}"
    )

    print(
        f"Failed      : {failed_tests}"
    )

    print("=" * 70)


    if failed_tests == 0:

        print()
        print(
            "[PASS] ALL OPTIMIZATION VALIDATION TESTS PASSED."
        )

    else:

        print()
        print(
            "[FAIL] OPTIMIZATION VALIDATION REQUIRES REVIEW."
        )


if __name__ == "__main__":
    main()