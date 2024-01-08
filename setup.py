from setuptools import setup, find_packages

setup(
    name="egs-brachy-file-generator",
    version="0.0.1",
    author="Samuel Ouellet",
    author_email="samuel.ouellet.10@ulaval.ca",
    description="Input file templates for egs_brachy",
    url="https://gitlab.chudequebec.ca/sam23/egs_brachy_file_generator.git",
    classifiers=[
        "Programming Language :: Python :: 3.12",
        "License :: OSI Approved :: GNU Affero General Public License v3.0",
        "Operating System :: OS Independent",
    ],
    license_files=('LICENSE.txt',),
    install_requires=['dicom_rt_context_extractor @ git+https://gitlab.chudequebec.ca/sam23/dicom_rt_context_extractor.git@python_3_12_support',
                      'dicom_sr_builder @ git+https://gitlab.chudequebec.ca/sam23/dicom-sr-builder.git@python_3_12_support'],
    packages=find_packages(),
    python_requires=">=3.12"
)
