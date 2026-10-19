import json
import os


SETTINGS_FILE_NAME = "cameraSettings.json"
DEFAULT_SETTINGS_FILE_NAME = "defaultCameraSettings.json"

defaultSettings = {
"target_port":"",
"target_ip":"",
"camera_name":"PiCam1",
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

def compareSettingsFiles(filepathA,filepathB):
    if not (os.path.exists(filepathA) and os.path.exists(filepathB)):
        raise RuntimeError('At least one of the compared files not found')
    with open(filepathA, "r") as f:
        a = json.loads(f.read())
    with open(filepathB, "r") as f:
        b = json.loads(f.read())
    return a == b

print(compareSettingsFiles("altSettings.json","cameraSettings.json"))