import os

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
NUM_OF_IMAGES_BEING_AVERAGED_TEST = 1234
MAX_VALUE = 30586.145778248523
MAX_FILES = 16_000
MAX_FILES_CHECK_INTERVAL = 60