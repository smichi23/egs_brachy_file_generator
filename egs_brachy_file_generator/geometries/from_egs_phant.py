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