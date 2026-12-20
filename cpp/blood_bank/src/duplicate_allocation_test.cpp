
#include "../include/DatabaseManager.h"
#include "../include/BloodBankRepository.h"

#include <cstdlib>
#include <iostream>
#include <string>

int main() {
    // Require an isolated test database.
    const char* databaseName = std::getenv("HERA_DB_NAME");

    if (databaseName == nullptr ||
        std::string(databaseName) != "hera_test") {
        std::cerr
            << "SAFETY CHECK FAILED: Set HERA_DB_NAME=hera_test.\n"
            << "No allocation test was performed.\n";
        return 1;
    }

    const char* host = std::getenv("HERA_DB_HOST");
    const char* portEnv = std::getenv("HERA_DB_PORT");
    const char* user = std::getenv("HERA_DB_USER");
    const char* password = std::getenv("HERA_DB_PASSWORD");
    const char* database = std::getenv("HERA_DB_NAME");

    if (!host || !portEnv || !user || !password || !database) {
        std::cerr << "Database environment variables are missing.\n";
        return 1;
    }

    unsigned int port = 0;

    try {
        int parsedPort = std::stoi(portEnv);
        if (parsedPort <= 0 || parsedPort > 65535) {
            std::cerr << "Invalid database port.\n";
            return 1;
        }
        port = static_cast<unsigned int>(parsedPort);
    } catch (...) {
        std::cerr << "Invalid database port.\n";
        return 1;
    }

    DatabaseManager db(host, port, user, password, database);

    if (!db.connect()) {
        std::cerr << "Database connection failed.\n";
        return 1;
    }

    BloodBankRepository repository(db);

    std::cout << "Testing duplicate allocation protection...\n";

    bool allocated = repository.allocateUnit(
        "TEST-TRANSACTION-001",
        1,
        "TRANSFUSION",
        1,
        "TEST-DUPLICATE-REQUEST-001",
        "Duplicate-allocation protection test."
    );

    db.disconnect();

    if (allocated) {
        std::cerr
            << "FAIL: Previously allocated unit was allocated again.\n";
        return 1;
    }

    std::cout
        << "PASS: Duplicate allocation was rejected.\n";

    return 0;
}
