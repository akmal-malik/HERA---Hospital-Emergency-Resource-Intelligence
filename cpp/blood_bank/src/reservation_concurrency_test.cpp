
#include "BloodBankRepository.h"
#include "DatabaseManager.h"

#include <atomic>
#include <condition_variable>
#include <cstdlib>
#include <exception>
#include <iostream>
#include <mutex>
#include <string>
#include <thread>
#include <vector>

int main() {
    // Never allow this test to run against the main database.
    const char* databaseName = std::getenv("HERA_DB_NAME");

    if (databaseName == nullptr ||
        std::string(databaseName) != "hera_test") {
        std::cerr
            << "SAFETY CHECK FAILED: Set HERA_DB_NAME=hera_test.\n";
        return 1;
    }

    const char* host = std::getenv("HERA_DB_HOST");
    const char* port = std::getenv("HERA_DB_PORT");
    const char* user = std::getenv("HERA_DB_USER");
    const char* password = std::getenv("HERA_DB_PASSWORD");

    if (!host || !port || !user || !password) {
        std::cerr << "Missing database environment configuration.\n";
        return 1;
    }

    constexpr int hospitalId = 1;
    const std::string unitId = "HERA-TEST-CONCURRENCY-001";

    std::mutex startMutex;
    std::condition_variable startCondition;
    int readyCount = 0;
    bool startNow = false;

    std::atomic<int> successes{0};
    std::atomic<int> failures{0};

    auto reserveWorker = [&](int workerNumber) {
        try {
            // Each worker gets its own database connection/session.
            DatabaseManager database(
                host,
                static_cast<unsigned int>(std::stoul(port)),
                user,
                password,
                "hera_test"
            );

            if (!database.connect()) {
                std::cerr << "Worker " << workerNumber
                          << ": database connection failed.\n";
                ++failures;
                return;
            }

            BloodBankRepository repository(database);

            // Wait until both workers are ready.
            {
                std::unique_lock<std::mutex> lock(startMutex);
                ++readyCount;
                startCondition.notify_all();

                startCondition.wait(lock, [&] {
                    return startNow;
                });
            }

            const std::string referenceId =
                "TEST-CONCURRENT-REQ-" + std::to_string(workerNumber);

            const bool result = repository.reserveUnit(
                unitId,
                hospitalId,
                referenceId,
                "Concurrent reservation integration test."
            );

            if (result) {
                ++successes;
                std::cout << "Worker " << workerNumber
                          << ": reservation succeeded.\n";
            } else {
                ++failures;
                std::cout << "Worker " << workerNumber
                          << ": reservation rejected.\n";
            }

            database.disconnect();
        }
        catch (const std::exception& error) {
            ++failures;
            std::cerr << "Worker " << workerNumber
                      << " error: " << error.what() << '\n';
        }
    };

    std::cout << "Database: hera_test\n";
    std::cout << "Unit: " << unitId << '\n';
    std::cout << "Starting two concurrent reservation requests...\n";

    std::thread first(reserveWorker, 1);
    std::thread second(reserveWorker, 2);

    {
        std::unique_lock<std::mutex> lock(startMutex);
        startCondition.wait(lock, [&] {
            return readyCount == 2;
        });
        startNow = true;
    }

    startCondition.notify_all();

    first.join();
    second.join();

    std::cout << "\nSuccessful reservations: "
              << successes.load() << '\n';
    std::cout << "Rejected/failed requests: "
              << failures.load() << '\n';

    if (successes.load() == 1 && failures.load() == 1) {
        std::cout
            << "PASS: Exactly one reservation succeeded.\n";
        return 0;
    }

    std::cerr
        << "FAIL: Expected exactly one success and one rejection.\n";
    return 1;
}
