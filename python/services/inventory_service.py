from datetime import date

from python.database.db_connection import get_db_connection


def get_active_hospitals():
    """Return active hospitals for inventory forms."""
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT hospital_id, hospital_code, hospital_name
            FROM hospitals
            WHERE is_active = 1
            ORDER BY hospital_name
        """)
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()


def get_blood_groups():
    """Return blood groups registered in HERA."""
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT blood_group_id, blood_group
            FROM blood_groups
            ORDER BY blood_group_id
        """)
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()


def add_blood_unit(
    unit_id,
    hospital_id,
    blood_group_id,
    collection_date,
    expiry_date,
    fridge_id=None,
    shelf_id=None,
    slot_number=None,
    donor_id=None,
    connection_factory=None,
):
    """Register a new blood unit in MySQL."""
    unit_id = unit_id.strip()

    if not unit_id:
        raise ValueError("Unit ID is required.")

    if collection_date > date.today():
        raise ValueError("Collection date cannot be in the future.")

    if expiry_date <= collection_date:
        raise ValueError("Expiry date must be after collection date.")

    if expiry_date < date.today():
        raise ValueError("Cannot register a unit that is already expired.")

    connection = (
    connection_factory or get_db_connection
    )()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT blood_group FROM blood_groups "
            "WHERE blood_group_id = %s",
            (blood_group_id,),
        )
        group = cursor.fetchone()

        if not group:
            raise ValueError("Selected blood group does not exist.")

        cursor.execute(
            "SELECT hospital_id FROM hospitals "
            "WHERE hospital_id = %s AND is_active = 1",
            (hospital_id,),
        )
        hospital = cursor.fetchone()

        if not hospital:
            raise ValueError("Selected hospital is not active.")

        cursor.execute("""
            INSERT INTO blood_units (
                unit_id,
                hospital_id,
                blood_group_id,
                blood_group,
                collection_date,
                expiry_date,
                fridge_id,
                shelf_id,
                slot_number,
                status,
                donor_id
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s,
                    'AVAILABLE', %s)
        """, (
            unit_id,
            hospital_id,
            blood_group_id,
            group["blood_group"],
            collection_date,
            expiry_date,
            fridge_id or None,
            shelf_id or None,
            slot_number,
            donor_id or None,
        ))

        connection.commit()
        return unit_id

    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()


def get_blood_inventory(hospital_id=None, blood_group=None, status=None):
    """Retrieve inventory with hospital names and allocation eligibility."""
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    conditions = []
    params = []

    if hospital_id is not None:
        conditions.append("bu.hospital_id = %s")
        params.append(hospital_id)

    if blood_group:
        conditions.append("bu.blood_group = %s")
        params.append(blood_group)

    if status:
        conditions.append("bu.status = %s")
        params.append(status)

    where_clause = (
        "WHERE " + " AND ".join(conditions)
        if conditions else ""
    )

    query = f"""
        SELECT
            bu.unit_id,
            bu.hospital_id,
            h.hospital_name,
            bu.blood_group,
            bu.collection_date,
            bu.expiry_date,
            bu.status,
            bu.fridge_id,
            bu.shelf_id,
            bu.slot_number,
            CASE
                WHEN bu.status = 'AVAILABLE'
                     AND bu.expiry_date >= CURRENT_DATE()
                THEN 1 ELSE 0
            END AS allocation_eligible
        FROM blood_units AS bu
        JOIN hospitals AS h
            ON h.hospital_id = bu.hospital_id
        {where_clause}
        ORDER BY bu.expiry_date ASC, h.hospital_name, bu.unit_id
    """

    try:
        cursor.execute(query, params)
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()
