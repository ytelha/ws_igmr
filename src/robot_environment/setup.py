from glob import glob

from setuptools import find_packages, setup

package_name = 'robot_environment'

setup(
    name=package_name,
    version='1.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/meshes', glob('meshes/*.stl')),
        # Was missing entirely, so $(find-pkg-share robot_environment)/launch
        # did not exist and safety.launch could never be launched by path.
        ('share/' + package_name + '/launch', glob('launch/*.launch.xml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='training',
    maintainer_email='hy776006@igmr.rwth-aachen.de',
    description='Populates the MoveIt planning scene with the ground plate and '
                'the welding nozzle (Task 4 of the IGMR ROS 2 welding project).',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'scene_setup = robot_environment.add_environment_objects:main',
        ],
    },
)
