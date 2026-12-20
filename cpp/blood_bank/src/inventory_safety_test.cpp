
#include "DatabaseManager.h"
#include "BloodBankRepository.h"

#include <cstdlib>
#include <exception>
#include <iostream>
#include <string>

int main() {
    const char* databaseName = std::getenv("HERA_DB_NAME");

    if (databaseName == nullptr ||
        std::string(databaseName) != "hera_test") {
        std::cerr
            << "SAFETY CHECK FAILED: Set HERA_DB_NAME=hera_test.\n";
        return 1;
    }

    const char* host = std::getenv("HERA_DB_HOST");
    const char* port = std::getenv("HERA_DB_PORT");
    const char* user = std::getenv("HERA_DB_USER");
    const char* password = std::getenv("HERA_DB_PASSWORD");

    if (!host || !port || !user || !password) {
        std::cerr << "Missing database environment configuration.\n";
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

        const std::string unitId = "HERA-TEST-EXPIRED-001";
        constexpr int hospitalId = 1;

        std::cout << "Database: hera_test\n";
        std::cout << "Expired unit: " << unitId << "\n\n";

        const bool reservationSucceeded = repository.reserveUnit(
            unitId,
            hospitalId,
            "TEST-EXPIRED-RESERVATION",
            "Expired-unit safety test."
        );

        if (reservationSucceeded) {
            std::cerr << "FAIL: Expired unit was reserved.\n";
            database.disconnect();
            return 1;
        }

        std::cout << "PASS: Expired-unit reservation rejected.\n";

        const bool transfusionSucceeded = repository.completeTransfusion(
            unitId,
            hospitalId,
            "TEST-EXPIRED-TRANSFUSION",
            "Expired-unit safety test."
        );

        if (transfusionSucceeded) {
            std::cerr << "FAIL: Unreserved expired unit was transfused.\n";
            database.disconnect();
            return 1;
        }

        std::cout
            << "PASS: Transfusion completion rejected for unreserved unit.\n";

        database.disconnect();

        std::cout
            << "\nSafety checks passed. Verify unit status and "
            << "transaction counts in MySQL.\n";

        return 0;
    }
    catch (const std::exception& error) {
        std::cerr << "Test error: " << error.what() << '\n';
        return 1;
    }
}
