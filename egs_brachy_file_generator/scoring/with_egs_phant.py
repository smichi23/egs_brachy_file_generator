from string import Template

SCORER_WITH_EGS_PHANT = Template("""
#----------------------------------------------------------------------------------------------------
:start scoring options:
	score energy deposition = no
	muen file               = ${egs_folder_path}/lib/muen/brachy_xcom_1.5MeV_egsphant.muendat
	muen for media          = CALCIFICATION ${list_of_materials}
	dose scaling factor     = 1.0
:stop scoring options:
#----------------------------------------------------------------------------------------------------
""")