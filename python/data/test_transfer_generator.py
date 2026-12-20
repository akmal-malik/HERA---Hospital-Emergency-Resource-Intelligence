
from python.data.generate_dataset import generate_transfer_candidates
from python.utils.config import (
    BLOOD_GROUP_FACTORS,
    HOSPITAL_PROFILES,
    MIN_TRANSFER_QUANTITY,
    MAX_TRANSFER_QUANTITY,
    TRANSFER_LOW_STOCK_THRESHOLD,
    TRANSFER_SURPLUS_THRESHOLD,
)


def run_test(name, inventory, expected_in=None, expected_out=None):
    transfers_in, transfers_out = generate_transfer_candidates(inventory)

    expected_in = expected_in or {}
    expected_out = expected_out or {}

    assert transfers_in == expected_in, (
        f"{name}: expected transfers_in={expected_in}, got {transfers_in}"
    )
    assert transfers_out == expected_out, (
        f"{name}: expected transfers_out={expected_out}, got {transfers_out}"
    )

    # Every transfer must be paired with an equal incoming/outgoing amount.
    assert sum(transfers_in.values()) == sum(transfers_out.values())

    # No transfer can exceed the donor's surplus above the protected threshold.
    for key, outgoing in transfers_out.items():
        assert outgoing <= max(
            0, inventory[key] - TRANSFER_SURPLUS_THRESHOLD
        ), f"{name}: donor capacity exceeded for {key}"

    # No recipient can receive more than needed to reach the low-stock threshold + 1.
    for key, incoming in transfers_in.items():
        allowed = max(
            0,
            TRANSFER_LOW_STOCK_THRESHOLD + 1 - inventory[key],
        )
        assert incoming <= allowed, (
            f"{name}: recipient allocation exceeded for {key}"
        )

    print(f"[PASS] {name}")


def main():
    if len(HOSPITAL_PROFILES) < 2:
        raise RuntimeError("Tests require at least two configured hospitals.")

    if "O+" not in BLOOD_GROUP_FACTORS:
        raise RuntimeError("Expected blood group O+ was not configured.")

    donor1 = min(HOSPITAL_PROFILES)
    donor2 = donor1 + 1 if donor1 + 1 in HOSPITAL_PROFILES else max(HOSPITAL_PROFILES)
    recipient1 = max(HOSPITAL_PROFILES)

    # Test 1: one donor and one recipient.
    inventory = {
        (hospital, group): 10
        for hospital in HOSPITAL_PROFILES
        for group in BLOOD_GROUP_FACTORS
    }
    inventory[(donor1, "O+")] = TRANSFER_SURPLUS_THRESHOLD + 5
    inventory[(recipient1, "O+")] = 0

    run_test(
        "Single donor supplies a shortage",
        inventory,
        expected_in={(recipient1, "O+"): 4},
        expected_out={(donor1, "O+"): 4},
    )

    # Test 2: donor capacity is not exceeded across multiple recipients.
    inventory = {
        (hospital, group): 10
        for hospital in HOSPITAL_PROFILES
        for group in BLOOD_GROUP_FACTORS
    }
    inventory[(donor1, "O+")] = TRANSFER_SURPLUS_THRESHOLD + 3
    inventory[(recipient1, "O+")] = 0

    run_test(
        "Donor transfers only its available surplus",
        inventory,
        expected_in={(recipient1, "O+"): 3},
        expected_out={(donor1, "O+"): 3},
    )

    # Test 3: no shortage means no transfers.
    inventory = {
        (hospital, group): 10
        for hospital in HOSPITAL_PROFILES
        for group in BLOOD_GROUP_FACTORS
    }
    inventory[(donor1, "O+")] = TRANSFER_SURPLUS_THRESHOLD + 5

    run_test(
        "No recipient shortage means no transfers",
        inventory,
    )

    # Test 4: no donor surplus means no transfers.
    inventory = {
        (hospital, group): 10
        for hospital in HOSPITAL_PROFILES
        for group in BLOOD_GROUP_FACTORS
    }
    inventory[(recipient1, "O+")] = 0

    run_test(
        "No donor surplus means no transfers",
        inventory,
    )

    # Test 5: only matching blood groups are transferred.
    inventory = {
        (hospital, group): 10
        for hospital in HOSPITAL_PROFILES
        for group in BLOOD_GROUP_FACTORS
    }
    inventory[(donor1, "A+")] = TRANSFER_SURPLUS_THRESHOLD + 5
    inventory[(recipient1, "O+")] = 0

    run_test(
        "No cross-blood-group transfer occurs",
        inventory,
    )

    print("\nAll direct transfer-generator tests passed.")


if __name__ == "__main__":
    main()
