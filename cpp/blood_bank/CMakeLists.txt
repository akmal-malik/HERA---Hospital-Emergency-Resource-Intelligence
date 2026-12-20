
cmake_minimum_required(VERSION 3.16)

project(HERA_BloodBank
    VERSION 1.0
    LANGUAGES CXX
)

# ==================================================
# C++ Configuration
# ==================================================

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

# ==================================================
# Homebrew Dependencies
# ==================================================

# OpenSSL is discovered through CMake package configuration.
# Set OPENSSL_ROOT_DIR when using a non-standard installation.

# ==================================================
# Dependencies
# ==================================================

find_package(OpenSSL REQUIRED)

# Use CMake's resolved OpenSSL targets for MySQL Connector/C++.
# Prevent duplicate raw -lssl and -lcrypto linker flags.
if(NOT TARGET mysql::openssl)
    add_library(mysql_concpp_openssl INTERFACE)
    target_link_libraries(
        mysql_concpp_openssl
        INTERFACE
            OpenSSL::SSL
            OpenSSL::Crypto
    )
    add_library(mysql::openssl ALIAS mysql_concpp_openssl)
endif()

find_package(mysql-concpp REQUIRED)
find_package(Threads REQUIRED)

# ==================================================
# Shared Source Files
# ==================================================

set(HERA_COMMON_SOURCES
    src/BloodUnit.cpp
    src/BloodBankManager.cpp
    src/DatabaseManager.cpp
    src/BloodBankRepository.cpp
)

# ==================================================
# Shared Target Configuration
# ==================================================

function(configure_hera_target target_name)
    target_include_directories(
        ${target_name}
        PRIVATE
            ${CMAKE_CURRENT_SOURCE_DIR}/include
    )

    target_link_libraries(
        ${target_name}
        PRIVATE
            mysql::concpp
            OpenSSL::SSL
            OpenSSL::Crypto
    )

    if(CMAKE_CXX_COMPILER_ID MATCHES "Clang|GNU")
        target_compile_options(
            ${target_name}
            PRIVATE
                -Wall
                -Wextra
                -Wpedantic
        )
    endif()
endfunction()

# ==================================================
# Main Workflow Executable
# ==================================================

add_executable(
    hera_blood_bank
    src/main.cpp
    ${HERA_COMMON_SOURCES}
)

configure_hera_target(hera_blood_bank)

# ==================================================
# Duplicate Allocation Test Executable
# ==================================================

add_executable(
    duplicate_allocation_test
    src/duplicate_allocation_test.cpp
    ${HERA_COMMON_SOURCES}
)

configure_hera_target(duplicate_allocation_test)

# ==================================================
# Expired Allocation Test Executable
# ==================================================

add_executable(
    expired_allocation_test
    src/expired_allocation_test.cpp
    ${HERA_COMMON_SOURCES}
)

configure_hera_target(expired_allocation_test)

# ==================================================
# Read-only FEFO Selection Executable
# ==================================================

add_executable(
    fefo_selection
    src/fefo_selection.cpp
    ${HERA_COMMON_SOURCES}
)

configure_hera_target(fefo_selection)

# ==================================================
# Transactional Reservation Test Executable
# ==================================================

add_executable(
    reservation_test
    src/reservation_test.cpp
    ${HERA_COMMON_SOURCES}
)

configure_hera_target(reservation_test)



# ==================================================
# Transfusion Completion Test Executable
# ==================================================

add_executable(
    transfusion_test
    src/transfusion_test.cpp
    ${HERA_COMMON_SOURCES}
)

configure_hera_target(transfusion_test)


# ==================================================
# Concurrent Reservation Test Executable
# ==================================================

add_executable(
    reservation_concurrency_test
    src/reservation_concurrency_test.cpp
    ${HERA_COMMON_SOURCES}
)

configure_hera_target(reservation_concurrency_test)

target_link_libraries(
    reservation_concurrency_test
    PRIVATE
        Threads::Threads
)

# ==================================================
# Inventory Safety Test Executable
# ==================================================

add_executable(
    inventory_safety_test
    src/inventory_safety_test.cpp
    ${HERA_COMMON_SOURCES}
)

configure_hera_target(inventory_safety_test)

# ==================================================
# C++ Inventory Command Interface (development)
# ==================================================

add_executable(
    inventory_cli
    src/inventory_cli.cpp
    ${HERA_COMMON_SOURCES}
)

configure_hera_target(inventory_cli)


# ==================================================
# Database-independent Unit Tests
# ==================================================

enable_testing()

add_executable(
    hera_unit_tests
    tests/test_blood_bank.cpp
    src/BloodBankManager.cpp
    src/BloodUnit.cpp
)

target_include_directories(
    hera_unit_tests
    PRIVATE
        ${CMAKE_CURRENT_SOURCE_DIR}/include
)

add_test(
    NAME hera_unit_tests
    COMMAND hera_unit_tests
)
