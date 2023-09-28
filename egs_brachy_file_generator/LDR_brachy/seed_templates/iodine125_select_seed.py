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


AIR_KERMA_STRENGTH = 4.0042e-12 * 1.0168


EGS_BRACHY_SOURCE_GEO = Template("""
	:start geometry:
		name         = lib_source
		library      = egs_glib
		include file = ${path_to_egs_folder}/lib/geometry/sources/I125_LDR/SelectSeed_130.002/SelectSeed_130.002_wrapped.geom
	:stop geometry:

	:start geometry:
		name          = ultimate_geom
		library       = egs_autoenvelope
		base geometry = phantom
		:start inscribed geometry:
			inscribed geometry name = lib_source
			:start transformations:
				include file = ${transfomation_file_path}
			:stop transformations:
			:start region discovery:
				action                           = discover
				density of random points (cm^-3) = 1e8
				include file                     = ${path_to_egs_folder}/lib/geometry/sources/I125_LDR/SelectSeed_130.002/boundary.shape
			:stop region discovery:
		:stop inscribed geometry:
	:stop geometry:
""")

EGS_BRACHY_SOURCE_GEO_TG43 = Template("""
	:start geometry:
		name         = lib_source
		library      = egs_glib
		include file = ${path_to_egs_folder}/lib/geometry/sources/I125_LDR/SelectSeed_130.002/SelectSeed_130.002_wrapped.geom
	:stop geometry:

	:start geometry:
		name          = ultimate_geom
		library       = egs_autoenvelope
		type 	      = EGS_ASwitchedEnvelope
		base geometry = phantom
		:start inscribed geometry:
			inscribed geometry name = lib_source
			:start transformations:
				include file = ${transfomation_file_path}
			:stop transformations:
			:start region discovery:
				action                           = discover
				density of random points (cm^-3) = 1e8
				include file                     = ${path_to_egs_folder}/lib/geometry/sources/I125_LDR/SelectSeed_130.002/boundary.shape
			:stop region discovery:
		:stop inscribed geometry:
	:stop geometry:
	
	source envelope geometry = ultimate_geom
""")

EGS_BRACHY_SOURCE_DEF = Template("""
#----------------------------------------------------------------------------------------------------
:start volume correction:
	:start source volume correction:
		 correction type                  = correct
		 density of random points (cm^-3) = 1e8
		 include file                     = ${path_to_egs_folder}/lib/geometry/sources/I125_LDR/SelectSeed_130.002/boundary.shape
		 total coverage threshold %       = 99.9%
	:stop source volume correction:
:stop volume correction:
#---------------------------------------------------------------------------------------------------------
:start source definition:
    :start source:
        library = egs_isotropic_source
        name = lib_source
        charge = 0
        include file = ${path_to_egs_folder}/lib/geometry/sources/I125_LDR/SelectSeed_130.002/SelectSeed_130.002.shape
        :start spectrum:
            type = tabulated spectrum
            spectrum file = ${path_to_egs_folder}/lib/spectra/I125_NCRP_line.spectrum
        :stop spectrum:
    :stop source:
    :start transformations:       
	    include file = ${transfomation_file_path}
    :stop transformations:
    simulation source = lib_source
:stop source definition:
#---------------------------------------------------------------------------------------------------------
""")