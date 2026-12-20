#include "../include/DatabaseManager.h"

#include <iostream>


// ==================================================
// Constructor
// ==================================================

DatabaseManager::DatabaseManager(
    const std::string& host,
    unsigned int port,
    const std::string& user,
    const std::string& password,
    const std::string& database
)
    : host(host),
      user(user),
      password(password),
      database(database),
      port(port),
      session(nullptr) {
}


// ==================================================
// Destructor
// ==================================================

DatabaseManager::~DatabaseManager() {
    disconnect();
}


// ==================================================
// Connect
// ==================================================

bool DatabaseManager::connect() {

    if (session) {
        return true;
    }

    try {

        std::cout
            << "Connecting to MySQL..."
            << std::endl;

        session = std::make_unique<mysqlx::Session>(
            host,
            port,
            user,
            password
        );

        if (!session) {

            std::cerr
                << "Failed to create MySQL session."
                << std::endl;

            return false;
        }


        // Verify/access the HERA database.

        session->getSchema(
            database,
            true
        );


        std::cout
            << "Successfully connected to MySQL."
            << std::endl;

        std::cout
            << "Database: "
            << database
            << std::endl;

        return true;
    }
    catch (const mysqlx::Error& error) {

        std::cerr
            << "MySQL connection error: "
            << error.what()
            << std::endl;

        session.reset();

        return false;
    }
    catch (const std::exception& error) {

        std::cerr
            << "Unexpected database error: "
            << error.what()
            << std::endl;

        session.reset();

        return false;
    }
}


// ==================================================
// Disconnect
// ==================================================

void DatabaseManager::disconnect() {

    if (!session) {
        return;
    }

    try {

        session->close();

    }
    catch (const mysqlx::Error& error) {

        std::cerr
            << "Error while closing MySQL session: "
            << error.what()
            << std::endl;
    }

    session.reset();
}


// ==================================================
// Check Connection
// ==================================================

bool DatabaseManager::isConnected() const {

    return session != nullptr;
}


// ==================================================
// Get MySQL Session
// ==================================================

mysqlx::Session*
DatabaseManager::getSession() {

    return session.get();
}


// ==================================================
// Get Host
// ==================================================

const std::string&
DatabaseManager::getHost() const {

    return host;
}


// ==================================================
// Get Port
// ==================================================

unsigned int
DatabaseManager::getPort() const {

    return port;
}


// ==================================================
// Get User
// ==================================================

const std::string&
DatabaseManager::getUser() const {

    return user;
}


// ==================================================
// Get Database
// ==================================================

const std::string&
DatabaseManager::getDatabase() const {

    return database;
}