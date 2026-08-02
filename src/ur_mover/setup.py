from glob import glob

from setuptools import find_packages, setup

package_name = 'ur_mover'

setup(
    name=package_name,
    version='1.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        # glob() returns [] when a directory is absent, so these lines are safe
        # even before the directories exist.
        ('share/' + package_name + '/launch', glob('launch/*.launch.xml')),
        ('share/' + package_name + '/config', glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='training',
    maintainer_email='hy776006@igmr.rwth-aachen.de',
    description='Welding path action server (Task 5) and AprilTag teaching '
                'node (Task 6) for the IGMR ROS 2 welding project.',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            # Descriptive names: the executable says what the node does.
            'welding_path_server = ur_mover.ur_executor:main',
            'teaching_node = ur_mover.ur_teacher:main',
        ],
    },
)
