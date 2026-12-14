"""Setup script for playlist-insights."""

from setuptools import setup, find_packages

setup(
    name="playlist-insights",
    version="0.1.0",
    description="Spotify playlist analytics - visualize genres, audio features, mood timelines, and listening patterns",
    long_description=open("README.md", encoding="utf-8").read(),
    long_description_content_type="text/markdown",
    author="OpenClaw",
    license="MIT",
    packages=find_packages(),
    include_package_data=True,
    package_data={"": ["templates/*.html"]},
    python_requires=">=3.10",
    install_requires=[
        "spotipy>=2.23.0",
        "fastapi>=0.110.0",
        "uvicorn>=0.27.0",
        "plotly>=5.18.0",
        "jinja2>=3.1.3",
        "typer>=0.9.0",
    ],
    entry_points={
        "console_scripts": [
            "playlist-insights=playlist_insights.cli:main",
        ],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Multimedia :: Sound/Audio",
    ],
)
