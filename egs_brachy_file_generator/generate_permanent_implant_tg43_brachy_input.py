import numpy as np
from dicom_rt_context_extractor.storage_objects.rt_plan_storage_classes import LDRBrachyPlan
from dicom_sr_builder.content_sequence_generator import NUM_generator, CodeSequence_generator, TEXT_generator, \
    CODE_generator, CONTAINER_generator

from egs_brachy_file_generator.LDR_brachy import LDR_physics
from egs_brachy_file_generator.generate_permanent_implant_brachy_input import generate_egs_brachy_scorer, \
    generate_egs_brachy_source_definition, _make_egs_phant
from egs_brachy_file_generator.geometries import from_egs_phant
from egs_brachy_file_generator.run_context import EGS_BRACHY_RUN_CONTEXT


def generate_whole_egs_brachy_tg43_input_file(plan: LDRBrachyPlan, total_particles: int,
                                              path_to_transform_file, path_to_save_input_file,
                                              pah_to_egs_folder, egs_phant_file_path, batches=2, chunk=10, add="",
                                              expand_tg45_phantom=40, generate_sr=True, code_version="",
                                              no_struct=False):
    run_context = EGS_BRACHY_RUN_CONTEXT.substitute(nb_photon=total_particles, nb_batch=batches, nb_chunk=chunk,
                                                    egs_brachy_folder=pah_to_egs_folder, accuracy=1,
                                                    run_mode="superposition")
    sources = plan.list_of_sources[0]
    source_def, source_geo, air_kerma_strength, sr_source_sequence = generate_egs_brachy_source_definition(sources,
                                                                                                           path_to_transform_file,
                                                                                                           pah_to_egs_folder,
                                                                                                           generate_sr,
                                                                                                           True)
    source_1_pos = sources.positions[0, :]
    geo_def, offsets, sr_geo_sequence = generate_egs_brachy_geo_string_and_phant(plan,
                                                                                 egs_phant_file_path,
                                                                                 source_geo, pah_to_egs_folder,
                                                                                 source_1_pos,
                                                                                 expand_tg45_phantom,
                                                                                 generate_sr, no_struct)
    physics = LDR_physics.EGS_BRACHY_LDR_PHYSICS.substitute(path_to_egs_folder=pah_to_egs_folder)
    scorer, sr_scorer_sequence = generate_egs_brachy_scorer([], {},
                                                            pah_to_egs_folder, generate_sr, "Clinical Dosegrid")
    if generate_sr:
        number_of_histories = NUM_generator("HAS PROPERTIES",
                                            CodeSequence_generator("30", "CUSTOM", "Number of histories"),
                                            nValue=total_particles)
        physics_package = TEXT_generator("HAS PROPERTIES",
                                         "low_energy_default",
                                         CodeSequence_generator("29", "CUSTOM", "Physics package"))
        code_version = TEXT_generator("HAS PROPERTIES",
                                      code_version,
                                      CodeSequence_generator("29", "CUSTOM", "Version"))

        sr_physics_sequence = CODE_generator("HAS ACQ CONTEXT",
                                             CodeSequence_generator("27", "CUSTOM", "MC transport code"),
                                             CodeSequence_generator("28", "CUSTOM", "egs_brachy"),
                                             [number_of_histories, physics_package, code_version])

        all_sr_sequence = [sr_geo_sequence, sr_source_sequence, sr_scorer_sequence, sr_physics_sequence]
    else:
        all_sr_sequence = None

    text_file = open(path_to_save_input_file, "w")
    text_file.write(run_context + geo_def + source_def + scorer + physics + add)
    text_file.close()

    meta_data_dict = {"image_position_offset": offsets, "dose_factor_offset": 1 / air_kerma_strength}

    return meta_data_dict, all_sr_sequence


def generate_egs_brachy_geo_string_and_phant(plan,
                                             new_file_path: str,
                                             source_geo: str, egs_folder_path, source_1_pos,
                                             expand_tg45_phantom=4,
                                             generate_sr=True, no_struct=False):
    density_dict = {1: {"name_in_egs": "WATER_0.998", "structure": "body", "density": 0.998}}
    sr_organ_list = []
    if generate_sr:
        density_sequence = NUM_generator("HAS PROPERTIES",
                                         CodeSequence_generator("20", "CUSTOM", "Density"),
                                         CodeSequence_generator("g/cm^3", "CUSTOM",
                                                                "g/cm^3"),
                                         0.998)
        material_name_sequence = TEXT_generator("HAS PROPERTIES",
                                                "WATER_0.998",
                                                CodeSequence_generator("21", "CUSTOM", "Simulation material"))
        organ_used_sequence = CONTAINER_generator("CONTAINS", [density_sequence, material_name_sequence],
                                                  CodeSequence_generator("22", "CUSTOM", "Water"), "SEPERATE")
        sr_organ_list.append(organ_used_sequence)

        geo_sr_sequence = CODE_generator("HAS ACQ CONTEXT", CodeSequence_generator("27", "CUSTOM", "Type of geometry"),
                                         CodeSequence_generator("28", "CUSTOM", "Water Cube"),
                                         sr_organ_list)
    else:
        geo_sr_sequence = None

    offsets, wrap_x_bounds, wrap_y_bounds, wrap_z_bounds, phant_shape = generate_egs_phant_file_from_tg43_dosi(plan,
                                                                                   new_file_path,
                                                                                   source_1_pos,
                                                                                   density_dict,
                                                                                   expand_tg45_phantom,
                                                                                   no_struct)
    input_string = from_egs_phant.EGS_BRACHY_GEO_FROM_PHANT_IN_WATER_CUBE.substitute(
        egs_phant_compress_path=new_file_path + ".gz",
        path_to_egs_folder=egs_folder_path, wrap_x_bounds=wrap_x_bounds, wrap_y_bounds=wrap_y_bounds,
        wrap_z_bounds=wrap_z_bounds, source_geo=source_geo, phant_x=phant_shape[0], phant_y=phant_shape[1],
        phant_z=phant_shape[2])

    return input_string, offsets, geo_sr_sequence


def generate_egs_phant_file_from_tg43_dosi(plan: LDRBrachyPlan, new_file_path: str, source_1_pos,
                                           density_dict: dict,
                                           expand_tg45_phantom=40, no_struct=False):
    image_shape = plan.dosimetry.dose_grid_shape
    if no_struct:
        offset = np.asarray(plan.dosimetry.image_position_in_patient)
    else:
        offset = np.asarray(plan.dosimetry.image_position_in_patient) - np.asarray(plan.structures.x_y_z_origin)

    density_tensor = np.ones((image_shape[0], image_shape[1], image_shape[2])) * 0.998
    struct_tensor = np.ones((image_shape[0], image_shape[1], image_shape[2]))
    flipped = -1
    if source_1_pos[2] > plan.dosimetry.image_position_in_patient[2]:
        flipped = 1
    nb_z, nb_y, nb_x = image_shape


    spacing_z = plan.dosimetry.pixel_spacing[0]
    spacing_y = plan.dosimetry.pixel_spacing[1]
    spacing_x = plan.dosimetry.pixel_spacing[2]
    additionnal_voxels = [int((expand_tg45_phantom/2)/spacing_x ),
                          int((expand_tg45_phantom/2)/spacing_y ) ,
                          int((expand_tg45_phantom/2)/spacing_z ) ]
    origin_x = plan.dosimetry.image_position_in_patient[0] - spacing_x / 2
    origin_y = plan.dosimetry.image_position_in_patient[1] - spacing_y / 2
    origin_z = plan.dosimetry.image_position_in_patient[2] - flipped * (spacing_z / 2 - 1)
    x_bounds = (np.arange(0, nb_x + 1) * spacing_x) + origin_x
    y_bounds = (np.arange(0, nb_y + 1) * spacing_y) + origin_y
    if flipped == 1:
        z_bounds = (np.arange(0, nb_z + 1) * spacing_z) + origin_z
    else:
        z_bounds = -(np.arange(nb_z, -1, -1) * spacing_z) + origin_z
    _make_egs_phant((nb_z, nb_y, nb_x), new_file_path, density_dict, x_bounds / 10, y_bounds / 10, z_bounds / 10,
                    struct_tensor,
                    density_tensor)

    wrap_x_bounds = (np.arange(-additionnal_voxels[0], nb_x + 1 + additionnal_voxels[0]) * spacing_x) + origin_x
    wrap_y_bounds = (np.arange(-additionnal_voxels[1], nb_y + 1 + additionnal_voxels[1]) * spacing_y) + origin_y
    if flipped == 1:
        wrap_z_bounds = (np.arange(-additionnal_voxels[2], nb_z + 1 + additionnal_voxels[2]) * spacing_z) + origin_z
    else:
        wrap_z_bounds = -(np.arange(nb_z + additionnal_voxels[2], -additionnal_voxels[2] -1, -1) * spacing_z) + origin_z
    phant_shape = [(nb_x * spacing_x + 1) / 10,
                   (nb_y * spacing_y + 1) / 10,
                   (nb_z * spacing_z + 1) / 10]

    x_bounds_string = ""
    for i in range(0, len(wrap_x_bounds) ):
        x_bounds_string += f" {wrap_x_bounds[i]/10}"

    y_bounds_string = ""
    for i in range(0, len(wrap_y_bounds) ):
        y_bounds_string += f" {wrap_y_bounds[i]/10}"

    z_bounds_string = ""
    for i in range(0, len(wrap_z_bounds) ):
        z_bounds_string += f" {wrap_z_bounds[i]/10}"
    return offset, x_bounds_string, y_bounds_string, z_bounds_string, phant_shape
