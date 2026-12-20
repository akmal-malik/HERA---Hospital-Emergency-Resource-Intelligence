#include "../include/BloodBankManager.h"
#include "../include/BloodBankRepository.h"
#include "../include/DatabaseManager.h"

#include <cstdlib>
#include <iostream>
#include <string>

int main(int argc, char* argv[]) {
    if (argc != 3) {
        std::cerr
            << "Usage: fefo_selection <hospital_id> <blood_group>\n"
            << "Example: fefo_selection 1 O+\n";
        return 2;
    }

    int hospitalId = 0;

    try {
        std::size_t parsedLength = 0;
        hospitalId = std::stoi(argv[1], &parsedLength);

        if (parsedLength != std::string(argv[1]).size() ||
            hospitalId <= 0) {
            std::cerr << "Error: Invalid hospital ID.\n";
            return 2;
        }
    } catch (const std::exception&) {
        std::cerr << "Error: Invalid hospital ID.\n";
        return 2;
    }

    const std::string bloodGroup = argv[2];

    const char* host = std::getenv("HERA_DB_HOST");
    const char* portEnv = std::getenv("HERA_DB_PORT");
    const char* user = std::getenv("HERA_DB_USER");
    const char* password = std::getenv("HERA_DB_PASSWORD");
    const char* databaseName = std::getenv("HERA_DB_NAME");

    if (!host || !portEnv || !user || !password || !databaseName) {
        std::cerr
            << "Error: Required HERA_DB_* environment variables are missing.\n";
        return 1;
    }

    unsigned int port = 0;

    try {
        const int parsedPort = std::stoi(portEnv);

        if (parsedPort <= 0 || parsedPort > 65535) {
            throw std::invalid_argument("Invalid port");
        }

        port = static_cast<unsigned int>(parsedPort);
    } catch (const std::exception&) {
        std::cerr << "Error: Invalid database port.\n";
        return 1;
    }

    DatabaseManager databaseManager(
        host,
        port,
        user,
        password,
        databaseName
    );

    if (!databaseManager.connect()) {
        std::cerr << "Error: Database connection failed.\n";
        return 1;
    }

    BloodBankRepository repository(databaseManager);

    const std::vector<BloodUnit> eligibleUnits =
        repository.getEligibleUnitsForHospital(
            hospitalId,
            bloodGroup
        );

    BloodBankManager manager;

    if (!manager.loadUnits(eligibleUnits)) {
        std::cerr
            << "Error: One or more eligible units could not be loaded.\n";
        databaseManager.disconnect();
        return 1;
    }

    BloodUnit selectedUnit;

    if (!manager.selectBlood(bloodGroup, selectedUnit)) {
        std::cout << "NO_ELIGIBLE_UNIT\n";
        databaseManager.disconnect();
        return 0;
    }

    // Machine-readable output for Streamlit.
    std::cout
        << "FEFO_SELECTED|"
        << selectedUnit.getUnitId() << "|"
        << selectedUnit.getHospitalId() << "|"
        << selectedUnit.getBloodGroup() << "|"
        << selectedUnit.getExpiryDate() << "|"
        << selectedUnit.getFridgeId() << "|"
        << selectedUnit.getShelfId() << "|"
        << selectedUnit.getSlotNumber()
        << '\n';

    databaseManager.disconnect();
    return 0;
}