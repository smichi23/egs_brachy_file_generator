from string import Template

EGS_BRACHY_RUN_CONTEXT = Template("""
#----------------------------------------------------------------------------------------------------
:start run control:
	ncase                = ${nb_photon}
	nbatch               = ${nb_batch}
	nchunk               = ${nb_chunk}
	calculation          = first
	statistical accuracy sought = ${accuracy}
	geometry error limit = 250
	egsdat file format   = text
:stop run control:
#----------------------------------------------------------------------------------------------------
:start run mode:
	run mode = ${run_mode}
:stop run mode:
#----------------------------------------------------------------------------------------------------
:start media definition:
	AE                 = 2.010
	UE                 = 2.011
	AP                 = 0.001
	UP                 = 1.500
	material data file = ${egs_brachy_folder}/lib/media/material.dat
:stop media definition:
#----------------------------------------------------------------------------------------------------
""")
