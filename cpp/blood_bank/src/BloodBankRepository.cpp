
#include "../include/BloodBankRepository.h"

#include <iostream>

BloodBankRepository::BloodBankRepository(DatabaseManager& database)
    : database(database) {
}

int BloodBankRepository::getBloodGroupId(
    const std::string& bloodGroup
) {
    try {
        mysqlx::Schema schema =
            database.getSession()->getSchema(
                database.getDatabase(),
                true
            );

        mysqlx::Table table = schema.getTable("blood_groups");

        mysqlx::RowResult result =
            table.select("blood_group_id")
                 .where("blood_group = :bloodGroup")
                 .bind("bloodGroup", bloodGroup)
                 .execute();

        mysqlx::Row row = result.fetchOne();

        if (!row) {
            return -1;
        }

        return row[0].get<int>();
    }
    catch (const mysqlx::Error& error) {
        std::cerr << "Error retrieving blood group ID: "
                  << error.what() << std::endl;
        return -1;
    }
    catch (const std::exception& error) {
        std::cerr << "Unexpected error retrieving blood group ID: "
                  << error.what() << std::endl;
        return -1;
    }
}

bool BloodBankRepository::saveUnit(const BloodUnit& unit) {
    try {
        mysqlx::Schema schema =
            database.getSession()->getSchema(
                database.getDatabase(),
                true
            );

        mysqlx::Table table = schema.getTable("blood_units");

        const int bloodGroupId =
            getBloodGroupId(unit.getBloodGroup());

        if (bloodGroupId == -1) {
            std::cerr << "Error: Blood group "
                      << unit.getBloodGroup()
                      << " does not exist."
                      << std::endl;
            return false;
        }

        table.insert(
            "unit_id",
            "hospital_id",
            "blood_group_id",
            "blood_group",
            "collection_date",
            "expiry_date",
            "fridge_id",
            "shelf_id",
            "slot_number",
            "status",
            "donor_id"
        )
        .values(
            unit.getUnitId(),
            unit.getHospitalId(),
            bloodGroupId,
            unit.getBloodGroup(),
            unit.getCollectionDate(),
            unit.getExpiryDate(),
            unit.getFridgeId(),
            unit.getShelfId(),
            unit.getSlotNumber(),
            unit.getStatus(),
            unit.getDonorId()
        )
        .execute();

        return true;
    }
    catch (const mysqlx::Error& error) {
        std::cerr << "Error saving blood unit: "
                  << error.what() << std::endl;
        return false;
    }
    catch (const std::exception& error) {
        std::cerr << "Unexpected error saving blood unit: "
                  << error.what() << std::endl;
        return false;
    }
}

std::vector<BloodUnit> BloodBankRepository::getAllUnits() {
    std::vector<BloodUnit> units;

    try {
        mysqlx::Schema schema =
            database.getSession()->getSchema(
                database.getDatabase(),
                true
            );

        mysqlx::Table table = schema.getTable("blood_units");

        mysqlx::RowResult result =
            table.select(
                "unit_id",
                "hospital_id",
                "blood_group_id",
                "blood_group",
                "DATE_FORMAT(collection_date, '%Y-%m-%d') AS collection_date",
                "DATE_FORMAT(expiry_date, '%Y-%m-%d') AS expiry_date",
                "COALESCE(fridge_id, '') AS fridge_id",
                "COALESCE(shelf_id, '') AS shelf_id",
                "COALESCE(slot_number, 0) AS slot_number",
                "status",
                "COALESCE(donor_id, '') AS donor_id"
            )
            .execute();

        for (mysqlx::Row row : result) {
            BloodUnit unit(
                row[0].get<std::string>(),
                row[1].get<int>(),
                row[2].get<int>(),
                row[3].get<std::string>(),
                row[4].get<std::string>(),
                row[5].get<std::string>(),
                row[6].get<std::string>(),
                row[7].get<std::string>(),
                row[8].get<int>(),
                row[9].get<std::string>(),
                row[10].get<std::string>()
            );

            units.push_back(unit);
        }
    }
    catch (const mysqlx::Error& error) {
        std::cerr << "Error retrieving all blood units: "
                  << error.what() << std::endl;
    }
    catch (const std::exception& error) {
        std::cerr << "Unexpected error retrieving all blood units: "
                  << error.what() << std::endl;
    }

    return units;
}

std::vector<BloodUnit> BloodBankRepository::getUnitsByBloodGroup(
    const std::string& bloodGroup
) {
    std::vector<BloodUnit> units;

    try {
        mysqlx::Schema schema =
            database.getSession()->getSchema(
                database.getDatabase(),
                true
            );

        mysqlx::Table table = schema.getTable("blood_units");

        mysqlx::RowResult result =
            table.select(
                "unit_id",
                "hospital_id",
                "blood_group_id",
                "blood_group",
                "DATE_FORMAT(collection_date, '%Y-%m-%d') AS collection_date",
                "DATE_FORMAT(expiry_date, '%Y-%m-%d') AS expiry_date",
                "COALESCE(fridge_id, '') AS fridge_id",
                "COALESCE(shelf_id, '') AS shelf_id",
                "COALESCE(slot_number, 0) AS slot_number",
                "status",
                "COALESCE(donor_id, '') AS donor_id"
            )
            .where(
                "blood_group = :bloodGroup "
                "AND status = 'AVAILABLE' "
                "AND expiry_date >= CURRENT_DATE()"
            )
            .orderBy("expiry_date ASC")
            .bind("bloodGroup", bloodGroup)
            .execute();

        for (mysqlx::Row row : result) {
            BloodUnit unit(
                row[0].get<std::string>(),
                row[1].get<int>(),
                row[2].get<int>(),
                row[3].get<std::string>(),
                row[4].get<std::string>(),
                row[5].get<std::string>(),
                row[6].get<std::string>(),
                row[7].get<std::string>(),
                row[8].get<int>(),
                row[9].get<std::string>(),
                row[10].get<std::string>()
            );

            units.push_back(unit);
        }
    }
    catch (const mysqlx::Error& error) {
        std::cerr << "Error retrieving blood units by group: "
                  << error.what() << std::endl;
    }
    catch (const std::exception& error) {
        std::cerr << "Unexpected error retrieving blood units by group: "
                  << error.what() << std::endl;
    }

    return units;
}

std::vector<BloodUnit>
BloodBankRepository::getEligibleUnitsForHospital(
    int hospitalId,
    const std::string& bloodGroup
) {
    std::vector<BloodUnit> units;

    if (hospitalId <= 0 || bloodGroup.empty()) {
        std::cerr
            << "Error: Hospital ID and blood group are required."
            << std::endl;
        return units;
    }

    try {
        mysqlx::Schema schema =
            database.getSession()->getSchema(
                database.getDatabase(),
                true
            );

        mysqlx::Table table = schema.getTable("blood_units");

        mysqlx::RowResult result =
            table.select(
                "unit_id",
                "hospital_id",
                "blood_group_id",
                "blood_group",
                "DATE_FORMAT(collection_date, '%Y-%m-%d') AS collection_date",
                "DATE_FORMAT(expiry_date, '%Y-%m-%d') AS expiry_date",
                "COALESCE(fridge_id, '') AS fridge_id",
                "COALESCE(shelf_id, '') AS shelf_id",
                "COALESCE(slot_number, 0) AS slot_number",
                "status",
                "COALESCE(donor_id, '') AS donor_id"
            )
            .where(
                "hospital_id = :hospitalId "
                "AND blood_group = :bloodGroup "
                "AND status = 'AVAILABLE' "
                "AND expiry_date >= CURRENT_DATE()"
            )
            .orderBy("expiry_date ASC")
            .bind("hospitalId", hospitalId)
            .bind("bloodGroup", bloodGroup)
            .execute();

        for (mysqlx::Row row : result) {
            BloodUnit unit(
                row[0].get<std::string>(),
                row[1].get<int>(),
                row[2].get<int>(),
                row[3].get<std::string>(),
                row[4].get<std::string>(),
                row[5].get<std::string>(),
                row[6].get<std::string>(),
                row[7].get<std::string>(),
                row[8].get<int>(),
                row[9].get<std::string>(),
                row[10].get<std::string>()
            );

            units.push_back(unit);
        }
    }
    catch (const mysqlx::Error& error) {
        std::cerr
            << "Error retrieving eligible hospital inventory: "
            << error.what() << std::endl;
    }
    catch (const std::exception& error) {
        std::cerr
            << "Unexpected error retrieving eligible hospital inventory: "
            << error.what() << std::endl;
    }

    return units;
}

bool BloodBankRepository::getUnitById(
    const std::string& unitId,
    BloodUnit& unit
) {
    try {
        mysqlx::Schema schema =
            database.getSession()->getSchema(
                database.getDatabase(),
                true
            );

        mysqlx::Table table = schema.getTable("blood_units");

        mysqlx::RowResult result =
            table.select(
                "unit_id",
                "hospital_id",
                "blood_group_id",
                "blood_group",
                "DATE_FORMAT(collection_date, '%Y-%m-%d') AS collection_date",
                "DATE_FORMAT(expiry_date, '%Y-%m-%d') AS expiry_date",
                "COALESCE(fridge_id, '') AS fridge_id",
                "COALESCE(shelf_id, '') AS shelf_id",
                "COALESCE(slot_number, 0) AS slot_number",
                "status",
                "COALESCE(donor_id, '') AS donor_id"
            )
            .where("unit_id = :unitId")
            .bind("unitId", unitId)
            .execute();

        mysqlx::Row row = result.fetchOne();

        if (!row) {
            return false;
        }

        unit = BloodUnit(
            row[0].get<std::string>(),
            row[1].get<int>(),
            row[2].get<int>(),
            row[3].get<std::string>(),
            row[4].get<std::string>(),
            row[5].get<std::string>(),
            row[6].get<std::string>(),
            row[7].get<std::string>(),
            row[8].get<int>(),
            row[9].get<std::string>(),
            row[10].get<std::string>()
        );

        return true;
    }
    catch (const mysqlx::Error& error) {
        std::cerr << "Error retrieving blood unit: "
                  << error.what() << std::endl;
        return false;
    }
    catch (const std::exception& error) {
        std::cerr << "Unexpected error retrieving blood unit: "
                  << error.what() << std::endl;
        return false;
    }
}


bool BloodBankRepository::deleteUnit(
    const std::string& unitId
) {
    if (unitId.empty()) {
        std::cerr << "Error: Unit ID is required.\n";
        return false;
    }

    try {
        auto session = database.getSession();
        auto schema = session->getSchema(database.getDatabase(), true);

        // Preserve the audit trail: units with transactions cannot
        // be physically deleted.
        auto transactions = schema.getTable("blood_transactions")
            .select("transaction_id")
            .where("unit_id = :unitId")
            .bind("unitId", unitId)
            .execute();

        if (transactions.fetchOne()) {
            std::cerr
                << "Delete rejected: unit has transaction history.\n";
            return false;
        }

        // Transfers also refer to units. Preserve their history.
        auto transfers = schema.getTable("inter_hospital_transfers")
            .select("transfer_id")
            .where("unit_id = :unitId")
            .bind("unitId", unitId)
            .execute();

        if (transfers.fetchOne()) {
            std::cerr
                << "Delete rejected: unit has transfer history.\n";
            return false;
        }

        auto result = schema.getTable("blood_units")
            .remove()
            .where("unit_id = :unitId")
            .bind("unitId", unitId)
            .execute();

        if (result.getAffectedItemsCount() != 1) {
            std::cerr
                << "Delete failed: unit not found or not deleted.\n";
            return false;
        }

        return true;
    }
    catch (const std::exception& error) {
        std::cerr << "Error deleting blood unit: "
                  << error.what() << '\n';
        return false;
    }
}


bool BloodBankRepository::updateExpiryDate(
    const std::string& unitId,
    const std::string& newExpiryDate
) {
    if (unitId.empty() || newExpiryDate.size() != 10 ||
        newExpiryDate[4] != '-' || newExpiryDate[7] != '-') {
        std::cerr
            << "Error: Use expiry date format YYYY-MM-DD.\n";
        return false;
    }

    for (std::size_t i = 0; i < newExpiryDate.size(); ++i) {
        if (i == 4 || i == 7) {
            continue;
        }
        if (newExpiryDate[i] < '0' || newExpiryDate[i] > '9') {
            std::cerr
                << "Error: Use expiry date format YYYY-MM-DD.\n";
            return false;
        }
    }

    try {
        auto session = database.getSession();
        auto schema = session->getSchema(database.getDatabase(), true);
        auto table = schema.getTable("blood_units");

        auto current = table
            .select(
                "DATE_FORMAT(collection_date, '%Y-%m-%d')",
                "status"
            )
            .where("unit_id = :unitId")
            .bind("unitId", unitId)
            .execute();

        mysqlx::Row row = current.fetchOne();

        if (!row) {
            std::cerr << "Error: Blood unit not found.\n";
            return false;
        }

        const std::string collectionDate =
            row[0].get<std::string>();
        const std::string status =
            row[1].get<std::string>();

        if (status != "AVAILABLE") {
            std::cerr
                << "Error: Only AVAILABLE units can be edited.\n";
            return false;
        }

        // ISO date strings can be compared lexicographically.
        // MySQL additionally validates the actual calendar date.
        if (newExpiryDate <= collectionDate) {
            std::cerr
                << "Error: Expiry must be after collection.\n";
            return false;
        }

        auto result = table.update()
            .set("expiry_date", newExpiryDate)
            .where(
                "unit_id = :unitId "
                "AND status = 'AVAILABLE' "
                "AND collection_date < :newExpiryDate "
                "AND :newExpiryDate >= CURRENT_DATE()"
            )
            .bind("unitId", unitId)
            .bind("newExpiryDate", newExpiryDate)
            .execute();

        if (result.getAffectedItemsCount() != 1) {
            std::cerr
                << "Error: Expiry update rejected or unchanged.\n";
            return false;
        }

        return true;
    }
    catch (const std::exception& error) {
        std::cerr << "Error updating expiry date: "
                  << error.what() << '\n';
        return false;
    }
}

int BloodBankRepository::getTotalUnitCount() {
    try {
        mysqlx::Schema schema =
            database.getSession()->getSchema(
                database.getDatabase(),
                true
            );

        mysqlx::Table table = schema.getTable("blood_units");

        return static_cast<int>(table.count());
    }
    catch (const mysqlx::Error& error) {
        std::cerr << "Error counting blood units: "
                  << error.what() << std::endl;
        return 0;
    }
    catch (const std::exception& error) {
        std::cerr << "Unexpected error counting blood units: "
                  << error.what() << std::endl;
        return 0;
    }
}

int BloodBankRepository::getBloodGroupCount(
    const std::string& bloodGroup
) {
    try {
        mysqlx::Schema schema =
            database.getSession()->getSchema(
                database.getDatabase(),
                true
            );

        mysqlx::Table table = schema.getTable("blood_units");

        mysqlx::RowResult result =
            table.select("unit_id")
                 .where("blood_group = :bloodGroup")
                 .bind("bloodGroup", bloodGroup)
                 .execute();

        int count = 0;

        for (mysqlx::Row row : result) {
            (void)row;
            ++count;
        }

        return count;
    }
    catch (const mysqlx::Error& error) {
        std::cerr << "Error counting blood group units: "
                  << error.what() << std::endl;
        return 0;
    }
    catch (const std::exception& error) {
        std::cerr << "Unexpected error counting blood group units: "
                  << error.what() << std::endl;
        return 0;
    }
}

bool BloodBankRepository::updateUnitStatus(
    const std::string& unitId,
    const std::string& status
) {
    try {
        mysqlx::Schema schema =
            database.getSession()->getSchema(
                database.getDatabase(),
                true
            );

        mysqlx::Table table = schema.getTable("blood_units");

        table.update()
             .set("status", status)
             .where("unit_id = :unitId")
             .bind("unitId", unitId)
             .execute();

        return true;
    }
    catch (const mysqlx::Error& error) {
        std::cerr << "Error updating blood unit status: "
                  << error.what() << std::endl;
        return false;
    }
    catch (const std::exception& error) {
        std::cerr << "Unexpected error updating blood unit status: "
                  << error.what() << std::endl;
        return false;
    }
}

bool BloodBankRepository::recordTransaction(
    const std::string& unitId,
    int hospitalId,
    const std::string& transactionType,
    int quantity,
    const std::string& referenceId,
    const std::string& notes
) {
    try {
        mysqlx::Schema schema =
            database.getSession()->getSchema(
                database.getDatabase(),
                true
            );

        mysqlx::Table table = schema.getTable("blood_transactions");

        table.insert(
            "unit_id",
            "hospital_id",
            "transaction_type",
            "quantity",
            "reference_id",
            "notes"
        )
        .values(
            unitId,
            hospitalId,
            transactionType,
            quantity,
            referenceId,
            notes
        )
        .execute();

        return true;
    }
    catch (const mysqlx::Error& error) {
        std::cerr << "Error recording blood transaction: "
                  << error.what() << std::endl;
        return false;
    }
    catch (const std::exception& error) {
        std::cerr << "Unexpected error recording blood transaction: "
                  << error.what() << std::endl;
        return false;
    }
}


bool BloodBankRepository::reserveUnit(
    const std::string& unitId,
    int hospitalId,
    const std::string& referenceId,
    const std::string& notes
) {
    if (unitId.empty() || hospitalId <= 0 || referenceId.empty()) {
        return false;
    }

    auto session = database.getSession();
    auto schema = session->getSchema(database.getDatabase());

    try {
        session->startTransaction();

        // Reserve only an available, unexpired unit
        // belonging to the requested hospital.
        auto updateResult = schema.getTable("blood_units")
            .update()
            .set("status", "RESERVED")
            .where(
                "unit_id = :unitId "
                "AND hospital_id = :hospitalId "
                "AND status = 'AVAILABLE' "
                "AND expiry_date >= CURDATE()"
            )
            .bind("unitId", unitId)
            .bind("hospitalId", hospitalId)
            .execute();

        // If exactly one unit was not reserved, undo the transaction.
        if (updateResult.getAffectedItemsCount() != 1) {
            session->rollback();
            return false;
        }

        // Record the reservation in the same transaction.
        schema.getTable("blood_transactions")
            .insert(
                "unit_id",
                "hospital_id",
                "transaction_type",
                "quantity",
                "reference_id",
                "notes"
            )
            .values(
                unitId,
                hospitalId,
                "RESERVATION",
                1,
                referenceId,
                notes
            )
            .execute();

        session->commit();

        std::cout << "Blood unit " << unitId
                  << " successfully reserved.\n";

        return true;
    }
    catch (const std::exception& e) {
        try {
            session->rollback();
        }
        catch (...) {
            // Preserve the original failure.
        }

        std::cerr << "Reservation failed: "
                  << e.what() << '\n';

        return false;
    }
}



bool BloodBankRepository::completeTransfusion(
    const std::string& unitId,
    int hospitalId,
    const std::string& referenceId,
    const std::string& notes
) {
    if (unitId.empty() || hospitalId <= 0 || referenceId.empty()) {
        return false;
    }

    auto session = database.getSession();
    auto schema = session->getSchema(database.getDatabase());

    try {
        session->startTransaction();

        // Complete transfusion only for a reserved,
        // unexpired unit belonging to this hospital.
        auto updateResult = schema.getTable("blood_units")
            .update()
            .set("status", "TRANSFUSED")
            .where(
                "unit_id = :unitId "
                "AND hospital_id = :hospitalId "
                "AND status = 'RESERVED' "
                "AND expiry_date >= CURDATE()"
            )
            .bind("unitId", unitId)
            .bind("hospitalId", hospitalId)
            .execute();

        if (updateResult.getAffectedItemsCount() != 1) {
            session->rollback();
            return false;
        }

        // Record the completed transfusion atomically
        // with the status change.
        schema.getTable("blood_transactions")
            .insert(
                "unit_id",
                "hospital_id",
                "transaction_type",
                "quantity",
                "reference_id",
                "notes"
            )
            .values(
                unitId,
                hospitalId,
                "TRANSFUSION",
                1,
                referenceId,
                notes
            )
            .execute();

        session->commit();

        std::cout << "Blood unit " << unitId
                  << " successfully marked as TRANSFUSED.\n";

        return true;
    }
    catch (const std::exception& e) {
        try {
            session->rollback();
        }
        catch (...) {
            // Preserve the original exception.
        }

        std::cerr << "Transfusion completion failed: "
                  << e.what() << '\n';

        return false;
    }
}


bool BloodBankRepository::releaseReservation(
    const std::string& unitId,
    int hospitalId,
    const std::string& referenceId,
    const std::string& notes
) {
    if (unitId.empty() || hospitalId <= 0 || referenceId.empty()) {
        return false;
    }

    auto session = database.getSession();
    auto schema = session->getSchema(database.getDatabase());

    try {
        session->startTransaction();

        // Release only an unexpired reservation belonging
        // to the specified hospital.
        auto updateResult = schema.getTable("blood_units")
            .update()
            .set("status", "AVAILABLE")
            .where(
                "unit_id = :unitId "
                "AND hospital_id = :hospitalId "
                "AND status = 'RESERVED' "
                "AND expiry_date >= CURDATE()"
            )
            .bind("unitId", unitId)
            .bind("hospitalId", hospitalId)
            .execute();

        // If the unit wasn't released, do not create an audit event.
        if (updateResult.getAffectedItemsCount() != 1) {
            session->rollback();
            return false;
        }

        // Record the release in the same database transaction.
        schema.getTable("blood_transactions")
            .insert(
                "unit_id",
                "hospital_id",
                "transaction_type",
                "quantity",
                "reference_id",
                "notes"
            )
            .values(
                unitId,
                hospitalId,
                "RESERVATION_RELEASE",
                1,
                referenceId,
                notes
            )
            .execute();

        session->commit();

        std::cout << "RELEASED|" << unitId
                  << "|" << hospitalId
                  << "|" << referenceId << '\n';

        return true;
    }
    catch (const std::exception& e) {
        try {
            session->rollback();
        }
        catch (...) {
            // Preserve the original failure.
        }

        std::cerr << "Reservation release failed: "
                  << e.what() << '\n';

        return false;
    }
}



bool BloodBankRepository::allocateUnit(
    const std::string& unitId,
    int hospitalId,
    const std::string& transactionType,
    int quantity,
    const std::string& referenceId,
    const std::string& notes
) {
    if (unitId.empty() ||
        hospitalId <= 0 ||
        transactionType.empty() ||
        quantity != 1 ||
        referenceId.empty()) {
        std::cerr << "Error: Invalid allocation arguments."
                  << std::endl;
        return false;
    }

    mysqlx::Session* session = database.getSession();

    if (!session) {
        std::cerr << "Error: Database session is not available."
                  << std::endl;
        return false;
    }

    bool transactionStarted = false;

    try {
        mysqlx::Schema schema =
            session->getSchema(database.getDatabase());

        mysqlx::Table bloodUnits = schema.getTable("blood_units");
        mysqlx::Table transactions =
            schema.getTable("blood_transactions");

        session->startTransaction();
        transactionStarted = true;

        auto result = bloodUnits.update()
            .set("status", "TRANSFUSED")
            .where(
                "unit_id = :unitId "
                "AND hospital_id = :hospitalId "
                "AND status = 'AVAILABLE' "
                "AND expiry_date >= CURDATE()"
            )
            .bind("unitId", unitId)
            .bind("hospitalId", hospitalId)
            .execute();

        if (result.getAffectedItemsCount() != 1) {
            session->rollback();
            transactionStarted = false;

            std::cerr
                << "Allocation rejected: unit not found, not available, "
                << "expired, or assigned to a different hospital."
                << std::endl;

            return false;
        }

        transactions.insert(
            "unit_id",
            "hospital_id",
            "transaction_type",
            "quantity",
            "reference_id",
            "notes"
        )
        .values(
            unitId,
            hospitalId,
            transactionType,
            quantity,
            referenceId,
            notes
        )
        .execute();

        session->commit();
        transactionStarted = false;

        std::cout << "Atomic allocation committed successfully."
                  << std::endl;

        return true;
    }
    catch (const mysqlx::Error& error) {
        if (transactionStarted) {
            try {
                session->rollback();
            }
            catch (...) {
                // Preserve the original error.
            }
        }

        std::cerr << "Allocation failed: "
                  << error.what() << std::endl;
        return false;
    }
    catch (const std::exception& error) {
        if (transactionStarted) {
            try {
                session->rollback();
            }
            catch (...) {
                // Preserve the original error.
            }
        }

        std::cerr << "Unexpected allocation error: "
                  << error.what() << std::endl;
        return false;
    }
}
