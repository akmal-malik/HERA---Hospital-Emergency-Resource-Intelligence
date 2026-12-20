#ifndef BLOOD_UNIT_H
#define BLOOD_UNIT_H

#include <string>

class BloodUnit {
private:

    // ==========================================
    // IDENTITY
    // ==========================================

    std::string unitId;


    // ==========================================
    // HOSPITAL
    // ==========================================

    int hospitalId;


    // ==========================================
    // BLOOD GROUP
    // ==========================================

    int bloodGroupId;

    std::string bloodGroup;


    // ==========================================
    // BLOOD UNIT LIFECYCLE
    // ==========================================

    std::string collectionDate;

    std::string expiryDate;


    // ==========================================
    // STORAGE LOCATION
    // ==========================================

    std::string fridgeId;

    std::string shelfId;

    int slotNumber;


    // ==========================================
    // STATUS
    // ==========================================

    std::string status;


    // ==========================================
    // DONOR
    // ==========================================

    std::string donorId;


public:

    // ==========================================
    // CONSTRUCTORS
    // ==========================================

    BloodUnit();

    BloodUnit(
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
    );


    // ==========================================
    // GETTERS
    // ==========================================

    const std::string& getUnitId() const;

    int getHospitalId() const;

    int getBloodGroupId() const;

    const std::string& getBloodGroup() const;

    const std::string& getCollectionDate() const;

    const std::string& getExpiryDate() const;

    const std::string& getFridgeId() const;

    const std::string& getShelfId() const;

    int getSlotNumber() const;

    const std::string& getStatus() const;

    const std::string& getDonorId() const;


    // ==========================================
    // SETTERS
    // ==========================================

    void setHospitalId(int hospitalId);

    void setBloodGroupId(int bloodGroupId);

    void setCollectionDate(
        const std::string& collectionDate
    );

    void setExpiryDate(
        const std::string& expiryDate
    );

    void setFridgeId(
        const std::string& fridgeId
    );

    void setShelfId(
        const std::string& shelfId
    );

    void setSlotNumber(int slotNumber);

    void setStatus(
        const std::string& status
    );

    void setDonorId(
        const std::string& donorId
    );


    // ==========================================
    // DISPLAY
    // ==========================================

    void display() const;
};


// ============================================================
// FEFO COMPARATOR
// ============================================================
//
// Earlier expiry date = higher priority.
//
// Example:
//
// 2026-10-10
// 2026-10-20
// 2026-11-05
//
// 2026-10-10 will be allocated first.
// ============================================================

struct CompareBloodUnits {

    bool operator()(
        const BloodUnit& a,
        const BloodUnit& b
    ) const;
};

#endif