
#include "../include/BloodBankManager.h"
#include "../include/BloodBankRepository.h"
#include "../include/DatabaseManager.h"

#include <cstdlib>
#include <iostream>
#include <string>
#include <vector>

int main() {
    std::cout << "========================================" << std::endl;
    std::cout << "   HERA TRANSACTION WORKFLOW TEST" << std::endl;
    std::cout << "========================================" << std::endl;

    // --------------------------------------------------
    // STEP 1: Read database environment variables
    // --------------------------------------------------

    const char* hostEnv = std::getenv("HERA_DB_HOST");
    const char* portEnv = std::getenv("HERA_DB_PORT");
    const char* userEnv = std::getenv("HERA_DB_USER");
    const char* passwordEnv = std::getenv("HERA_DB_PASSWORD");
    const char* databaseEnv = std::getenv("HERA_DB_NAME");

    if (!hostEnv || !portEnv || !userEnv ||
        !passwordEnv || !databaseEnv) {
        std::cerr << "Error: Database environment variables are missing."
                  << std::endl;
        return 1;
    }

    unsigned int port;

    try {
        const int parsedPort = std::stoi(portEnv);

        if (parsedPort <= 0 || parsedPort > 65535) {
            std::cerr << "Error: Invalid database port." << std::endl;
            return 1;
        }

        port = static_cast<unsigned int>(parsedPort);
    } catch (const std::exception&) {
        std::cerr << "Error: Invalid database port." << std::endl;
        return 1;
    }

    DatabaseManager databaseManager(
        hostEnv,
        port,
        userEnv,
        passwordEnv,
        databaseEnv
    );

    if (!databaseManager.connect()) {
        std::cerr << "Database connection failed." << std::endl;
        return 1;
    }

    BloodBankRepository repository(databaseManager);

    // --------------------------------------------------
    // STEP 2: Create the dedicated test blood unit
    // --------------------------------------------------

    const std::string testUnitId = "TEST-TRANSACTION-001";

    BloodUnit testUnit(
        testUnitId,
        1,
        7,
        "O+",
        "2026-10-06",
        "2026-10-30",
        "FRIDGE-01",
        "SHELF-TRANSACTION",
        1,
        "AVAILABLE",
        "DONOR-TRANSACTION-001"
    );

    std::cout << std::endl;
    std::cout << "Creating test blood unit..." << std::endl;

    if (!repository.saveUnit(testUnit)) {
        std::cerr << "Failed to create test blood unit. "
                  << "The ID may already exist." << std::endl;

        databaseManager.disconnect();
        return 1;
    }

    std::cout << "Created: " << testUnitId << std::endl;

    // --------------------------------------------------
    // STEP 3: Load inventory and select the test unit
    // --------------------------------------------------

    BloodBankManager bloodBankManager;

    std::vector<BloodUnit> units =
        repository.getUnitsByBloodGroup("O+");

    if (!bloodBankManager.loadUnits(units)) {
        std::cerr << "Failed to load O+ inventory into C++."
                  << std::endl;

        databaseManager.disconnect();
        return 1;
    }

    std::cout << "O+ units loaded into C++: "
              << bloodBankManager.getBloodGroupCount("O+")
              << std::endl;

    BloodUnit selectedUnit;

    std::cout << std::endl;
    std::cout << "Selecting the earliest-expiring O+ unit..."
              << std::endl;

    if (!bloodBankManager.selectBlood("O+", selectedUnit)) {
        std::cerr << "Blood selection failed." << std::endl;
        databaseManager.disconnect();
        return 1;
    }

    // This workflow must allocate only the dedicated test unit.
    if (selectedUnit.getUnitId() != testUnitId) {
        std::cerr
            << "Safety stop: FEFO selected a different unit ("
            << selectedUnit.getUnitId()
            << "). No allocation was attempted."
            << std::endl;

        databaseManager.disconnect();
        return 1;
    }

    std::cout << "Selected test unit: "
              << selectedUnit.getUnitId() << std::endl;

    std::cout << "Expiry date: "
              << selectedUnit.getExpiryDate() << std::endl;

    // --------------------------------------------------
    // STEP 4: Allocate in MySQL
    // --------------------------------------------------

    std::cout << std::endl;
    std::cout << "Executing atomic blood allocation..."
              << std::endl;

    if (!repository.allocateUnit(
            selectedUnit.getUnitId(),
            selectedUnit.getHospitalId(),
            "TRANSFUSION",
            1,
            "TEST-REQUEST-001",
            "Blood unit allocated using FEFO."
        )) {

        std::cerr
            << "Database allocation failed. "
            << "The C++ inventory has not been modified."
            << std::endl;

        databaseManager.disconnect();
        return 1;
    }

    // --------------------------------------------------
    // STEP 5: Remove the allocated unit from C++ memory
    // --------------------------------------------------

    if (!bloodBankManager.removeUnit(selectedUnit.getUnitId())) {
        std::cerr
            << "WARNING: Database allocation succeeded, "
            << "but C++ inventory removal failed. "
            << "Reload inventory from the database."
            << std::endl;

        databaseManager.disconnect();
        return 1;
    }

    std::cout << "Database allocation succeeded." << std::endl;
    std::cout << "C++ inventory updated successfully." << std::endl;
    std::cout << "Transactions recorded once by allocateUnit()."
              << std::endl;

    // --------------------------------------------------
    // COMPLETE
    // --------------------------------------------------

    databaseManager.disconnect();

    std::cout << std::endl;
    std::cout << "========================================" << std::endl;
    std::cout << "     TRANSACTION WORKFLOW PASSED" << std::endl;
    std::cout << "========================================" << std::endl;

    return 0;
}
