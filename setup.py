"""
Setup configuration for EcoCash Python SDK

This file configures the package for distribution via PyPI.
"""

import os
import re
from setuptools import setup, find_packages

# Get the long description from README
with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

# Get version from __version__.py
version_file = os.path.join(os.path.dirname(__file__), 'ecocash', '__version__.py')
with open(version_file, 'r') as f:
    version_match = re.search(r"^__version__ = ['\"]([^'\"]*)['\"]", f.read(), re.M)
    if version_match:
        version = version_match.group(1)
    else:
        raise RuntimeError("Unable to find version string.")

setup(
    name="ecocash-python-sdk",
    version=version,
    author="Sam Fukuzeya",
    author_email="samsonfukuzeya123@gmail.com",
    description="Python SDK for EcoCash Open API integration",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/Fukuzeya/ecocash-python-sdk",
    project_urls={
        "Bug Tracker": "https://github.com/Fukuzeya/ecocash-python-sdk/issues",
        "Documentation": "https://github.com/Fukuzeya/ecocash-python-sdk/wiki",
        "Source Code": "https://github.com/Fukuzeya/ecocash-python-sdk",
    },
    packages=find_packages(exclude=["tests", "tests.*", "examples", "examples.*"]),
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.7",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.7",
    install_requires=[
        "requests>=2.28.0",
        "urllib3>=1.26.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
            "pytest-mock>=3.10.0",
            "black>=22.0.0",
            "flake8>=5.0.0",
            "mypy>=0.990",
            "sphinx>=5.0.0",
            "sphinx-rtd-theme>=1.0.0",
            "tox>=4.0.0",
            "responses>=0.22.0",
        ],
    },
    keywords="ecocash payment api sdk zimbabwe mobile-money fintech",
    include_package_data=True,
    zip_safe=False,
)
