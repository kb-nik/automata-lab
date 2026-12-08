cmake_minimum_required(VERSION 3.19)
project(thompson_cli LANGUAGES CXX)

find_package(Qt6 6.5 REQUIRED COMPONENTS Core)

add_executable(thompson ../../main.cpp)
target_compile_features(thompson PRIVATE cxx_std_17)
target_link_libraries(thompson PRIVATE Qt6::Core)
