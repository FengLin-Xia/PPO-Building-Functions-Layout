"""安装脚本"""
from setuptools import setup, find_packages

setup(
    name="city_building_rl",
    version="0.1.0",
    description="建筑功能分层强化学习系统",
    packages=find_packages(),
    install_requires=[
        "gymnasium>=0.28.0",
        "numpy>=1.21.0",
        "pyyaml>=5.4.0",
    ],
    python_requires=">=3.7",
)

