#ifndef DATABASE_MANAGER_H
#define DATABASE_MANAGER_H

#include <memory>
#include <string>

#include <mysqlx/xdevapi.h>


class DatabaseManager {

private:

    std::string host;
    std::string user;
    std::string password;
    std::string database;

    unsigned int port;

    std::unique_ptr<mysqlx::Session> session;


public:

    DatabaseManager(
        const std::string& host,
        unsigned int port,
        const std::string& user,
        const std::string& password,
        const std::string& database
    );

    ~DatabaseManager();


    // Connection management

    bool connect();

    void disconnect();

    bool isConnected() const;


    // MySQL session

    mysqlx::Session* getSession();


    // Configuration getters

    const std::string& getHost() const;

    unsigned int getPort() const;

    const std::string& getUser() const;

    const std::string& getDatabase() const;
};


#endif