
#include "DatabaseManager.h"
#include "BloodBankRepository.h"

#include <cstdlib>
#include <iostream>
#include <string>

int main() {
    // Require an explicit test database to prevent accidental
    // execution against the production HERA_DB database.
    const char* databaseName = std::getenv("HERA_DB_NAME");

    if (databaseName == nullptr ||
        std::string(databaseName) != "hera_test") {
        std::cerr
            << "SAFETY CHECK FAILED: Set HERA_DB_NAME=hera_test.\n"
            << "No reservation test was performed.\n";
        return 1;
    }

    const char* host = std::getenv("HERA_DB_HOST");
    const char* port = std::getenv("HERA_DB_PORT");
    const char* user = std::getenv("HERA_DB_USER");
    const char* password = std::getenv("HERA_DB_PASSWORD");

    if (host == nullptr || port == nullptr ||
        user == nullptr || password == nullptr) {
        std::cerr
            << "Missing database environment configuration.\n"
            << "Load config/.env before running this test.\n";
        return 1;
    }

    try {
        DatabaseManager database(
            host,
            static_cast<unsigned int>(std::stoul(port)),
            user,
            password,
            "hera_test"
        );

        if (!database.connect()) {
            std::cerr << "Could not connect to hera_test.\n";
            return 1;
        }

        BloodBankRepository repository(database);

        const std::string unitId = "HERA-TEST-RESERVE-001";
        const int hospitalId = 1;
        const std::string referenceId = "TEST-RESERVE-REQ-001";
        const std::string notes = "Isolated reservation integration test.";

        std::cout << "Database: hera_test\n";
        std::cout << "Unit under test: " << unitId << "\n\n";

        // First attempt should succeed only if this test unit
        // exists, is AVAILABLE, and has not expired.
        const bool firstReservation = repository.reserveUnit(
            unitId, hospitalId, referenceId, notes
        );

        if (!firstReservation) {
            std::cerr
                << "FIRST RESERVATION FAILED.\n"
                << "Check that " << unitId
                << " exists in hera_test, belongs to hospital 1, "
                << "is AVAILABLE, and has not expired.\n";
            database.disconnect();
            return 1;
        }

        std::cout << "PASS: First reservation succeeded.\n";

        // The same unit must not be reserved a second time.
        const bool secondReservation = repository.reserveUnit(
            unitId, hospitalId, referenceId, notes
        );

        if (secondReservation) {
            std::cerr
                << "FAIL: The same unit was reserved twice.\n";
            database.disconnect();
            return 1;
        }

        std::cout
            << "PASS: Duplicate reservation was rejected.\n";

        database.disconnect();

        std::cout
            << "\nReservation test finished. "
            << "Verify unit status and transaction count in MySQL.\n";

        return 0;
    }
    catch (const std::exception& error) {
        std::cerr << "Test error: " << error.what() << '\n';
        return 1;
    }
}
