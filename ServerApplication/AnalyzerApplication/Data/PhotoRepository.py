import io
import shutil
from datetime import datetime
import os
import glob

import numpy as np
import requests
from ServerApplication.AnalyzerApplication.Data.PhotoResponse import PhotoResponse
from ServerApplication import config
from PIL import Image


class PhotoRepository:
    img_source_url = config.IMG_UPLOAD_FOLDER
    reference_frame_path = config.REFERENCE_FRAME_PATH

    def __init__(self,camera_name=None):
        """
        Initializes the PhotoRepository by loading the most recent images from the configured folder
        into memory as numpy arrays for reference frame averaging.
        """
        if camera_name is not None:
            self.img_source_url = config.img_upload_folder_for_camera(camera_name)
            self.reference_frame_path = config.reference_frame_path_for_camera(camera_name)

        self.stored_images: list[np.ndarray] = []
        self.last_newest_image_path = ''
        sorted_images_paths = sorted(glob.glob(os.path.join(self.img_source_url, "*.*")),
                             key=os.path.getmtime,
                             reverse=True)[:config.NUM_OF_IMAGES_BEING_AVERAGED]
        for img_path in sorted_images_paths:
            try:
                with Image.open(img_path) as openedIm:
                    img = openedIm.convert("RGB")
                    image_array = np.array(img, dtype=np.float32)
                    if self.stored_images and image_array.shape != self.stored_images[0].shape:
                        continue
                    self.stored_images.append(image_array)
            except:
                continue
        return
    
    def is_there_new_image(self) -> bool:
        """
        Checks if there is a new image in the configured folder compared to the last checked image.
        Returns:
            bool: True if a new image is detected, False otherwise.
        """
        newest_image_path = self.get_newest_image_path(self.img_source_url)

        result = (self.last_newest_image_path != newest_image_path)

        self.last_newest_image_path = newest_image_path
        return result

    def get_image(self) -> PhotoResponse:
        """
        Retrieves the newest image from the folder, updates the reference frame by averaging it with
        previously stored images, and returns a PhotoResponse object containing the timestamp and image.
        Returns:
            PhotoResponse: Object containing the timestamp and image.
        Raises:
            Exception: If no images are found in the directory.
        """
        newest_image_path = self.get_newest_image_path(self.img_source_url)

        if newest_image_path:
            print(newest_image_path)
            timestamp = self.extract_timestamp_from_filename(newest_image_path)
            with Image.open(newest_image_path) as openedIm:
                image = openedIm.convert("RGB")
            self.update_reference_frame(image)
            return PhotoResponse(timestamp=timestamp, photo=image)
        else:
            raise Exception("No images found in the directory.")

    def get_reference_frame(self) -> Image:
        """
        Loads the current reference frame image if available; otherwise loads a mock reference frame.
        Returns:
            PIL.Image.Image: The reference frame image.
        """
        if os.path.exists(self.reference_frame_path):
            try:
                return Image.open(self.reference_frame_path).convert("RGB")
            except:
                print("No reference frame!")
                pass

        return Image.open(config.MOCK_REFERENCE_FRAME_PATH_12062025).convert("RGB")

    # updates the reference frame by averaging last 'config.NUM_OF_IMAGES_BEING_AVERAGED' images and the new one
    def update_reference_frame(self, new_image: Image) -> None:
        """
        Updates the reference frame by averaging the last N stored images with the newly provided image.
        Args:
            new_image (PIL.Image.Image): The new image to include in the reference frame calculation.
        """
        if self.stored_images:
            target_shape = self.stored_images[0].shape
            target_size = (target_shape[1], target_shape[0])
            if new_image.size != target_size:
                new_image = new_image.resize(target_size, Image.Resampling.LANCZOS)

        new_image_array = np.array(new_image, dtype=np.float32)

        # add new image to stored images (replacing oldest if needed)
        while len(self.stored_images) >= config.NUM_OF_IMAGES_BEING_AVERAGED_TEST:
            self.stored_images.pop(0)
        self.stored_images.append(new_image_array)

        avg_array = np.mean(self.stored_images, axis=0)
        avg_image = Image.fromarray(np.uint8(avg_array))
        avg_image.save(self.reference_frame_path)

    @staticmethod
    def get_newest_image_path(folder: str) -> str:
        """
        Finds the path of the newest (most recently modified) image file in the given folder.
        Args:
            folder (str): Directory path to search for images.
        Returns:
            str or None: Path to the newest image file, or None if no images found.
        """
        image_files = glob.glob(os.path.join(folder, "*.*"))
        if not image_files:
            return None
        newest_file = max(image_files, key=os.path.getmtime)
        return newest_file
    
    @staticmethod
    def get_oldest_image_path(folder: str) -> str:
        """
        Finds the path of the oldest (least recently modified) image file in the given folder.
        Args:
            folder (str): Directory path to search for images.
        Returns:
            str or None: Path to the oldest image file, or None if no images found.
        """
        image_files = glob.glob(os.path.join(folder, "*.*"))
        if not image_files:
            return None
        oldest_file = min(image_files, key=os.path.getmtime)
        return oldest_file
    
    @staticmethod
    def extract_timestamp_from_filename(file_path: str) -> str:
        """
        Extracts and formats a timestamp from the filename, expecting a pattern 'YYYYMMDD_HHMMSS'.
        Args:
            file_path (str): Full path to the image file.
        Returns:
            str: Formatted timestamp string 'YYYY-MM-DD_HH-MM-SS'.
        Raises:
            Exception: If the filename does not contain a valid timestamp.
        """
        filename = os.path.basename(file_path)
        name_without_extension = os.path.splitext(filename)[0]
        try:
            timestamp = datetime.strptime(name_without_extension, "%Y%m%d_%H%M%S")
            return timestamp.strftime('%Y-%m-%d_%H-%M-%S')
        except ValueError:
            raise Exception(f"Filename '{filename}' does not contain a valid timestamp.")

class MockPhotoRepository:
    def get_image(self) -> PhotoResponse:
        """
        Returns a mock image with the current timestamp wrapped in a PhotoResponse object.
        Returns:
            PhotoResponse: Object containing current timestamp and mock image.
        """
        timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
        photo = Image.open(config.MOCK_IMG_PATH).convert('RGB')
        return PhotoResponse(timestamp=timestamp, photo=photo)

    def get_reference_frame(self) -> Image:
        """
        Returns a mock reference frame image.
        Returns:
            PIL.Image.Image: Mock reference frame image.
        """
        return Image.open(config.MOCK_REFERENCE_FRAME_PATH).convert("RGB")
