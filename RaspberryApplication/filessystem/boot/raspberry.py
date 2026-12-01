from datetime import datetime
import os
import time
import requests
import re
import cameraSettings
from picamera2 import Picamera2

# Configuration

print("Loading settings.")
settings = cameraSettings.getSettings()
API_KEY = cameraSettings.getApiKey()
print(f"Loaded settings:\n{settings}")


def synchronizeSettings(settings):
    """
    Synchronizes local settings with the server before camera initialization.
    Returns True when the local process should be restarted with new settings.
    """
    settings_url = (
        f"{settings['target_ip']}/camera-settings"
        f"?camera_name={settings['camera_name']}"
    )
    try:
        response = requests.get(
            settings_url,
            headers={"X-API-Key": API_KEY},
            timeout=10,
        )
        if response.status_code == 200:
            server_settings = response.json()
            if settings == server_settings:
                return False

            cameraSettings.createSettingsFile(server_settings)
            print("Downloaded new settings. Restarting camera service.")
            return True

        if response.status_code == 204:
            response = requests.post(
                f"{settings['target_ip']}/camera-settings",
                json=settings,
                headers={"X-API-Key": API_KEY},
                timeout=10,
            )
            response.raise_for_status()
            print("No server settings found. Uploaded local settings.")
            return False

        response.raise_for_status()
    except (requests.RequestException, ValueError, OSError) as error:
        print(f"Could not synchronize settings: {error}")

    return False


if synchronizeSettings(settings):
    raise SystemExit(0)

IMAGE_FOLDER = settings["image_folder"]
os.makedirs(IMAGE_FOLDER, exist_ok=True)

TARGET_IP = settings["target_ip"]
CAMERA_NAME = settings["camera_name"]
TARGET_ENDPOINT = TARGET_IP+"/receive-image"


NEXT_PHOTO_DELAY_S = settings["next_photo_delay"]
IMAGE_CLEANUP_RATE = settings["image_cleanup_rate"]
MAX_IMAGE_COUNT = settings["max_image_count"]
IMAGE_RESOLUTION = settings["image_resolution"]

# Initialize camera
camera = Picamera2()
camera_config = camera.create_still_configuration(main={"size": IMAGE_RESOLUTION})
camera.configure(camera_config)
camera.start()

# Global path to latest image
latest_image_path = os.path.join(IMAGE_FOLDER, "sample.png")


def capture_and_save():
    """
    Captures an image using the PiCamera and saves it with a timestamp.
    Updates the global latest_image_path variable.
    """
    global latest_image_path
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    image_path = os.path.join(IMAGE_FOLDER, f"{timestamp}.png")

    print("Starting image capture...")
    camera.capture_file(image_path)
    print("Image captured:", image_path)

    latest_image_path = image_path


def cleanup_old_images():
    """
    Deletes old images if the total number of images exceeds MAX_IMAGE_COUNT.
    Only deletes images with names matching the timestamp format.
    """
    timestamp_pattern = re.compile(r"^\d{8}_\d{6}\.png$")
    valid_images = []

    for filename in os.listdir(IMAGE_FOLDER):
        file_path = os.path.join(IMAGE_FOLDER, filename)
        if not os.path.isfile(file_path) or not timestamp_pattern.match(filename):
            continue

        try:
            file_time = datetime.strptime(filename[:15], "%Y%m%d_%H%M%S")
            valid_images.append((file_time, file_path))
        except ValueError:
            print(f"Skipping {filename} - invalid format")

    valid_images.sort()

    excess = len(valid_images) - MAX_IMAGE_COUNT
    for i in range(excess):
        try:
            os.remove(valid_images[i][1])
            print(f"Deleted old image: {os.path.basename(valid_images[i][1])}")
        except Exception as e:
            print(f"Error deleting {valid_images[i][1]}: {e}")


def send_image():
    """
    Sends the latest captured image to the target server using a POST request.
    """
    if latest_image_path and os.path.exists(latest_image_path):
        try:
            with open(latest_image_path, 'rb') as f:
                files = {'file': f}
                print("Sending image to:", TARGET_ENDPOINT)
                #The "auth" parameter of requests.post() may prove useful in the future
                response = requests.post(
                    TARGET_ENDPOINT,
                    data={'camera_name': CAMERA_NAME},
                    files=files,
                    headers={"X-API-Key": API_KEY},
                    timeout=10,
                )
                print(f"Image sent ({latest_image_path}), response code: {response.status_code}")
        except Exception as e:
            print(f"Failed to send image: {e}")


# Main loop: capture, send, cleanup, wait
image_cleanup_counter = 0

while True:
    print("\n--- Cycle start ---")
    capture_and_save()
    send_image()

    if image_cleanup_counter % IMAGE_CLEANUP_RATE == 0:
        print("Running cleanup...")
        cleanup_old_images()
        print("Cleanup finished.")
        image_cleanup_counter = 0
    else:
        image_cleanup_counter += 1

    if synchronizeSettings(settings):
        raise SystemExit(0)

    print(f"Waiting {NEXT_PHOTO_DELAY_S} seconds for next capture...")
    time.sleep(NEXT_PHOTO_DELAY_S)
