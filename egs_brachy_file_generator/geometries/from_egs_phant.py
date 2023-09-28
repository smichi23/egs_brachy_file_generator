# Copyright (C) 2023 Samuel Ouellet and Luc Beaulieu

# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.

# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.

# You should have received a copy of the GNU Affero General Public License
# along with this program. If not, see <https://www.gnu.org/licenses/>.

from string import Template

EGS_BRACHY_GEO_FROM_PHANT = Template("""
:start geometry definition:
    :start geometry:
		name          = phantom
		library       = egs_glib
		type          = egsphant
		egsphant file = ${egs_phant_compress_path}
		density file  = ${path_to_egs_folder}/lib/media/material.dat
    :stop geometry:

${source_geo}

	source geometries   = lib_source
	phantom geometries  = phantom
	simulation geometry = ultimate_geom
:stop geometry definition:
""")


EGS_BRACHY_GEO_FROM_PHANT_IN_WATER_CUBE = Template("""
:start geometry definition:
	:start geometry:
		name          = unwrapped_phantom
		library       = egs_glib
		type          = egsphant
	 	egsphant file = ${egs_phant_compress_path}
		density file  = ${path_to_egs_folder}/lib/media/material.dat
	:stop geometry:
	:start geometry:
        	name        = grid_wrapper
        	library     = egs_box
        	box size    = ${wrapper_x} ${wrapper_y} ${wrapper_z}
        	:start media input:
            		media = WATER_1.000
        	:stop media input:
        	:start transformation: 
            		translation = ${wrapper_trans_x} ${wrapper_trans_y} ${wrapper_trans_z}
        	:stop transformation:
	:stop geometry:
    :start geometry:
        name        = phantom
        library     = egs_gunion
        geometries = unwrapped_phantom grid_wrapper
    :stop geometry:

${source_geo}

	source geometries   = lib_source
	phantom geometries  = unwrapped_phantom
	simulation geometry = ultimate_geom
:stop geometry definition:
""")