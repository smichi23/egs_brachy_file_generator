from setuptools import setup, find_packages

setup(
    name="egs-brachy-file-generator",
    version="0.0.1",
    author="Samuel Ouellet",
    author_email="samuel.ouellet.10@ulaval.ca",
    description="Input file templates for egs_brachy",
    url="https://gitlab.chudequebec.ca/sam23/egs_brachy_file_generator.git",
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    install_requires=['dicom_rt_context_extractor @ git+https://gitlab.chudequebec.ca/sam23/dicom_rt_context_extractor.git',
                      'dicom_sr_builder @ git+https://gitlab.chudequebec.ca/sam23/dicom-sr-builder.git'],
    packages=find_packages(),
    python_requires=">=3.8"
)
