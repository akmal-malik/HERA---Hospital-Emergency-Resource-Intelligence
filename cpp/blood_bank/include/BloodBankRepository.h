#ifndef BLOOD_BANK_REPOSITORY_H
#define BLOOD_BANK_REPOSITORY_H

#include "BloodUnit.h"
#include "DatabaseManager.h"

#include <string>
#include <vector>

class BloodBankRepository {
private:

    DatabaseManager& database;

        int getBloodGroupId(
        const std::string& bloodGroup
    );

public:




    // ==========================================
    // CONSTRUCTOR
    // ==========================================

    explicit BloodBankRepository(
        DatabaseManager& database
    );


    // ==========================================
    // CREATE
    // ==========================================

    bool saveUnit(
        const BloodUnit& unit
    );


    // ==========================================
    // READ
    // ==========================================

    std::vector<BloodUnit> getAllUnits();

    std::vector<BloodUnit> getUnitsByBloodGroup(
        const std::string& bloodGroup
    );

    std::vector<BloodUnit> getEligibleUnitsForHospital(
    int hospitalId,
    const std::string& bloodGroup
    );

    bool getUnitById(
        const std::string& unitId,
        BloodUnit& unit
    );

    bool updateUnitStatus(
    const std::string& unitId,
    const std::string& status
);

bool recordTransaction(
    const std::string& unitId,
    int hospitalId,
    const std::string& transactionType,
    int quantity,
    const std::string& referenceId,
    const std::string& notes
);


    // ==========================================
    // DELETE
    // ==========================================

    bool deleteUnit(
        const std::string& unitId
    );


    // ==========================================
    // UPDATE
    // ==========================================

    bool updateExpiryDate(
        const std::string& unitId,
        const std::string& newExpiryDate
    );


    // ==========================================
    // STATISTICS
    // ==========================================

    int getTotalUnitCount();

    int getBloodGroupCount(
        const std::string& bloodGroup
    );

    bool reserveUnit(
    const std::string& unitId,
    int hospitalId,
    const std::string& referenceId,
    const std::string& notes
);


bool completeTransfusion(
    const std::string& unitId,
    int hospitalId,
    const std::string& referenceId,
    const std::string& notes
);


bool releaseReservation(
    const std::string& unitId,
    int hospitalId,
    const std::string& referenceId,
    const std::string& notes
);



    bool allocateUnit(
    const std::string& unitId,
    int hospitalId,
    const std::string& transactionType,
    int quantity,
    const std::string& referenceId,
    const std::string& notes
);
};

#endif