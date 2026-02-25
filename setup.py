from setuptools import find_packages, setup

setup(
    name="job-finder-bot",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "anthropic>=0.40.0",
        "selenium>=4.25.0",
        "webdriver-manager>=4.0.2",
        "beautifulsoup4>=4.12.0",
        "pyyaml>=6.0",
        "click>=8.1.0",
        "rich>=13.0.0",
        "pydantic>=2.0.0",
    ],
    entry_points={
        "console_scripts": [
            "jobbot=src.main:main",
        ],
    },
    python_requires=">=3.11",
)
