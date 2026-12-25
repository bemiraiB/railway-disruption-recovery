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
  src/repair_solver.cpp
  src/pps/pps_graph.cpp
  src/pps/pps_solver.cpp
  src/pps/pps_swap.cpp
  src/pps/pps_clear.cpp
  src/pricing/price_table.cpp
  src/pricing/priced_search.cpp
  src/pricing/interval_search.cpp
  src/pricing/hard_targets.cpp
  src/pricing/resource_pricing.cpp
  src/pricing/rail_sections.cpp
  src/pricing/section_prices.cpp
  src/pricing/timetable_start.cpp
  src/pricing/clash_repair.cpp
  src/pricing/session_pricing.cpp
  src/recovery/occupancy.cpp
  src/recovery/mix_board.cpp
  src/recovery/mix_improver.cpp
  src/recovery/safe_mix.cpp
  src/recovery/collision_groups.cpp
  src/recovery/collision_search.cpp
  src/recovery/partial_replan.cpp
  src/recovery/push_repair.cpp
  src/recovery/push_search.cpp
  src/recovery/session_recovery.cpp
  src/ordering/order_graph.cpp
  src/ordering/order_ranks.cpp
  src/ordering/order_closure.cpp
  src/ordering/order_graph_store.cpp
  src/ordering/gap_search.cpp
  src/ordering/order_search.cpp
  src/ordering/session_ordering.cpp)
target_include_directories(rail_recovery_core PUBLIC include)
set_target_properties(rail_recovery_core PROPERTIES POSITION_INDEPENDENT_CODE ON)
target_include_directories(rail_recovery_core PRIVATE src)  # src/pps

# Python extension module.
pybind11_add_module(_lns_core
  src/bindings.cpp
  src/bindings_pricing.cpp
  src/bindings_ordering.cpp
  src/bindings_prices.cpp
  src/bindings_recovery.cpp)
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

# Optional: the original MAPF-LNS first-plan solvers (EECBS, PPS, PP), built unchanged
# from the third_party/mapf_lns submodule. Their USC Research License allows only
# educational, research and non-profit use, so this is off by default; a build with it
# on is for non-commercial use only. Needs Boost (headers) and Eigen 3.3.
#   pip install -e . -Ccmake.define.RAIL_WITH_MAPF_LNS=ON
option(RAIL_WITH_MAPF_LNS "Build the original MAPF-LNS first-plan solvers (non-commercial)" OFF)
if(RAIL_WITH_MAPF_LNS)
  set(MAPF_LNS_DIR ${CMAKE_CURRENT_SOURCE_DIR}/../third_party/mapf_lns)
  if(NOT EXISTS ${MAPF_LNS_DIR}/inc/LNS.h)
    message(FATAL_ERROR "RAIL_WITH_MAPF_LNS: run git submodule update --init third_party/mapf_lns")
  endif()
  find_package(Boost REQUIRED)
  find_package(Eigen3 3.3 REQUIRED NO_MODULE)
  file(GLOB MAPF_LNS_SOURCES ${MAPF_LNS_DIR}/src/*.cpp ${MAPF_LNS_DIR}/src/CBS/*.cpp
       ${MAPF_LNS_DIR}/src/PIBT/*.cpp)
  list(FILTER MAPF_LNS_SOURCES EXCLUDE REGEX ".*/driver\\.cpp$")  # their command line
  pybind11_add_module(_mapf_lns mapf_lns_link/first_plan_binding.cpp ${MAPF_LNS_SOURCES})
  target_include_directories(_mapf_lns PRIVATE ${MAPF_LNS_DIR}/inc ${MAPF_LNS_DIR}/inc/CBS
                             ${MAPF_LNS_DIR}/inc/PIBT)
  target_link_libraries(_mapf_lns PRIVATE Boost::headers Eigen3::Eigen)
  # Their code includes <eigen3/Eigen/Core>, so the folder above Eigen's is needed too.
  get_target_property(EIGEN_DIRS Eigen3::Eigen INTERFACE_INCLUDE_DIRECTORIES)
  foreach(dir ${EIGEN_DIRS})
    get_filename_component(parent ${dir} DIRECTORY)
    target_include_directories(_mapf_lns PRIVATE ${parent})
  endforeach()
  set_target_properties(_mapf_lns PROPERTIES CXX_STANDARD 14)  # their code needs C++14
  if(MSVC)
    target_compile_options(_mapf_lns PRIVATE /EHsc /bigobj /w
      /FI${CMAKE_CURRENT_SOURCE_DIR}/mapf_lns_link/msvc_compat.h)
    target_compile_definitions(_mapf_lns PRIVATE NOMINMAX _USE_MATH_DEFINES)
  endif()
  if(DEFINED SKBUILD_PROJECT_NAME)
    install(TARGETS _mapf_lns LIBRARY DESTINATION rail_recovery)
  endif()
endif()
