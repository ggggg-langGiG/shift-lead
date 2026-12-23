"""Stands the plant again without importing it, then the walking set-up.   SL_SET=full bash tools/ue.sh rebuild.py rebuild"""
import runpy
for f in ('build_level', 'setup_walk'): runpy.run_path(f'C:/Users/justi/Desktop/Shift Lead Unreal/tools/{f}.py', run_name='__main__')
