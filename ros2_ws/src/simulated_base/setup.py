from setuptools import find_packages, setup

package_name = "simulated_base"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="daydream",
    maintainer_email="daydream@example.com",
    description="Simulation-only differential drive base for the Codex Robotics Lab demo.",
    license="MIT",
    tests_require=["pytest"],
    entry_points={
        "console_scripts": [
            "simulated-base = simulated_base.node:main",
        ],
    },
)
