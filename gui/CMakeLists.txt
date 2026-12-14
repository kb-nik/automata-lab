cmake_minimum_required(VERSION 3.16)
project(gui LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(Qt6 REQUIRED COMPONENTS Widgets)

set(CMAKE_AUTOMOC ON)  # <-- ДОБАВИТЬ ЭТУ СТРОКУ

add_executable(gui main.cpp)
target_link_libraries(gui PRIVATE Qt6::Widgets)

if(MSVC)
    target_compile_options(gui PRIVATE /utf-8)
endif()