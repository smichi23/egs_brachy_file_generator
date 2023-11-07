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

import gzip
from typing import Union, Any, Tuple

import numpy as np
from dicom_rt_context_extractor.storage_objects.rt_plan_storage_classes import LDRBrachyPlan, Sources
from dicom_rt_context_extractor.storage_objects.rt_struct_storage_classes import Structures
from dicom_sr_builder.content_sequence_generator import CODE_generator, \
    CodeSequence_generator, CONTAINER_generator, TEXT_generator, NUM_generator

from egs_brachy_file_generator.LDR_brachy import LDR_physics
from egs_brachy_file_generator.LDR_brachy.seed_templates import iodine125_select_seed
from egs_brachy_file_generator.LDR_brachy.seed_templates import iodine125_i_seed
from egs_brachy_file_generator.LDR_brachy.seed_templates import paladium103_thera_seed_200
from egs_brachy_file_generator.LDR_brachy.seed_templates import iodine125_brachyseed_ls_1
from egs_brachy_file_generator.LDR_brachy.seed_templates import iodine125_advantage
from egs_brachy_file_generator.LDR_brachy.seed_templates import iodine125_prostaseed_sl
from egs_brachy_file_generator.LDR_brachy.seed_templates import iodine125_oncoseed_6711
from egs_brachy_file_generator.LDR_brachy.seed_templates import iodine125_med3631
from egs_brachy_file_generator.geometries import from_egs_phant
from egs_brachy_file_generator.materials.materials import EGS_BRACHY_DENSITIES
from egs_brachy_file_generator.run_context import EGS_BRACHY_RUN_CONTEXT
from egs_brachy_file_generator.scoring.with_egs_phant import SCORER_WITH_EGS_PHANT

default_body_material = {"name_in_egs": "WATER_1.000", "structure": "body", "density": 1.000}
def rotation_matrix_from_vectors(vec1, vec2):
    """ Find the rotation matrix that aligns vec1 to vec2
    :param vec1: A 3d "source" vector
    :param vec2: A 3d "destination" vector
    :return mat: A transform matrix (3x3) which when applied to vec1, aligns it with vec2.
    """
    if np.array_equal(vec1, vec2) or np.array_equal(vec1, - vec2):
        return np.eye(3)

    a, b = (vec1 / np.linalg.norm(vec1)).reshape(3), (vec2 / np.linalg.norm(vec2)).reshape(3)
    v = np.cross(a, b)
    c = np.dot(a, b)
    s = np.linalg.norm(v)
    kmat = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    rotation_matrix = np.eye(3) + kmat + kmat.dot(kmat) * ((1 - c) / (s ** 2))
    return rotation_matrix


def interpolate(x_fix, y_fix, x_var):
    x_repeat = np.tile(x_var[:, None], (len(x_fix),))
    distances = np.abs(x_repeat - x_fix)

    x_indices = np.searchsorted(x_fix, x_var)

    weights = np.zeros_like(distances)
    idx = np.arange(len(x_indices))
    weights[idx, x_indices] = distances[idx, x_indices - 1]
    weights[idx, x_indices - 1] = distances[idx, x_indices]
    weights /= np.sum(weights, axis=1)[:, None]

    y_var = np.dot(weights, y_fix.T)
    return y_var


def generate_whole_egs_brachy_input_file(plan: LDRBrachyPlan, total_particles: int, list_of_desired_structures,
                                         material_attribution_dict,
                                         path_to_transform_file, path_to_save_input_file,
                                         pah_to_egs_folder, egs_phant_file_path, run_mode="normal",
                                         batches=2, chunk=10, add="",
                                         generate_sr=True, crop=False, crop_margin=20,
                                         ct_calibration_curve=None, code_version=""):
    run_context = EGS_BRACHY_RUN_CONTEXT.substitute(nb_photon=total_particles, nb_batch=batches, nb_chunk=chunk,
                                                    egs_brachy_folder=pah_to_egs_folder, accuracy=1, run_mode=run_mode)
    sources = plan.list_of_sources[0]
    source_1_pos = sources.positions[0, :]
    tg43 = run_mode != "normal"
    source_def, source_geo, air_kerma_strength, sr_source_sequence = generate_egs_brachy_source_definition(sources,
                                                                                                           path_to_transform_file,
                                                                                                           pah_to_egs_folder,
                                                                                                           generate_sr,
                                                                                                           tg43)

    geo_def, offsets, flipped, sr_geo_sequence = generate_egs_brachy_geo_string_and_phant(plan.structures,
                                                                                          material_attribution_dict,
                                                                                          egs_phant_file_path,
                                                                                          source_1_pos,
                                                                                          list_of_desired_structures,
                                                                                          source_geo, pah_to_egs_folder,
                                                                                          crop,
                                                                                          crop_margin,
                                                                                          generate_sr,
                                                                                          ct_calibration_curve=ct_calibration_curve)
    physics = LDR_physics.EGS_BRACHY_LDR_PHYSICS.substitute(path_to_egs_folder=pah_to_egs_folder)
    scorer, sr_scorer_sequence = generate_egs_brachy_scorer(list_of_desired_structures, material_attribution_dict,
                                                            pah_to_egs_folder, generate_sr)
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

    meta_data_dict = {"image_position_offset": offsets, "dose_factor_offset": 1 / air_kerma_strength,
                      "flipped": flipped}

    return meta_data_dict, all_sr_sequence


def generate_egs_phant_file_from_structures(structures: Structures, new_file_path: str, source_1_pos,
                                            density_dict: dict, crop=False, crop_margin=20, sym=False,
                                            ct_calibration_curve=None):
    """
    This method will produce a egs_phant file from all the contour specified in the density_dict.

    The keys of the density_dict must be from 1 to the number of contours desired. The integer key will specify
    which contour must be underneath the others.

    Each integer keys must be associated to dict with three keys:
        structure: the roi name of the associated mask
        density: the density of the material
        name_in_egs: the name that will be written in the egs_phant file

    :param ct_calibration_curve:
    :param sym:
    :param crop_margin:
    :param crop:
    :param structures:
    :param new_file_path:
    :param density_dict:
    """

    number_of_structures = len(density_dict.keys())
    if crop:
        list_of_mask_names = []
        for i in range(2, number_of_structures + 1):
            list_of_mask_names.append(density_dict[i]["structure"])

        mask_dict, offsetz, offsety, offsetx, image = crop_phantom_to_structures(structures, list_of_mask_names,
                                                                                 crop_margin, sym)
        image_shape = mask_dict[list_of_mask_names[0]].shape
        print("cropped:", image_shape)

    else:
        image_shape = structures.image_shape
        image, mask_dict = structures.get_3d_image_with_all_masks()
        offsetz, offsety, offsetx = 0, 0, 0

    density_tensor = np.ones((image_shape[0], image_shape[1], image_shape[2])) * 0.998
    struct_tensor = np.ones((image_shape[0], image_shape[1], image_shape[2]))
    for i in range(2, number_of_structures + 1):
        current_struct = density_dict[i]["structure"]
        current_index = i
        current_density = density_dict[i]["density"]
        if current_density == "CT_BASED":
            assert ct_calibration_curve is not None
            voxel_per_voxel_densities = np.reshape(
                interpolate(ct_calibration_curve[:, 0], ct_calibration_curve[:, 1], image.flatten()), image.shape)
            density_tensor[np.flip(mask_dict[current_struct]).astype(np.bool8)] = np.flip(voxel_per_voxel_densities)[
                np.flip(mask_dict[current_struct]).astype(np.bool8)]
        else:
            density_tensor = np.ma.array(density_tensor, mask=np.flip(mask_dict[current_struct], axis=0)).filled(
                current_density)
        struct_tensor = np.ma.array(struct_tensor, mask=np.flip(mask_dict[current_struct], axis=0)).filled(
            current_index)

    x_bounds, y_bounds, z_bounds = _generate_x_y_and_z_list_of_voxel_boundaries(structures, image_shape, source_1_pos,
                                                                                [offsetx, offsety, offsetz])
    _make_egs_phant(image_shape, new_file_path, density_dict, x_bounds / 10, y_bounds / 10, z_bounds / 10,
                    struct_tensor,
                    density_tensor)
    flipped = -1
    if source_1_pos[2] > structures.x_y_z_origin[2]:
        flipped = 1

    return [offsetx, offsety, flipped * offsetz], flipped == -1


def crop_phantom_to_structures(structures: Structures, list_of_mask_names, crop_margin=30, sym=False):
    image, mask_dict = structures.get_3d_image_with_all_masks()

    image_shape = structures.image_shape
    spacing_z = structures.z_y_x_spacing[0]
    spacing_y = structures.z_y_x_spacing[1]
    spacing_x = structures.z_y_x_spacing[2]
    total_mask = np.zeros((image_shape[0], image_shape[1], image_shape[2]))
    for mask_name in list_of_mask_names:
        total_mask += mask_dict[mask_name]

    true_points = np.argwhere(total_mask)
    min_z = true_points[:, 0].min() - int(crop_margin / spacing_z)
    if min_z < 0:
        min_z = 0
    max_z = true_points[:, 0].max() + int(crop_margin / spacing_z)
    if max_z >= image_shape[0] - 1:
        max_z = image_shape[0] - 2
    min_y = true_points[:, 1].min() - int(crop_margin / spacing_y)
    if min_y < 0:
        min_y = 0
    max_y = true_points[:, 1].max() + int(crop_margin / spacing_y)
    if max_y >= image_shape[1] - 1:
        max_y = image_shape[1] - 2
    min_x = true_points[:, 2].min() - int(crop_margin / spacing_x)
    if min_x < 0:
        min_x = 0
    max_x = true_points[:, 2].max() + int(crop_margin / spacing_y)
    if max_x >= image_shape[2] - 1:
        max_x = image_shape[2] - 2

    if sym:
        i_min = max(min_z, image_shape[0] - max_z)
        j_min = max(min_y, image_shape[1] - max_y)
        k_min = max(min_x, image_shape[2] - max_x)
        i_max = max(-min_z, max_z - image_shape[0])
        j_max = max(-min_y, max_y - image_shape[1])
        k_max = max(-min_x, max_x - image_shape[2])
    else:
        i_min = min_z
        j_min = min_y
        k_min = min_x
        i_max = max_z - image_shape[0]
        j_max = max_y - image_shape[1]
        k_max = max_x - image_shape[2]

    offset_z = i_min * spacing_z
    offset_y = j_min * spacing_y
    offset_x = k_min * spacing_x

    cropped_masks = {}
    for mask_name in list_of_mask_names:
        cropped_masks[mask_name] = mask_dict[mask_name][i_min: i_max + 1, j_min: j_max + 1, k_min: k_max + 1]
    cropped_image = image[i_min: i_max + 1, j_min: j_max + 1, k_min: k_max + 1]

    return cropped_masks, offset_z, offset_y, offset_x, cropped_image


def _make_egs_phant(image_shape, new_file_path: str, density_dict: dict, x_bounds: list, y_bounds: list,
                    z_bounds: list,
                    struct_tensor: np.ndarray, density_tensor: np.ndarray) -> None:
    """
    This method simply writes the egs_phant file from the structures' informations.

    :param new_file_path:
    :param density_dict:
    :param x_bounds:
    :param y_bounds:
    :param z_bounds:
    :param struct_tensor:
    :param density_tensor:
    :return:
    """
    number_of_structures = len(density_dict.keys())
    vocab_file = open(new_file_path, "a+")

    vocab_file.write(f"{number_of_structures}\n")
    for i in range(1, len(density_dict.keys()) + 1):
        struc = density_dict[i]["name_in_egs"]
        vocab_file.write(f"{struc}\n")

    vocab_file.write(fr"  ")
    for i in range(0, len(density_dict.keys()) - 1):
        vocab_file.write(fr"0.25       ")
    vocab_file.write(f"0.25\n")
    vocab_file.write(f"  {image_shape[2]}  {image_shape[1]}  {image_shape[0]}\n")

    for i in range(0, len(x_bounds) // 3):
        vocab_file.write(
            f"   {x_bounds[3 * i]}          {x_bounds[3 * i + 1]}          {x_bounds[3 * i + 2]}       \n")
    if len(x_bounds) % 3 == 1:
        vocab_file.write(f"   {x_bounds[-1]}          \n")
    if len(x_bounds) % 3 == 2:
        vocab_file.write(f"   {x_bounds[-2]}          {x_bounds[-1]}          \n")

    for i in range(0, len(y_bounds) // 3):
        vocab_file.write(
            f"   {y_bounds[3 * i]}          {y_bounds[3 * i + 1]}          {y_bounds[3 * i + 2]}       \n")

    if len(y_bounds) % 3 == 1:
        vocab_file.write(f"   {y_bounds[-1]}          \n")
    if len(y_bounds) % 3 == 2:
        vocab_file.write(f"   {y_bounds[-2]}          {y_bounds[-1]}          \n")

    for i in range(0, len(z_bounds) // 3):
        vocab_file.write(
            f"   {z_bounds[3 * i]}          {z_bounds[3 * i + 1]}          {z_bounds[3 * i + 2]}       \n")

    if len(z_bounds) % 3 == 1:
        vocab_file.write(f"   {z_bounds[-1]}          \n")
    if len(z_bounds) % 3 == 2:
        vocab_file.write(f"   {z_bounds[-2]}          {z_bounds[-1]}          \n")

    for z_slice in range(0, image_shape[0]):
        np.savetxt(vocab_file, struct_tensor[z_slice, :, :], delimiter="", newline="\n", fmt="%u")
    vocab_file.write(f"\n")
    vocab_file.write(f"\n")

    flat_density = density_tensor.flatten()
    for i in range(0, len(flat_density) // 3):
        vocab_file.write(
            f"  {flat_density[3 * i]}         {flat_density[3 * i + 1]}         {flat_density[3 * i + 2]}       \n")
    if len(y_bounds) % 3 == 1:
        vocab_file.write(f"  {flat_density[-1]}        \n")
    if len(y_bounds) % 3 == 2:
        vocab_file.write(f"  {flat_density[-2]}         {flat_density[-1]}        \n")

    g_zip = gzip.open(f'{new_file_path}.gz', 'wb')
    g_zip.writelines(vocab_file)
    g_zip.close()
    vocab_file.close()
    input_phant = open(new_file_path, 'rb')
    s = input_phant.read()
    input_phant.close()

    output = gzip.GzipFile(f"{new_file_path}.gz", 'wb')
    output.write(s)
    output.close()


def _generate_x_y_and_z_list_of_voxel_boundaries(structures: Structures, image_shape, source_1_pos, all_offsets) -> \
        Tuple[
            Union[float, Any],
            Union[float, Any],
            Union[float, Any]]:
    """
    This methods generates the upper and lower bounds of every voxels in x y and z axis.
    Reference point is the patient coordinates and values are in mm

    :return: the three list of voxel bounds in x y and z.
    """
    flipped = -1
    if source_1_pos[2] > structures.x_y_z_origin[2]:
        flipped = 1
    spacing_z = structures.z_y_x_spacing[0]
    spacing_y = structures.z_y_x_spacing[1]
    spacing_x = structures.z_y_x_spacing[2]
    origin_x = structures.x_y_z_origin[0] + all_offsets[0] - spacing_x / 2
    origin_y = structures.x_y_z_origin[1] + all_offsets[1] - spacing_y / 2
    origin_z = structures.x_y_z_origin[2] - flipped * (spacing_z / 2 - all_offsets[2])
    nb_z, nb_y, nb_x = image_shape
    x_bounds = (np.arange(0, nb_x + 1) * spacing_x) + origin_x
    y_bounds = (np.arange(0, nb_y + 1) * spacing_y) + origin_y
    if flipped == 1:
        z_bounds = (np.arange(0, nb_z + 1) * spacing_z) + origin_z
    else:
        z_bounds = -(np.arange(nb_z, -1, -1) * spacing_z) + origin_z

    return x_bounds, y_bounds, z_bounds


def generate_egs_brachy_geo_string_and_phant(structures: Structures, material_attribution_dict,
                                             new_file_path: str, source_1_pos, list_of_structures: list,
                                             source_geo: str, egs_folder_path, crop=False, crop_margin=20, generate_sr=True,
                                             ct_calibration_curve=None):
    density_dict = {1: default_body_material}
    it = 2
    sr_organ_list = []
    for struct in list_of_structures:
        density_dict[it] = {"name_in_egs": material_attribution_dict[struct],
                            "structure": struct,
                            "density": EGS_BRACHY_DENSITIES[material_attribution_dict[struct]]}
        it += 1
        if generate_sr:
            if EGS_BRACHY_DENSITIES[material_attribution_dict[struct]] == "CT_BASED":
                density_sequence = TEXT_generator("HAS PROPERTIES",
                                                  "CT_BASED",
                                                  CodeSequence_generator("21", "CUSTOM", "Density"))

            else:
                density_sequence = NUM_generator("HAS PROPERTIES",
                                                 CodeSequence_generator("20", "CUSTOM", "Density"),
                                                 CodeSequence_generator("g/cm^3", "CUSTOM",
                                                                        "g/cm^3"),
                                                 EGS_BRACHY_DENSITIES[material_attribution_dict[struct]])
            material_name_sequence = TEXT_generator("HAS PROPERTIES",
                                                    material_attribution_dict[struct],
                                                    CodeSequence_generator("21", "CUSTOM", "Simulation material"))
            binary_mask_volume = NUM_generator("HAS PROPERTIES",
                                               CodeSequence_generator("109", "CUSTOM", "Binary Mask Volume"),
                                               CodeSequence_generator("mm^3", "CUSTOM",
                                                                      "mm^3"),
                                               structures.get_specific_mask(roi_name=struct,
                                                                            observation_label=struct).binary_volume)
            organ_used_sequence = CONTAINER_generator("CONTAINS",
                                                      [density_sequence, material_name_sequence, binary_mask_volume],
                                                      CodeSequence_generator("22", "CUSTOM", struct), "SEPERATE")
            sr_organ_list.append(organ_used_sequence)
    if generate_sr:
        contours_sequence = CONTAINER_generator("CONTAINS",
                                                sr_organ_list,
                                                CodeSequence_generator("24", "CUSTOM", "Contours"),
                                                "SEPERATE")
        material_attribution_sequence = CODE_generator("HAS CONCEPT MOD", CodeSequence_generator("25", "CUSTOM",
                                                                                                 "Material attribution method"),
                                                       CodeSequence_generator("26", "CUSTOM", "TG186"),
                                                       [contours_sequence])
        geo_sr_sequence = CODE_generator("HAS ACQ CONTEXT", CodeSequence_generator("27", "CUSTOM", "Type of geometry"),
                                         CodeSequence_generator("28", "CUSTOM", "Patient specific"),
                                         [material_attribution_sequence])
    else:
        geo_sr_sequence = None

    offsets, flipped = generate_egs_phant_file_from_structures(structures, new_file_path, source_1_pos, density_dict,
                                                               crop=crop, crop_margin=crop_margin,
                                                               ct_calibration_curve=ct_calibration_curve)

    return from_egs_phant.EGS_BRACHY_GEO_FROM_PHANT.substitute(egs_phant_compress_path=new_file_path + ".gz",
                                                               path_to_egs_folder=egs_folder_path,
                                                               source_geo=source_geo), offsets, flipped, geo_sr_sequence


def generate_egs_brachy_scorer(list_of_structures, material_attribution_dict,
                               path_to_egs_brachy_folder, generate_sr=True, defined_from="CT images"):
    media = default_body_material["name_in_egs"]
    for struct in list_of_structures:
        media = media + " " + material_attribution_dict[struct]

    if generate_sr:
        dose_mesurements_sequence = CODE_generator("HAS CONCEPT MOD",
                                                   CodeSequence_generator("12", "CUSTOM", "Dose mesured"),
                                                   CodeSequence_generator("13", "CUSTOM", "Tracklength estimator"))

        dose_grid_definition_sequence = CODE_generator("HAS CONCEPT MOD",
                                                       CodeSequence_generator("14", "CUSTOM", "Defined from"),
                                                       CodeSequence_generator("15", "CUSTOM", defined_from),
                                                       [dose_mesurements_sequence])

        scorer_type = CODE_generator("HAS CONCEPT MOD", CodeSequence_generator("16", "CUSTOM", "Scorer Type"),
                                     CodeSequence_generator("17", "CUSTOM", "Dose grid"),
                                     [dose_grid_definition_sequence])
        sr_scorer_sequence = CODE_generator("HAS ACQ CONTEXT", CodeSequence_generator("18", "CUSTOM", "MC measurement"),
                                            CodeSequence_generator("19", "CUSTOM", "Dose scorer"),
                                            [scorer_type])

    else:
        sr_scorer_sequence = None

    return SCORER_WITH_EGS_PHANT.substitute(egs_folder_path=path_to_egs_brachy_folder,
                                            list_of_materials=media), sr_scorer_sequence


def generate_egs_brachy_source_definition(source: Sources, new_file_path: str, path_to_egs_folder, generate_sr=True,
                                          tg43=False):
    manufacturer = source.source_manufacturer
    isotope = source.source_isotope_name
    generate_transformation_file_for_sources(source, new_file_path)
    if manufacturer == "Nucletron B.V." and isotope == "I-125":
        source_def = iodine125_select_seed.EGS_BRACHY_SOURCE_DEF.substitute(path_to_egs_folder=path_to_egs_folder,
                                                                            transfomation_file_path=new_file_path)
        if tg43:
            source_geo = iodine125_select_seed.EGS_BRACHY_SOURCE_GEO_TG43.substitute(
                path_to_egs_folder=path_to_egs_folder,
                transfomation_file_path=new_file_path)
        else:
            source_geo = iodine125_select_seed.EGS_BRACHY_SOURCE_GEO.substitute(path_to_egs_folder=path_to_egs_folder,
                                                                                transfomation_file_path=new_file_path)
        egs_source_model = "SelectSeed_130.002_wrapped"
        air_kerma_strength = iodine125_select_seed.AIR_KERMA_STRENGTH
        air_kerma_strength_units = "Gy cm^2/history"

    elif manufacturer == "Draximage" and isotope == "I-125":
        source_def = iodine125_brachyseed_ls_1.EGS_BRACHY_SOURCE_DEF.substitute(path_to_egs_folder=path_to_egs_folder,
                                                                                transfomation_file_path=new_file_path)
        if tg43:
            source_geo = iodine125_brachyseed_ls_1.EGS_BRACHY_SOURCE_GEO_TG43.substitute(
                path_to_egs_folder=path_to_egs_folder,
                transfomation_file_path=new_file_path)
        else:
            source_geo = iodine125_brachyseed_ls_1.EGS_BRACHY_SOURCE_GEO.substitute(
                path_to_egs_folder=path_to_egs_folder,
                transfomation_file_path=new_file_path)
        egs_source_model = "BrachySeed_LS-1_wrapped"
        air_kerma_strength = iodine125_brachyseed_ls_1.AIR_KERMA_STRENGTH
        air_kerma_strength_units = "Gy cm^2/history"

    elif manufacturer == "IsoAid" and isotope == "I-125":
        source_def = iodine125_advantage.EGS_BRACHY_SOURCE_DEF.substitute(path_to_egs_folder=path_to_egs_folder,
                                                                          transfomation_file_path=new_file_path)
        if tg43:
            source_geo = iodine125_advantage.EGS_BRACHY_SOURCE_GEO_TG43.substitute(
                path_to_egs_folder=path_to_egs_folder,
                transfomation_file_path=new_file_path)
        else:
            source_geo = iodine125_advantage.EGS_BRACHY_SOURCE_GEO.substitute(
                path_to_egs_folder=path_to_egs_folder,
                transfomation_file_path=new_file_path)
        egs_source_model = "Advantage_IAI_125A_wrapped"
        air_kerma_strength = iodine125_advantage.AIR_KERMA_STRENGTH
        air_kerma_strength_units = "Gy cm^2/history"

    elif manufacturer == "Mills Bio. Parm." and isotope == "I-125":
        source_def = iodine125_prostaseed_sl.EGS_BRACHY_SOURCE_DEF.substitute(path_to_egs_folder=path_to_egs_folder,
                                                                              transfomation_file_path=new_file_path)
        if tg43:
            source_geo = iodine125_prostaseed_sl.EGS_BRACHY_SOURCE_GEO_TG43.substitute(
                path_to_egs_folder=path_to_egs_folder,
                transfomation_file_path=new_file_path)
        else:
            source_geo = iodine125_prostaseed_sl.EGS_BRACHY_SOURCE_GEO.substitute(
                path_to_egs_folder=path_to_egs_folder,
                transfomation_file_path=new_file_path)
        egs_source_model = "ProstaSeed_125SL_wrapped"
        air_kerma_strength = iodine125_prostaseed_sl.AIR_KERMA_STRENGTH
        air_kerma_strength_units = "Gy cm^2/history"

    elif manufacturer == "NASI" and isotope == "I-125":
        source_def = iodine125_med3631.EGS_BRACHY_SOURCE_DEF.substitute(path_to_egs_folder=path_to_egs_folder,
                                                                        transfomation_file_path=new_file_path)
        if tg43:
            source_geo = iodine125_med3631.EGS_BRACHY_SOURCE_GEO_TG43.substitute(
                path_to_egs_folder=path_to_egs_folder,
                transfomation_file_path=new_file_path)
        else:
            source_geo = iodine125_med3631.EGS_BRACHY_SOURCE_GEO.substitute(
                path_to_egs_folder=path_to_egs_folder,
                transfomation_file_path=new_file_path)
        egs_source_model = "Prospera_Med3631_wrapped.geom"
        air_kerma_strength = iodine125_med3631.AIR_KERMA_STRENGTH
        air_kerma_strength_units = "Gy cm^2/history"

    elif manufacturer == "Amersham" and isotope == "I-125":
        source_def = iodine125_oncoseed_6711.EGS_BRACHY_SOURCE_DEF.substitute(path_to_egs_folder=path_to_egs_folder,
                                                                              transfomation_file_path=new_file_path)
        if tg43:
            source_geo = iodine125_oncoseed_6711.EGS_BRACHY_SOURCE_GEO_TG43.substitute(
                path_to_egs_folder=path_to_egs_folder,
                transfomation_file_path=new_file_path)
        else:
            source_geo = iodine125_oncoseed_6711.EGS_BRACHY_SOURCE_GEO.substitute(
                path_to_egs_folder=path_to_egs_folder,
                transfomation_file_path=new_file_path)
        egs_source_model = "OncoSeed_6711_wrapped.geom"
        air_kerma_strength = iodine125_oncoseed_6711.AIR_KERMA_STRENGTH
        air_kerma_strength_units = "Gy cm^2/history"

    elif manufacturer == "Theragenics Corporation" and isotope == "I-125":
        source_def = iodine125_i_seed.EGS_BRACHY_SOURCE_DEF.substitute(path_to_egs_folder=path_to_egs_folder,
                                                                       transfomation_file_path=new_file_path)
        if tg43:
            source_geo = iodine125_i_seed.EGS_BRACHY_SOURCE_GEO_TG43.substitute(
                path_to_egs_folder=path_to_egs_folder,
                transfomation_file_path=new_file_path)
        else:
            source_geo = iodine125_i_seed.EGS_BRACHY_SOURCE_GEO.substitute(path_to_egs_folder=path_to_egs_folder,
                                                                           transfomation_file_path=new_file_path)
        egs_source_model = "I-Seed_AgX100_wrapped"
        air_kerma_strength = iodine125_i_seed.AIR_KERMA_STRENGTH
        air_kerma_strength_units = "Gy cm^2/history"
    elif isotope == "Pd-103":
        source_def = paladium103_thera_seed_200.EGS_BRACHY_SOURCE_DEF.substitute(path_to_egs_folder=path_to_egs_folder,
                                                                                 transfomation_file_path=new_file_path)
        if tg43:
            source_geo = paladium103_thera_seed_200.EGS_BRACHY_SOURCE_GEO_TG43.substitute(
                path_to_egs_folder=path_to_egs_folder,
                transfomation_file_path=new_file_path)
        else:
            source_geo = paladium103_thera_seed_200.EGS_BRACHY_SOURCE_GEO.substitute(
                path_to_egs_folder=path_to_egs_folder,
                transfomation_file_path=new_file_path)
        egs_source_model = "I-Seed_AgX100_wrapped"
        air_kerma_strength = paladium103_thera_seed_200.AIR_KERMA_STRENGTH
        air_kerma_strength_units = "Gy cm^2/history"
    else:
        raise NotImplementedError

    if generate_sr:
        air_kerma_squence = NUM_generator("HAS PROPERTIES", CodeSequence_generator("1", "CUSTOM", "AIR KERMA STRENGTH"),
                                          CodeSequence_generator(air_kerma_strength_units, "CUSTOM",
                                                                 air_kerma_strength_units), air_kerma_strength)
        brachy_source_sequence = CODE_generator("HAS CONCEPT MOD",
                                                CodeSequence_generator("2", "CUSTOM", "Source Model"),
                                                CodeSequence_generator("3", "CUSTOM", "egs_brachy " + egs_source_model),
                                                [air_kerma_squence])
        source_origin_sequence = CODE_generator("HAS CONCEPT MOD", CodeSequence_generator("4", "CUSTOM", "Origin"),
                                                CodeSequence_generator("5", "CUSTOM", "Existing source"),
                                                [brachy_source_sequence])
        source_type_sequence = CODE_generator("HAS CONCEPT MOD", CodeSequence_generator("6", "CUSTOM", "Source type"),
                                              CodeSequence_generator("7", "CUSTOM", "LDR Brachytherapy"),
                                              [source_origin_sequence])
        particle_generation_sequence = CODE_generator("HAS CONCEPT MOD",
                                                      CodeSequence_generator("8", "CUSTOM", "Particle generation"),
                                                      CodeSequence_generator("9", "CUSTOM", "Volumetric"),
                                                      [source_type_sequence])
        sr_source_sequence = CODE_generator("HAS ACQ CONTEXT",
                                            CodeSequence_generator("10", "CUSTOM", "Source configuration"),
                                            CodeSequence_generator("11", "CUSTOM", "Reproduce patient treatment"),
                                            [particle_generation_sequence])

    else:
        sr_source_sequence = None

    return source_def, source_geo, air_kerma_strength, sr_source_sequence


def generate_transformation_file_for_sources(source: Sources, new_file_path: str) -> None:
    """
    This method generates egs_brachy transformation file from
    the sources positions.

    :param source:
    :param new_file_path:
    :return:
    """
    pos = source.positions / 10
    vocab_file = open(new_file_path, "w")
    for i in range(0, pos.shape[0]):
        vocab_file.write(":start transformation: \n")
        vocab_file.write(f"translation = {pos[i, 0]} {pos[i, 1]} {pos[i, 2]} \n")
        vocab_file.write(":stop transformation:\n\n")

    vocab_file.close()
