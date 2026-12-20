#include "../include/BloodBankManager.h"
#include "../include/BloodBankRepository.h"
#include "../include/DatabaseManager.h"

#include <cstdlib>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

int run(int argc, char* argv[]) {
    if (argc < 2) {
        std::cerr
            << "Usage: inventory_cli create|read|request|release|complete|update-expiry|delete ...\n";
        return 2;
    }

    const std::string operation = argv[1];

    const char* host = std::getenv("HERA_DB_HOST");
    const char* portEnv = std::getenv("HERA_DB_PORT");
    const char* user = std::getenv("HERA_DB_USER");
    const char* password = std::getenv("HERA_DB_PASSWORD");
    const char* databaseName = std::getenv("HERA_DB_NAME");

    if (!host || !portEnv || !user || !password || !databaseName) {
        std::cerr << "ERROR|Missing HERA_DB_* environment variables\n";
        return 1;
    }

    // Safety guard: keep this development CLI isolated from the live database.
    if (std::string(databaseName) != "hera_test") {
        std::cerr
            << "ERROR|For this development interface, set HERA_DB_NAME=hera_test\n";
        return 1;
    }

    unsigned int port;

    try {
        const int parsedPort = std::stoi(portEnv);

        if (parsedPort <= 0 || parsedPort > 65535) {
            throw std::invalid_argument("Invalid database port");
        }

        port = static_cast<unsigned int>(parsedPort);
    } catch (...) {
        std::cerr << "ERROR|Invalid database port\n";
        return 1;
    }

    DatabaseManager database(
        host, port, user, password, databaseName
    );

    if (!database.connect()) {
        std::cerr << "ERROR|Database connection failed\n";
        return 1;
    }

    int resultCode = 0;

    try {
        BloodBankRepository repository(database);

        if (operation == "create") {
            if (argc != 12) {
                std::cerr
                    << "Usage: inventory_cli create UNIT_ID HOSPITAL_ID "
                    << "BLOOD_GROUP_ID BLOOD_GROUP COLLECTION_DATE EXPIRY_DATE "
                    << "FRIDGE SHELF SLOT DONOR_ID\n";
                resultCode = 2;
            } else {
                const std::string unitId = argv[2];
                const int hospitalId = std::stoi(argv[3]);
                const int bloodGroupId = std::stoi(argv[4]);
                const std::string bloodGroup = argv[5];
                const std::string collectionDate = argv[6];
                const std::string expiryDate = argv[7];
                const std::string fridge = argv[8];
                const std::string shelf = argv[9];
                const int slot = std::stoi(argv[10]);
                const std::string donor = argv[11];

                // Check the database before attempting to create a unit.
                BloodUnit existingUnit;

                if (repository.getUnitById(unitId, existingUnit)) {
                    std::cerr << "ERROR|Unit ID already exists\n";
                    resultCode = 1;
                } else {
                    BloodUnit unit(
                        unitId,
                        hospitalId,
                        bloodGroupId,
                        bloodGroup,
                        collectionDate,
                        expiryDate,
                        fridge,
                        shelf,
                        slot,
                        "AVAILABLE",
                        donor
                    );

                    // Apply the existing C++ engine's validation.
                    BloodBankManager manager;

                    if (!manager.addUnit(unit)) {
                        std::cerr
                            << "ERROR|C++ inventory validation failed\n";
                        resultCode = 1;
                    } else if (!repository.saveUnit(unit)) {
                        std::cerr
                            << "ERROR|Database insert failed\n";
                        resultCode = 1;
                    } else {
                        std::cout << "CREATED|" << unitId << '\n';
                    }
                }
            }

        } else if (operation == "read") {
            if (argc != 3) {
                std::cerr
                    << "Usage: inventory_cli read UNIT_ID\n";
                resultCode = 2;
            } else {
                BloodUnit unit;

                if (!repository.getUnitById(argv[2], unit)) {
                    std::cout << "NOT_FOUND\n";
                    resultCode = 3;
                } else {
                    std::cout
                        << "UNIT|"
                        << unit.getUnitId() << "|"
                        << unit.getHospitalId() << "|"
                        << unit.getBloodGroupId() << "|"
                        << unit.getBloodGroup() << "|"
                        << unit.getCollectionDate() << "|"
                        << unit.getExpiryDate() << "|"
                        << unit.getStatus() << '\n';
                }
            }

        } else if (operation == "request") {
            if (argc != 6) {
                std::cerr
                    << "Usage: inventory_cli request "
                    << "HOSPITAL_ID BLOOD_GROUP REFERENCE_ID NOTES\n";
                resultCode = 2;
            } else {
                const int hospitalId = std::stoi(argv[2]);
                const std::string bloodGroup = argv[3];
                const std::string referenceId = argv[4];
                const std::string notes = argv[5];

                if (hospitalId <= 0 || bloodGroup.empty() || referenceId.empty()) {
                    std::cerr << "ERROR|Invalid request arguments\n";
                    resultCode = 2;
                } else {
                    const std::vector<BloodUnit> eligibleUnits =
                        repository.getEligibleUnitsForHospital(
                            hospitalId,
                            bloodGroup
                        );

                    BloodBankManager manager;

                    if (!manager.loadUnits(eligibleUnits)) {
                        std::cerr
                            << "ERROR|Could not load eligible units\n";
                        resultCode = 1;
                    } else {
                        bool reserved = false;

                        while (true) {
                            BloodUnit selectedUnit;

                            if (!manager.selectBlood(bloodGroup, selectedUnit)) {
                                break;
                            }

                            if (repository.reserveUnit(
                                    selectedUnit.getUnitId(),
                                    hospitalId,
                                    referenceId,
                                    notes)) {
                                std::cout
                                    << "RESERVED|"
                                    << selectedUnit.getUnitId() << "|"
                                    << selectedUnit.getHospitalId() << "|"
                                    << selectedUnit.getBloodGroup() << "|"
                                    << selectedUnit.getExpiryDate() << "|"
                                    << selectedUnit.getFridgeId() << "|"
                                    << selectedUnit.getShelfId() << "|"
                                    << selectedUnit.getSlotNumber()
                                    << '\n';

                                reserved = true;
                                break;
                            }

                            // Another request may have reserved this unit.
                            // Remove it from this in-memory queue and try
                            // the next FEFO candidate.
                            if (!manager.removeUnit(selectedUnit.getUnitId())) {
                                std::cerr
                                    << "ERROR|Could not advance FEFO queue\n";
                                resultCode = 1;
                                break;
                            }
                        }

                        if (!reserved && resultCode == 0) {
                            std::cout << "NO_ELIGIBLE_UNIT\n";
                        }
                    }
                }
            }




        } else if (operation == "complete") {
            if (argc != 6) {
                std::cerr
                    << "Usage: inventory_cli complete "
                    << "UNIT_ID HOSPITAL_ID REFERENCE_ID NOTES\n";
                resultCode = 2;
            } else {
                const std::string unitId = argv[2];
                const int hospitalId = std::stoi(argv[3]);
                const std::string referenceId = argv[4];
                const std::string notes = argv[5];

                if (
                    hospitalId <= 0 ||
                    unitId.empty() ||
                    referenceId.empty()
                ) {
                    std::cerr
                        << "ERROR|Invalid completion arguments\n";
                    resultCode = 2;
                } else if (
                    repository.completeTransfusion(
                        unitId,
                        hospitalId,
                        referenceId,
                        notes
                    )
                ) {
                    std::cout
                        << "TRANSFUSED|"
                        << unitId << "|"
                        << hospitalId << "|"
                        << referenceId << '\n';
                } else {
                    std::cerr
                        << "ERROR|Transfusion completion rejected or failed\n";
                    resultCode = 1;
                }
            }




        } else if (operation == "release") {
            if (argc != 6) {
                std::cerr
                    << "Usage: inventory_cli release "
                    << "UNIT_ID HOSPITAL_ID REFERENCE_ID NOTES\n";
                resultCode = 2;
            } else {
                const std::string unitId = argv[2];
                const int hospitalId = std::stoi(argv[3]);
                const std::string referenceId = argv[4];
                const std::string notes = argv[5];

                if (
                    hospitalId <= 0 ||
                    unitId.empty() ||
                    referenceId.empty()
                ) {
                    std::cerr
                        << "ERROR|Invalid release arguments\n";
                    resultCode = 2;
                } else if (
                    repository.releaseReservation(
                        unitId,
                        hospitalId,
                        referenceId,
                        notes
                    )
                ) {
                    // releaseReservation prints the RELEASED token.
                } else {
                    std::cerr
                        << "ERROR|Release rejected or failed\n";
                    resultCode = 1;
                }
            }

        } else if (operation == "update-expiry") {
            if (argc != 4) {
                std::cerr
                    << "Usage: inventory_cli update-expiry UNIT_ID YYYY-MM-DD\n";
                resultCode = 2;
            } else if (
                repository.updateExpiryDate(argv[2], argv[3])
            ) {
                std::cout << "UPDATED|" << argv[2] << '\n';
            } else {
                std::cerr
                    << "ERROR|Expiry update rejected or failed\n";
                resultCode = 1;
            }

        } else if (operation == "delete") {
            if (argc != 3) {
                std::cerr
                    << "Usage: inventory_cli delete UNIT_ID\n";
                resultCode = 2;
            } else if (repository.deleteUnit(argv[2])) {
                std::cout << "DELETED|" << argv[2] << '\n';
            } else {
                std::cerr
                    << "ERROR|Delete rejected or failed\n";
                resultCode = 1;
            }

        } else {
            std::cerr
                << "ERROR|Unknown operation: " << operation << '\n';
            resultCode = 2;
        }

    } catch (const std::exception& error) {
        std::cerr << "ERROR|" << error.what() << '\n';
        resultCode = 1;
    }

    database.disconnect();
    return resultCode;
}

}  // namespace

int main(int argc, char* argv[]) {
    return run(argc, argv);
}
