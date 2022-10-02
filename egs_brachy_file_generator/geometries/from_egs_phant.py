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

    :start geometry:  
		name = wrapped_ultimate_geom
		library = egs_genvelope
		base geometry = grid_wrapper
		inscribed geometries = ultimate_geom
	:stop geometry:

	source geometries   = lib_source
	phantom geometries  = phantom
	simulation geometry = wrapped_ultimate_geom
	source envelope geometry = ultimate_geom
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
        	name        = grid_wrapper
        	library     = egs_box
        	box size    = ${wrapper_x} ${wrapper_y} ${wrapper_z}
        	:start media input:
            		media = WATER_0.998
        	:stop media input:
        	:start transformation: 
            		translation = ${wrapper_trans_x} ${wrapper_trans_y} ${wrapper_trans_z}
        	:stop transformation:
	:stop geometry:

${source_geo}

    :start geometry:  
		name = wrapped_ultimate_geom
		library = egs_genvelope
		base geometry = grid_wrapper
		inscribed geometries = ultimate_geom
	:stop geometry:

	source geometries   = lib_source
	phantom geometries  = phantom
	simulation geometry = wrapped_ultimate_geom
	source envelope geometry = ultimate_geom
:stop geometry definition:
""")