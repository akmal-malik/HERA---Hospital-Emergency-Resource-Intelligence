#include "../include/BloodBankManager.h"
#include <cassert>
#include <iostream>

int main() {

    BloodBankManager manager;

    std::cout << "\n========================================\n";
    std::cout << "   HERA Blood Bank Unit Tests\n";
    std::cout << "========================================\n";

    // --------------------------------------------------
    // TEST 1: Add O+ blood units
    // --------------------------------------------------

    BloodUnit o1(
        "TEST-O001",
        1,
        7,
        "O+",
        "2026-10-01",
        "2026-10-20",
        "FRIDGE-01",
        "SHELF-A",
        1,
        "AVAILABLE",
        "DONOR-001"
    );

    BloodUnit o2(
        "TEST-O002",
        1,
        7,
        "O+",
        "2026-10-02",
        "2026-10-12",
        "FRIDGE-01",
        "SHELF-A",
        2,
        "AVAILABLE",
        "DONOR-002"
    );

    BloodUnit o3(
        "TEST-O003",
        1,
        7,
        "O+",
        "2026-10-05",
        "2026-11-05",
        "FRIDGE-01",
        "SHELF-A",
        3,
        "AVAILABLE",
        "DONOR-003"
    );

    assert(manager.addUnit(o1));
    assert(manager.addUnit(o2));
    assert(manager.addUnit(o3));

    std::cout << "[PASS] Adding blood units\n";


    // --------------------------------------------------
    // TEST 2: Check total inventory
    // --------------------------------------------------

    assert(manager.getTotalUnits() == 3);

    std::cout << "[PASS] Total inventory count\n";


    // --------------------------------------------------
    // TEST 3: Check blood-group count
    // --------------------------------------------------

    assert(manager.getBloodGroupCount("O+") == 3);

    std::cout << "[PASS] Blood group count\n";


    // --------------------------------------------------
    // TEST 4: Duplicate unit prevention
    // --------------------------------------------------

    BloodUnit duplicateUnit(
        "TEST-O001",
        1,
        7,
        "O+",
        "2026-10-10",
        "2026-11-10",
        "FRIDGE-02",
        "SHELF-B",
        1,
        "AVAILABLE",
        "DONOR-999"
    );

    assert(!manager.addUnit(duplicateUnit));

    // Inventory must still contain only 3 units.
    assert(manager.getTotalUnits() == 3);

    std::cout << "[PASS] Duplicate unit prevention\n";


    // --------------------------------------------------
    // TEST 5: Search for a unit
    // --------------------------------------------------

    BloodUnit foundUnit;

    assert(manager.searchUnit("TEST-O002", foundUnit));

    assert(foundUnit.getUnitId() == "TEST-O002");
    assert(foundUnit.getBloodGroup() == "O+");
    assert(foundUnit.getExpiryDate() == "2026-10-12");

    std::cout << "[PASS] Unit search\n";


    // --------------------------------------------------
    // TEST 6: FEFO allocation
    //
    // Earliest expiry:
    //
    // TEST-O002 -> 2026-10-12
    // TEST-O001 -> 2026-10-20
    // TEST-O003 -> 2026-11-05
    //
    // Therefore TEST-O002 must be allocated first.
    // --------------------------------------------------

    BloodUnit allocatedUnit;

    assert(manager.requestBlood("O+", allocatedUnit));

    assert(allocatedUnit.getUnitId() == "TEST-O002");

    std::cout << "[PASS] FEFO allocation\n";


    // --------------------------------------------------
    // TEST 7: Inventory reduced after allocation
    // --------------------------------------------------

    assert(manager.getTotalUnits() == 2);
    assert(manager.getBloodGroupCount("O+") == 2);

    std::cout << "[PASS] Inventory reduction after allocation\n";


    // --------------------------------------------------
    // TEST 8: Invalid blood group
    // --------------------------------------------------

    BloodUnit invalidAllocatedUnit;

    assert(!manager.requestBlood("INVALID", invalidAllocatedUnit));

    std::cout << "[PASS] Invalid blood group handling\n";


    // --------------------------------------------------
    // TEST 9: Remove unit
    // --------------------------------------------------

    assert(manager.removeUnit("TEST-O001"));

    assert(!manager.unitExists("TEST-O001"));
    assert(manager.getTotalUnits() == 1);

    std::cout << "[PASS] Unit removal\n";


    // --------------------------------------------------
    // TEST 10: Remove non-existing unit
    // --------------------------------------------------

    assert(!manager.removeUnit("DOES-NOT-EXIST"));

    std::cout << "[PASS] Non-existing unit handling\n";


    // --------------------------------------------------
    // TEST 11: Remaining unit
    // --------------------------------------------------

    assert(manager.unitExists("TEST-O003"));
    assert(manager.getBloodGroupCount("O+") == 1);

    std::cout << "[PASS] Remaining inventory validation\n";


    // --------------------------------------------------
    // FINAL RESULT
    // --------------------------------------------------

    std::cout << "\n========================================\n";
    std::cout << "   ALL TESTS PASSED SUCCESSFULLY\n";
    std::cout << "========================================\n";

    return 0;
}