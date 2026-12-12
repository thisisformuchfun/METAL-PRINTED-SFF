"""V3 geometry and results for Blender and the site: build/v3_paths.json, docs/data/v3.json (with the V2 vs V3 table).

    /opt/venv/bin/python -m sim.v3.site_data
"""
from sim.v2 import site_data

if __name__ == "__main__":
    site_data.main()
