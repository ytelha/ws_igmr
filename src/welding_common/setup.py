from setuptools import find_packages, setup

package_name = 'welding_common'

setup(
    name=package_name,
    version='1.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='training',
    maintainer_email='hy776006@igmr.rwth-aachen.de',
    description='Shared MoveIt configuration, geometry helpers and mesh loading '
                'for the AprilTag-guided welding project.',
    license='Apache-2.0',
    tests_require=['pytest'],
    # Deliberately no console_scripts: this package contains no nodes.
    entry_points={'console_scripts': []},
)
