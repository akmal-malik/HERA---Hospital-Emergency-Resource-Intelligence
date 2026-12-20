#ifndef BLOOD_BANK_MANAGER_H
#define BLOOD_BANK_MANAGER_H

#include "BloodUnit.h"

#include <queue>
#include <string>
#include <unordered_map>
#include <vector>

class BloodBankManager {
private:

    // One FEFO priority queue for each blood group.
    //
    // Example:
    //
    // O+  → [earliest expiry, ..., latest expiry]
    // A+  → [earliest expiry, ..., latest expiry]
    //
    using BloodQueue = std::priority_queue<
        BloodUnit,
        std::vector<BloodUnit>,
        CompareBloodUnits
    >;

    // Blood group → FEFO queue
    std::unordered_map<std::string, BloodQueue> inventory;

    // Used to prevent duplicate blood-unit IDs.
    std::unordered_map<std::string, std::string> unitLocation;

public:

    BloodBankManager();

    // ==============================
    // INVENTORY OPERATIONS
    // ==============================

    bool addUnit(const BloodUnit& unit);

    bool removeUnit(const std::string& unitId);


    // Select the earliest-expiring unit without removing it.
bool selectBlood(
    const std::string& bloodGroup,
    BloodUnit& selectedUnit
) const;

    // Request one blood unit from a specific blood group.
    // FEFO determines which unit is allocated.
    bool requestBlood(
        const std::string& bloodGroup,
        BloodUnit& allocatedUnit
    );

    // ==============================
    // SEARCH
    // ==============================

    bool searchUnit(
        const std::string& unitId,
        BloodUnit& foundUnit
    ) const;

    // Load a list of blood units into the inventory.
    bool loadUnits(const std::vector<BloodUnit>& units);

    // ==============================
    // STATISTICS
    // ==============================

    int getTotalUnits() const;

    int getBloodGroupCount(
        const std::string& bloodGroup
    ) const;

    // ==============================
    // DISPLAY
    // ==============================

    void displayInventory() const;

    void displayBloodGroup(
        const std::string& bloodGroup
    ) const;

    // ==============================
    // VALIDATION
    // ==============================

    bool bloodGroupExists(
        const std::string& bloodGroup
    ) const;

    bool unitExists(
        const std::string& unitId
    ) const;
};

#endif