cmake_minimum_required(VERSION 3.20)
project(textstat VERSION 1.2.0 LANGUAGES C)

set(CMAKE_C_STANDARD 23)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

option(TEXTSTAT_SANITIZE "Build with AddressSanitizer and UBSan" OFF)

include(GNUInstallDirs)
enable_testing()

add_library(ts_options INTERFACE)
target_compile_options(ts_options INTERFACE -Wall -Wextra -Wpedantic -g)
if(TEXTSTAT_SANITIZE)
  target_compile_options(ts_options INTERFACE -fsanitize=address,undefined -fno-sanitize-recover=all)
  target_link_options(ts_options INTERFACE -fsanitize=address,undefined)
endif()

configure_file(src/ts_version.h.in ${CMAKE_CURRENT_BINARY_DIR}/generated/ts_version.h @ONLY)

add_library(textstat STATIC src/ts.c)
target_include_directories(textstat
  PUBLIC
    $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
    $<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}>
  PRIVATE
    ${CMAKE_CURRENT_SOURCE_DIR}/src
    ${CMAKE_CURRENT_BINARY_DIR}/generated)
target_link_libraries(textstat PRIVATE ts_options)

add_library(textstat_shared SHARED src/ts.c)
set_target_properties(textstat_shared PROPERTIES
  OUTPUT_NAME textstat
  C_VISIBILITY_PRESET hidden
  VERSION ${PROJECT_VERSION}
  SOVERSION ${PROJECT_VERSION_MAJOR})
target_compile_definitions(textstat_shared PRIVATE TS_BUILD_SHARED)
target_include_directories(textstat_shared
  PUBLIC
    $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
    $<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}>
  PRIVATE
    ${CMAKE_CURRENT_SOURCE_DIR}/src
    ${CMAKE_CURRENT_BINARY_DIR}/generated)
target_link_libraries(textstat_shared PRIVATE ts_options)

add_executable(tsstat src/main.c)
target_link_libraries(tsstat PRIVATE textstat ts_options)

add_executable(ts_unit tests/test_main.c)
target_include_directories(ts_unit PRIVATE tests)
target_link_libraries(ts_unit PRIVATE textstat ts_options)

add_test(NAME unit COMMAND ts_unit)

add_test(NAME cli_words COMMAND tsstat ${CMAKE_CURRENT_SOURCE_DIR}/data/sample.txt)
set_tests_properties(cli_words PROPERTIES
  PASS_REGULAR_EXPRESSION "lines=3 words=11 bytes=56")

add_test(NAME compile_commands
  COMMAND ${CMAKE_CURRENT_SOURCE_DIR}/tests/check_compile_commands.sh ${CMAKE_BINARY_DIR})

add_test(NAME symbols
  COMMAND ${CMAKE_CURRENT_SOURCE_DIR}/tests/check_symbols.sh $<TARGET_FILE:textstat_shared>)

configure_file(textstat.pc.in ${CMAKE_CURRENT_BINARY_DIR}/textstat.pc @ONLY)

install(TARGETS textstat textstat_shared tsstat
  RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR}
  LIBRARY DESTINATION ${CMAKE_INSTALL_LIBDIR}
  ARCHIVE DESTINATION ${CMAKE_INSTALL_LIBDIR})
install(FILES include/textstat/textstat.h DESTINATION ${CMAKE_INSTALL_INCLUDEDIR}/textstat)
install(FILES ${CMAKE_CURRENT_BINARY_DIR}/textstat.pc
  DESTINATION ${CMAKE_INSTALL_LIBDIR}/pkgconfig)

add_test(NAME install
  COMMAND ${CMAKE_CURRENT_SOURCE_DIR}/tests/check_install.sh ${CMAKE_BINARY_DIR})
