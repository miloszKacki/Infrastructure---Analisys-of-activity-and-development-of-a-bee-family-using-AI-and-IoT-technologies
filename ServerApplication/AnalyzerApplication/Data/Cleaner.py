import os
import time
from threading import Thread
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class Cleaner(Thread):
    def __init__(self, folder_path, max_files=10_000, check_interval=60):
        """
        Initialization of Cleaner.
        :param folder_path: Path to the cleaned directory. - Directory with camera directories
        :param max_age_seconds: Files exceeding this value in their age are being deleted.
        :param check_interval: Interval between deleting files.
        """
        super().__init__()
        self.cams_folder_path = folder_path
        self.max_files = max_files
        self.check_interval = check_interval
        self.running = False

    def clean_folder(self,folder_path):
        """Keeps only the most recent self.max_files files in the folder."""
        try:
            files = [
                os.path.join(folder_path, filename)
                for filename in os.listdir(folder_path)
                if os.path.isfile(os.path.join(folder_path, filename))
            ]

            # Sort files by modification time (oldest first)
            files.sort(key=os.path.getmtime)

            # Remove oldest files if the number of files exceeds self.max_files
            if len(files) > self.max_files:
                files_to_remove = files[:len(files) - self.max_files]
                for file_path in files_to_remove:
                    try:
                        logging.info(f"Removing file: {os.path.basename(file_path)} (path: {file_path})")
                        os.remove(file_path)
                    except PermissionError:
                        logging.error(f"Permission denied: Cannot delete file {file_path}.")
                    except FileNotFoundError:
                        logging.warning(f"File not found: {file_path}. It may have been deleted by another process.")
                    except Exception as e:
                        logging.error(f"Unexpected error while deleting file {file_path}: {e}")
        except Exception as e:
            logging.error(f"Unexpected error in clean_folder: {e}")
    
    def clean_all_folders(self):
        """Scans through all directories in root directory and clears all Folders in the dir."""
        camDirPaths = [dirname.path for dirname in filter(os.DirEntry.is_dir,os.scandir(self.cams_folder_path))]
        for each in camDirPaths:
            self.clean_folder(each)


    def run(self):
        """Main method."""
        self.running = True
        while self.running:
            try:
                self.clean_all_folders()
            except Exception as e:
                logging.error(f"Unexpected error in run loop: {e}")
            time.sleep(self.check_interval)

    def stop(self):
        """Stops the cleaner thread."""
        self.running = False