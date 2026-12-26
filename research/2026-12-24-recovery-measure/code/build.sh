cd $1; O=/tmp/w/obj_$(basename $1); mkdir -p $O
F="-O3 -DNDEBUG -std=c++17 -fPIC -fvisibility=hidden -DRAIL_RECOVERY_CORE_VERSION=\\\"0.1.0\\\" -Icpp/include $(python3 -m pybind11 --includes)"
ls cpp/src/*.cpp cpp/src/pricing/*.cpp cpp/src/ordering/*.cpp | xargs -P4 -I{} sh -c "g++ $F -c {} -o $O/\$(echo {}|tr / _).o 2>&1 | grep -m3 error:"
g++ -shared $O/*.o -o src/rail_recovery/_lns_core$(python3 -c "import sysconfig;print(sysconfig.get_config_var('EXT_SUFFIX'))") && echo built
