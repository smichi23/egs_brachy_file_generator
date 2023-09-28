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

EGS_BRACHY_RUN_CONTEXT = Template("""
#----------------------------------------------------------------------------------------------------
:start run control:
	ncase                = ${nb_photon}
	nbatch               = ${nb_batch}
	nchunk               = ${nb_chunk}
	calculation          = first
	geometry error limit = 250
	egsdat file format   = text
:stop run control:
#----------------------------------------------------------------------------------------------------
:start run mode:
	run mode = ${run_mode}
:stop run mode:
#----------------------------------------------------------------------------------------------------
:start media definition:
	AE                 = 2
	UE                 = 2.012
	AP                 = 0.001
	UP                 = 1.500
	material data file = ${egs_brachy_folder}/lib/media/material.dat
:stop media definition:
#----------------------------------------------------------------------------------------------------
""")
