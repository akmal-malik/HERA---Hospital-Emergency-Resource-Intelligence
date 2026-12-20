#include "../include/BloodBankManager.h"

#include <iostream>
#include <stdexcept>

// ==========================================
// CONSTRUCTOR
// ==========================================

BloodBankManager::BloodBankManager() {
    // Inventory starts empty.
}


// ==========================================
// ADD BLOOD UNIT
// ==========================================

bool BloodBankManager::addUnit(const BloodUnit& unit) {

    const std::string& unitId = unit.getUnitId();
    const std::string& bloodGroup = unit.getBloodGroup();

    // --------------------------------------
    // Validate Unit ID
    // --------------------------------------

    if (unitId.empty()) {
        std::cout << "Error: Unit ID cannot be empty.\n";
        return false;
    }

    // --------------------------------------
    // Prevent duplicate Unit IDs
    // --------------------------------------

    if (unitExists(unitId)) {
        std::cout << "Error: Unit ID "
                  << unitId
                  << " already exists.\n";

        return false;
    }

    // --------------------------------------
    // Validate Blood Group
    // --------------------------------------

    if (!bloodGroupExists(bloodGroup)) {
        std::cout << "Error: Invalid blood group: "
                  << bloodGroup
                  << "\n";

        return false;
    }

    // --------------------------------------
    // Validate Expiry Date
    // --------------------------------------

    if (unit.getExpiryDate().empty()) {
        std::cout << "Error: Expiry date cannot be empty.\n";
        return false;
    }

    // --------------------------------------
    // Add to FEFO queue
    // --------------------------------------

    inventory[bloodGroup].push(unit);

    // --------------------------------------
    // Store location/index information
    // --------------------------------------

    unitLocation[unitId] = bloodGroup;

    std::cout << "Blood unit "
              << unitId
              << " successfully added.\n";

    return true;
}


// ==========================================
// REMOVE BLOOD UNIT
// ==========================================

bool BloodBankManager::removeUnit(
    const std::string& unitId
) {

    if (!unitExists(unitId)) {
        std::cout << "Error: Blood unit "
                  << unitId
                  << " not found.\n";

        return false;
    }

    const std::string bloodGroup = unitLocation[unitId];

    /*
     * std::priority_queue does not provide direct
     * deletion of an arbitrary element.
     *
     * Therefore, we rebuild the queue while removing
     * the requested unit.
     */

    BloodQueue& oldQueue = inventory[bloodGroup];

    BloodQueue newQueue;

    while (!oldQueue.empty()) {

        BloodUnit current = oldQueue.top();

        oldQueue.pop();

        if (current.getUnitId() != unitId) {
            newQueue.push(current);
        }
    }

    oldQueue = std::move(newQueue);

    // Remove tracking information.
    unitLocation.erase(unitId);

    std::cout << "Blood unit "
              << unitId
              << " removed successfully.\n";

    return true;
}

bool BloodBankManager::selectBlood(
    const std::string& bloodGroup,
    BloodUnit& selectedUnit
) const {

    // Validate the blood group.
    if (!bloodGroupExists(bloodGroup)) {
        std::cout << "Error: Invalid blood group: "
                  << bloodGroup << "\n";
        return false;
    }

    // Find the inventory queue.
    auto iterator = inventory.find(bloodGroup);

    if (iterator == inventory.end() ||
        iterator->second.empty()) {
        std::cout << "No blood units available for "
                  << bloodGroup << ".\n";
        return false;
    }

    // Peek at the FEFO unit without removing it.
    selectedUnit = iterator->second.top();

    std::cout << "Selected blood unit using FEFO "
              << "(not yet removed from inventory):\n";

    selectedUnit.display();

    return true;
}


// ==========================================
// REQUEST BLOOD
// ==========================================

bool BloodBankManager::requestBlood(
    const std::string& bloodGroup,
    BloodUnit& allocatedUnit
) {

    // --------------------------------------
    // Validate blood group
    // --------------------------------------

    if (!bloodGroupExists(bloodGroup)) {

        std::cout << "Error: Invalid blood group: "
                  << bloodGroup
                  << "\n";

        return false;
    }

    // --------------------------------------
    // Check whether inventory exists
    // --------------------------------------

    auto iterator = inventory.find(bloodGroup);

    if (iterator == inventory.end()) {

        std::cout << "No inventory available for "
                  << bloodGroup
                  << ".\n";

        return false;
    }

    BloodQueue& queue = iterator->second;

    // --------------------------------------
    // Check whether queue is empty
    // --------------------------------------

    if (queue.empty()) {

        std::cout << "No blood units available for "
                  << bloodGroup
                  << ".\n";

        return false;
    }

    // --------------------------------------
    // FEFO ALLOCATION
    // --------------------------------------

    allocatedUnit = queue.top();

    queue.pop();

    // Remove from unit tracking.
    unitLocation.erase(
        allocatedUnit.getUnitId()
    );

    std::cout << "Blood unit allocated using FEFO:\n";

    allocatedUnit.display();

    return true;
}


// ==========================================
// SEARCH BLOOD UNIT
// ==========================================

bool BloodBankManager::searchUnit(
    const std::string& unitId,
    BloodUnit& foundUnit
) const {

    auto locationIterator =
        unitLocation.find(unitId);

    if (locationIterator == unitLocation.end()) {
        return false;
    }

    const std::string& bloodGroup =
        locationIterator->second;

    auto inventoryIterator =
        inventory.find(bloodGroup);

    if (inventoryIterator == inventory.end()) {
        return false;
    }

    /*
     * priority_queue does not provide direct search.
     *
     * We temporarily copy the queue and inspect
     * its contents.
     */

    BloodQueue temporaryQueue =
        inventoryIterator->second;

    while (!temporaryQueue.empty()) {

        BloodUnit current =
            temporaryQueue.top();

        temporaryQueue.pop();

        if (current.getUnitId() == unitId) {

            foundUnit = current;

            return true;
        }
    }

    return false;
}


// ==========================================
// GET TOTAL NUMBER OF UNITS
// ==========================================

int BloodBankManager::getTotalUnits() const {

    int total = 0;

    for (const auto& entry : inventory) {

        total +=
            static_cast<int>(
                entry.second.size()
            );
    }

    return total;
}


// ==========================================
// GET BLOOD GROUP COUNT
// ==========================================

int BloodBankManager::getBloodGroupCount(
    const std::string& bloodGroup
) const {

    auto iterator =
        inventory.find(bloodGroup);

    if (iterator == inventory.end()) {
        return 0;
    }

    return static_cast<int>(
        iterator->second.size()
    );
}


// ==========================================
// DISPLAY COMPLETE INVENTORY
// ==========================================

void BloodBankManager::displayInventory() const {

    std::cout << "\n";
    std::cout << "========================================\n";
    std::cout << "          HERA BLOOD INVENTORY\n";
    std::cout << "========================================\n";

    if (getTotalUnits() == 0) {

        std::cout << "Inventory is currently empty.\n";

        return;
    }

    for (const auto& entry : inventory) {

        displayBloodGroup(entry.first);
    }

    std::cout << "========================================\n";
}


// ==========================================
// DISPLAY SPECIFIC BLOOD GROUP
// ==========================================

void BloodBankManager::displayBloodGroup(
    const std::string& bloodGroup
) const {

    auto iterator =
        inventory.find(bloodGroup);

    if (iterator == inventory.end()) {

        std::cout << "\n"
                  << bloodGroup
                  << ": No inventory.\n";

        return;
    }

    BloodQueue temporaryQueue =
        iterator->second;

    std::cout << "\n";
    std::cout << "Blood Group: "
              << bloodGroup
              << "\n";

    std::cout << "Units Available: "
              << temporaryQueue.size()
              << "\n";

    std::cout << "----------------------------------------\n";

    /*
     * Copy the queue so displaying the inventory
     * does not destroy the actual inventory.
     */

    while (!temporaryQueue.empty()) {

        BloodUnit unit =
            temporaryQueue.top();

        temporaryQueue.pop();

        unit.display();
    }
}


// ==========================================
// BLOOD GROUP VALIDATION
// ==========================================

bool BloodBankManager::bloodGroupExists(
    const std::string& bloodGroup
) const {

    static const std::vector<std::string>
        validBloodGroups = {

            "A+",
            "A-",
            "B+",
            "B-",
            "AB+",
            "AB-",
            "O+",
            "O-"
        };

    for (const std::string& group :
         validBloodGroups) {

        if (group == bloodGroup) {
            return true;
        }
    }

    return false;
}


// ==========================================
// UNIT EXISTENCE CHECK
// ==========================================

bool BloodBankManager::unitExists(
    const std::string& unitId
) const {

    return unitLocation.find(unitId)
           != unitLocation.end();
}

bool BloodBankManager::loadUnits(
    const std::vector<BloodUnit>& units
) {
    bool allAdded = true;

    for (const BloodUnit& unit : units) {
        if (!addUnit(unit)) {
            allAdded = false;
        }
    }

    return allAdded;
}