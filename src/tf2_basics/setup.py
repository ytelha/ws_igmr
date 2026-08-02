from setuptools import find_packages, setup
from glob import glob

package_name = 'tf2_basics'

setup(
    name=package_name,
    version='1.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        # Was missing: without it `ros2 pkg xml tf2_basics` fails and the
        # package's own manifest is not part of the install.
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + "/launch", glob("launch/*.xml")),
        ('share/' + package_name + "/config", glob("config/*.rviz")),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='training',
    maintainer_email='mithun14leo@gmail.com',
    description='tf2 worked examples: static transform chains, transform\n'
                'lookups, and transforming a PoseStamped between frames.',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            "pose_01 = tf2_basics.pose_example:main",
            "transform_01 = tf2_basics.transform_example:main"
        ],
    },
)
