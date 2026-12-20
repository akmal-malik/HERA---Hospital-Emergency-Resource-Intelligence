
#include "DatabaseManager.h"
#include "BloodBankRepository.h"

#include <cstdlib>
#include <exception>
#include <iostream>
#include <string>

int main() {
    // Safety check: this test must never run against HERA_DB.
    const char* databaseName = std::getenv("HERA_DB_NAME");

    if (databaseName == nullptr ||
        std::string(databaseName) != "hera_test") {
        std::cerr
            << "SAFETY CHECK FAILED: Set HERA_DB_NAME=hera_test.\n"
            << "No transfusion test was performed.\n";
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

        const std::string unitId = "HERA-TEST-TRANSFUSE-001";
        const int hospitalId = 1;
        const std::string referenceId = "TEST-TRANSFUSION-REQ-001";
        const std::string notes =
            "Isolated transfusion completion integration test.";

        std::cout << "Database: hera_test\n";
        std::cout << "Unit under test: " << unitId << "\n\n";

        const bool firstCompletion = repository.completeTransfusion(
            unitId, hospitalId, referenceId, notes
        );

        if (!firstCompletion) {
            std::cerr
                << "FIRST COMPLETION FAILED.\n"
                << "The unit must be RESERVED and unexpired in hera_test.\n";
            database.disconnect();
            return 1;
        }

        std::cout
            << "PASS: Transfusion completion succeeded.\n";

        const bool secondCompletion = repository.completeTransfusion(
            unitId, hospitalId, referenceId, notes
        );

        if (secondCompletion) {
            std::cerr
                << "FAIL: Duplicate transfusion completion was accepted.\n";
            database.disconnect();
            return 1;
        }

        std::cout
            << "PASS: Duplicate transfusion completion was rejected.\n";

        database.disconnect();

        std::cout
            << "\nTest finished. Verify status and transaction counts in MySQL.\n";

        return 0;
    }
    catch (const std::exception& error) {
        std::cerr << "Test error: " << error.what() << '\n';
        return 1;
    }
}
