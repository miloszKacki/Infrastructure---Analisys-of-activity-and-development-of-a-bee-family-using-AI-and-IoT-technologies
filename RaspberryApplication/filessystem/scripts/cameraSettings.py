import json
import os
import tempfile


SETTINGS_FILE_NAME = "cameraSettings.json"
DEFAULT_SETTINGS_FILE_NAME = "defaultCameraSettings.json"
API_KEY_FILE_NAME = "apiKey.txt"
defaultSettings = {
"target_ip":"",
"camera_name":"PiCamNew",
"next_photo_delay":30,
"image_cleanup_rate":4,
"max_image_count":1000,
"image_folder":"captured_images",
"image_resolution":[640,360]
}

#with open(SETTINGS_FILE_NAME, "w") as f:
 #   f.write(json.dumps(defaultSettings))


#print(defaultSettings)
#print(json.dumps(defaultSettings))

def getSettings():
    print("Reading settings from the settings file")
    if os.path.exists(SETTINGS_FILE_NAME):
        with open(SETTINGS_FILE_NAME, "r") as f:
                    return json.loads(f.read())
    elif os.path.exists(DEFAULT_SETTINGS_FILE_NAME):
        print("No settings file. Opening default settings file.")
        with open(DEFAULT_SETTINGS_FILE_NAME, "r") as f:
            return json.loads(f.read())
    else:
         raise RuntimeError("Error! No settings or default settings")

def getApiKey():
    if not os.path.exists(API_KEY_FILE_NAME):
        raise RuntimeError(
            f"Missing {API_KEY_FILE_NAME}. Create it manually with the server API key."
        )

    with open(API_KEY_FILE_NAME, "r") as api_key_file:
        api_key = api_key_file.read().strip()
    if not api_key:
        raise RuntimeError(f"{API_KEY_FILE_NAME} must not be empty")
    return api_key

def compareSettingsFiles(filepathA,filepathB):
    if not (os.path.exists(filepathA) and os.path.exists(filepathB)):
        raise RuntimeError('At least one of the compared files not found')
    with open(filepathA, "r") as f:
        a = json.loads(f.read())
    with open(filepathB, "r") as f:
        b = json.loads(f.read())
    return a == b

def createSettingsFile(jsonSettings):
    settings_directory = os.path.dirname(os.path.abspath(SETTINGS_FILE_NAME))
    file_descriptor, temporary_path = tempfile.mkstemp(
        dir=settings_directory,
        prefix=".cameraSettings.",
        suffix=".tmp",
    )
    try:
        with os.fdopen(file_descriptor, "w") as settings_file:
            file_descriptor = None
            json.dump(jsonSettings, settings_file)
            settings_file.flush()
            os.fsync(settings_file.fileno())
        os.replace(temporary_path, SETTINGS_FILE_NAME)
    except Exception:
        if file_descriptor is not None:
            os.close(file_descriptor)
        if os.path.exists(temporary_path):
            os.remove(temporary_path)
        raise
