## egs_brachy_file_generator

This library aims to provide templates to enable users to automatically generate input files for Monte Carlo egs_brachy code. The
templates for the various sections of the input file are contained in the LDR_brachy, geometries, materials and scoring modules.
These four modules respectively contain the source models and physics to be used, the geometry in which the radiation is transported,
the various materials and the definition of the quantity to be measured. To date, templates have been produced for SelectSeed, BrachySeed,
OncoSeed, I-Seed, Advantage, Prospera and ProstaSeed. Two methods, generate_whole_egs_brachy_tg43_input_file and generate_whole_egs_brachy_input_file,
have been developed to automatically populate the various templates from objects produced by the materials library described above.
The generate_whole_egs_brachy_tg43_input_file() method generates all the input files required to calculate the dose grid,
with the same dimensions as the clinical dose grid, while reproducing the same treatment context. In the case of
generate_whole_egs_brachy_input_file(), this method uses the patient's geometry patient geometry according to the list of contours to be used for the allocation of materials.

A similar library has been developed for the TOPAS Monte Carlo code (see https://gitlab.chudequebec.ca/sam23/topasfilegenerator for more details).

## License

The egs_brachy_file_generator code is copyrighted Samuel Ouellet. egs_brachy_file_generator is distributed as free software according to the terms
of the GNU Affero General Public License as published by the Free Software
Foundation, either version 3 of the License, or (at your option), any later
version (http://www.gnu.org/licenses/).

## Documentation
*Please note that the following documentation was automatically translated from french
text using DeepL. It may contain some errors.

This library aims to provide templates to enable users to automatically generate input files for Monte Carlo egs_brachy code. The
templates for the various sections of the input file are contained in the LDR_brachy, geometries, materials and scoring modules.
These four modules respectively contain the source models and physics to be used, the geometry in which the radiation is transported,
the various materials and the definition of the quantity to be measured. To date, templates have been produced for SelectSeed, BrachySeed,
OncoSeed, I-Seed, Advantage, Prospera and ProstaSeed. Two methods, generate_whole_egs_brachy_tg43_input_file and generate_whole_egs_brachy_input_file,
have been developed to automatically populate the various templates from objects produced by the materials library described above.
The generate_whole_egs_brachy_tg43_input_file() method generates all the input files required to calculate the dose grid,
with the same dimensions as the clinical dose grid, while reproducing the same treatment context. In the case of
generate_whole_egs_brachy_input_file(), this method uses the patient's geometry patient geometry according to the list of contours to be used for the allocation of materials.

In order to assign the right materials to the right organs or structures, the
method requires a dictionary to associate the contour names with the material names defined in egs_brachy. 
In the situation of superimposed organs or structures, the order of the contour list dictates the order of priority,
the last contour specified being the one with priority over all other contours.For regions not corresponding to any contour,
the default material is water.If, in the materials module, the density associated with an egs_brachy material is
"CT_BASED" rather than a number, the density contained in the entire contour will be defined according to the values
contained in the TDM and a default calibration curve.The use of a default calibration curve is justified by the fact that
 The use of a default calibration curve is justified in view of the absence of information in the DICOM and the small
variations observed from one calibration curve to another. calibration curve. To reduce the memory load of running
the Monte Carlo simulation on the entire CT volume, it is possible to crop to retain only the portion of the CT
containing the organs or structures. To ensure proper diffusion conditions, an additional margin can be added to the
contours, the default being 3 cm in all directions. Finally, for both methods, all sources are oriented parallel to the
CT Z-axis, as it is impossible to know the exact orientation of the sources. This approximation has been shown to
produce differences of less than 1% in dosimetric indices for the prostate and urethra, when compared with those
obtained by considering the actual orientation of the sources. For the bladder and rectum, the differences are rather
around 2% for volumetric indices in cc, being the indices used in this study.

Additionally, the user has the option of producing DICOM SR reports using the 
Dicom SR Builder Python library (see https://gitlab.chudequebec.ca/sam23/dicom-sr-builder for more details). The produced SR contains the simulation parameters used, such
as the Monte Carlo code version, the tracklength estimator used, the source model according to egs_brachy nomenclature
and the set of organs used, including their density and volume when their density comes from CT values. When using the
recalculation pipeline, these sequences are joined to the logs of the complete pipeline, following the logical structure
illustrated in the following figure:


![alt text](./sr_structure.png?raw=true)
### Usage

To come ...

## Installation

To install this package, one can simply use the following command:

```bash
pip install git+https://gitlab.chudequebec.ca/sam23/egs_brachy_file_generator.git
```
Please note that this package was developped using Python 3.8. It is not guaranteed to work with other versions of Python.

To run the tests, one can use the following command:

```bash
python python -m unittest discover -s tests -p *test.py
```

## Contact

For more information about egs_brachy_file_generator please contact:

- Samuel Ouellet <samuel.ouellet.10@ulaval.ca>
- Luc Beaulieu <luc.beaulieu@phy.ulaval.ca>

## Citing egs_brachy_file_generator

Citations of egs_brachy_file_generator use the following reference:

Ouellet, S. et al. A Monte Carlo dose recalculation pipeline for durable datasets: an I-125 LDR prostate brachytherapy use case.   Physics in Medicine & Biology 68, 235001 (2023).

## Reporting Bugs

Please report any issues you find using the [issue
tracker on GitLab](https://gitlab.chudequebec.ca/sam23/egs_brachy_file_generator/-/issues)

## Contributing to egs_brachy_file_generator

Bug fixes and additional features are welcomed via pull requests on
Gitlab.

## Commit history (change log)

The complete commit history (i.e., change log) can be consulted https://gitlab.chudequebec.ca/sam23/egs_brachy_file_generator/-/commits/master.
