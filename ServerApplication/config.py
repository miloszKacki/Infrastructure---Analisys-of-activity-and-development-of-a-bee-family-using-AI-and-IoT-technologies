import json
import os

"""
Configuration module for the server application.

Loads configuration parameters from a JSON file located at 'Api/admin_config.json' and
provides helper functions to get and set configuration values. Settings are also
available as global variables for convenience.

Constants defined here include:
- Paths for image upload and results storage
- Analyzer-specific parameters
- Security keys and file management limits
"""

CONFIG_PATH = os.path.join(os.path.dirname(__file__), 'Api/admin_config.json')

# Load values from JSON
with open(CONFIG_PATH, 'r') as f:
    _config_data = json.load(f)

# Inject all keys into global scope
globals().update(_config_data)

# Optional helper functions
def get(key, default=None):
    return _config_data.get(key, default)

def set(key, value):
    _config_data[key] = value
    with open(CONFIG_PATH, 'w') as f:
        json.dump(_config_data, f, indent=2)
    globals()[key] = value

# Photo repository
RASPBERRY_BASE_URL = ''
RASPBERRY_PHOTO_ENDPOINT = '/send-image'
IMG_UPLOAD_FOLDER = "AnalyzerApplication/Data/received_images"
def img_upload_folder_for_camera(camera_name):
    return os.path.join(IMG_UPLOAD_FOLDER, camera_name)

# Camera management
CAM_SETTINGS_FOLDER = 'CamsData/cam_settings'

# Shared
RESULT_DIRECTORY = 'results'
def result_directory_for_camera(camera_name):
    return os.path.join(RESULT_DIRECTORY, camera_name)

# Analyzer
USE_CUDA = False
PATCH_SIZE = 32
STRIDE = 8
COMPRESSED_IMG_SIZE = (360, 640)
MOCK_REFERENCE_FRAME_PATH_12062025 = 'AnalyzerApplication/Data/mock_data/ref_clr.png'
MOCK_REFERENCE_FRAME_PATH = 'AnalyzerApplication/Data/mock_data/mock_reference_frame.png'
MOCK_IMG_PATH = 'AnalyzerApplication/Data/mock_data/frame21_ciemna.jpg'
REFERENCE_FRAME_PATH = 'AnalyzerApplication/Data/reference_frame/reference_frame.png'
def reference_frame_path_for_camera(camera_name):
    return f'AnalyzerApplication/Data/reference_frame/{camera_name}/reference_frame.png'
def reference_frame_dir_for_camera(camera_name):
    return f'AnalyzerApplication/Data/reference_frame/{camera_name}'

WHITE_BG_PATH = 'AnalyzerApplication/Data/mock_data/white_background.jpg'
BLACK_BG_PATH = 'AnalyzerApplication/Data/mock_data/black_background.jpg'
NUM_OF_IMAGES_BEING_AVERAGED = 5
MAX_VALUE = 30586.145778248523
MAX_FILES = 16_000
MAX_FILES_CHECK_INTERVAL = 60
AUTHORIZED_KEY = 'pszczola123'