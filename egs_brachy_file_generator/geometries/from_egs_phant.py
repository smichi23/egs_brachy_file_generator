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
		name          = phantom
		library       = egs_glib
		type          = egsphant
	 	egsphant file = ${egs_phant_compress_path}
		density file  = ${path_to_egs_folder}/lib/media/material.dat
	:stop geometry:
	:start geometry:
        	name        = water_cube
        	library     = egs_box
        	box size    = ${wrapper_x} ${wrapper_y} ${wrapper_z}
        	:start media input:
            		media = Pt90Ir10
        	:stop media input:
        	:start transformation: 
            		translation = ${wrapper_trans_x} ${wrapper_trans_y} ${wrapper_trans_z}
        	:stop transformation:
	:stop geometry:
	
	:start geometry:
		name          = wrapped_phantom
		library       = egs_autoenvelope
		base geometry = water_cube
		type 	      = EGS_ASwitchedEnvelope
		:start inscribed geometry:
			inscribed geometry name = phantom
			:start transformation: 
            		translation = ${wrapper_trans_x} ${wrapper_trans_y} ${wrapper_trans_z}
        	:stop transformation:
			:start region discovery:
				action                           = discover
				density of random points (cm^-3) = 1e5
				:start shape:
                    type = box
                    box size = ${phant_x} ${phant_y} ${phant_z}
                :stop shape:
			:stop region discovery:
		:stop inscribed geometry:
	:stop geometry:

${source_geo}

	source geometries   = lib_source
	phantom geometries  = phantom
	simulation geometry = ultimate_geom
	source envelope geometry = ultimate_geom
:stop geometry definition:
""")