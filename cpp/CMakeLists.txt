cmake_minimum_required(VERSION 3.20)

project(rail_recovery_core
  VERSION 0.1.0
  DESCRIPTION "C++ core and Python bindings for the MAPF-LNS replanner"
  LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
  set(CMAKE_BUILD_TYPE Release CACHE STRING "Build type" FORCE)
endif()

# pybind11 is found from the active Python environment. When the package is
# installed with pip, scikit-build-core provides it automatically. For a
# standalone build:
#   cmake -S cpp -B build -Dpybind11_DIR="$(python -m pybind11 --cmakedir)"
find_package(Python 3.10 COMPONENTS Interpreter Development.Module REQUIRED)
find_package(pybind11 CONFIG REQUIRED)

# Planner library, independent of Python.
add_library(rail_recovery_core STATIC
  src/rail_graph.cpp
  src/reservation_table.cpp
  src/space_time_astar.cpp
  src/delay_propagation.cpp
  src/lns_session.cpp
  src/lns_loop.cpp
  src/initial_solution.cpp
  src/neighbourhood.cpp
  src/neighbourhood_mapf_lns.cpp
  src/repair_solver.cpp)
target_include_directories(rail_recovery_core PUBLIC include)
set_target_properties(rail_recovery_core PROPERTIES POSITION_INDEPENDENT_CODE ON)

# Python extension module.
pybind11_add_module(_lns_core src/bindings.cpp)
target_link_libraries(_lns_core PRIVATE rail_recovery_core)
target_compile_definitions(_lns_core PRIVATE RAIL_RECOVERY_CORE_VERSION="${PROJECT_VERSION}")

foreach(target rail_recovery_core _lns_core)
  if(MSVC)
    target_compile_options(${target} PRIVATE /W4 /permissive-)
  else()
    target_compile_options(${target} PRIVATE -Wall -Wextra -Wpedantic)
  endif()
endforeach()

# Installed next to the Python sources as rail_recovery/_lns_core.
if(DEFINED SKBUILD_PROJECT_NAME)
  install(TARGETS _lns_core LIBRARY DESTINATION rail_recovery)
endif()
