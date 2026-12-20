#include "../include/BloodUnit.h"

#include <iostream>


// ============================================================
// DEFAULT CONSTRUCTOR
// ============================================================

BloodUnit::BloodUnit()
    : unitId(""),
      hospitalId(0),
      bloodGroupId(0),
      bloodGroup(""),
      collectionDate(""),
      expiryDate(""),
      fridgeId(""),
      shelfId(""),
      slotNumber(0),
      status("AVAILABLE"),
      donorId("") {
}


// ============================================================
// PARAMETERIZED CONSTRUCTOR
// ============================================================

BloodUnit::BloodUnit(
    const std::string& unitId,
    int hospitalId,
    int bloodGroupId,
    const std::string& bloodGroup,
    const std::string& collectionDate,
    const std::string& expiryDate,
    const std::string& fridgeId,
    const std::string& shelfId,
    int slotNumber,
    const std::string& status,
    const std::string& donorId
)
    : unitId(unitId),
      hospitalId(hospitalId),
      bloodGroupId(bloodGroupId),
      bloodGroup(bloodGroup),
      collectionDate(collectionDate),
      expiryDate(expiryDate),
      fridgeId(fridgeId),
      shelfId(shelfId),
      slotNumber(slotNumber),
      status(status),
      donorId(donorId) {
}


// ============================================================
// GETTERS
// ============================================================

const std::string&
BloodUnit::getUnitId() const {

    return unitId;
}


int BloodUnit::getHospitalId() const {

    return hospitalId;
}


int BloodUnit::getBloodGroupId() const {

    return bloodGroupId;
}


const std::string&
BloodUnit::getBloodGroup() const {

    return bloodGroup;
}


const std::string&
BloodUnit::getCollectionDate() const {

    return collectionDate;
}


const std::string&
BloodUnit::getExpiryDate() const {

    return expiryDate;
}


const std::string&
BloodUnit::getFridgeId() const {

    return fridgeId;
}


const std::string&
BloodUnit::getShelfId() const {

    return shelfId;
}


int BloodUnit::getSlotNumber() const {

    return slotNumber;
}


const std::string&
BloodUnit::getStatus() const {

    return status;
}


const std::string&
BloodUnit::getDonorId() const {

    return donorId;
}


// ============================================================
// SETTERS
// ============================================================

void BloodUnit::setHospitalId(
    int hospitalId
) {

    this->hospitalId = hospitalId;
}


void BloodUnit::setBloodGroupId(
    int bloodGroupId
) {

    this->bloodGroupId = bloodGroupId;
}


void BloodUnit::setCollectionDate(
    const std::string& collectionDate
) {

    this->collectionDate = collectionDate;
}


void BloodUnit::setExpiryDate(
    const std::string& expiryDate
) {

    this->expiryDate = expiryDate;
}


void BloodUnit::setFridgeId(
    const std::string& fridgeId
) {

    this->fridgeId = fridgeId;
}


void BloodUnit::setShelfId(
    const std::string& shelfId
) {

    this->shelfId = shelfId;
}


void BloodUnit::setSlotNumber(
    int slotNumber
) {

    this->slotNumber = slotNumber;
}


void BloodUnit::setStatus(
    const std::string& status
) {

    this->status = status;
}


void BloodUnit::setDonorId(
    const std::string& donorId
) {

    this->donorId = donorId;
}


// ============================================================
// DISPLAY
// ============================================================

void BloodUnit::display() const {

    std::cout
        << "----------------------------------------\n";

    std::cout
        << "Unit ID       : "
        << unitId
        << '\n';

    std::cout
        << "Hospital ID   : "
        << hospitalId
        << '\n';

    std::cout
        << "Blood Group   : "
        << bloodGroup
        << '\n';

    std::cout
        << "Collection    : "
        << collectionDate
        << '\n';

    std::cout
        << "Expiry Date   : "
        << expiryDate
        << '\n';

    std::cout
        << "Fridge ID     : "
        << fridgeId
        << '\n';

    std::cout
        << "Shelf ID      : "
        << shelfId
        << '\n';

    std::cout
        << "Slot Number   : "
        << slotNumber
        << '\n';

    std::cout
        << "Status        : "
        << status
        << '\n';

    std::cout
        << "Donor ID      : "
        << donorId
        << '\n';

    std::cout
        << "----------------------------------------\n";
}


// ============================================================
// FEFO COMPARATOR
// ============================================================

bool CompareBloodUnits::operator()(
    const BloodUnit& a,
    const BloodUnit& b
) const {

    return a.getExpiryDate()
        > b.getExpiryDate();
}