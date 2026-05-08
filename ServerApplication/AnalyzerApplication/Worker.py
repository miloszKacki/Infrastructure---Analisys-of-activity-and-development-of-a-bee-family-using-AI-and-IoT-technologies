from ServerApplication import config
from ServerApplication.AnalyzerApplication.Analyzer import Analyzer
from ServerApplication.AnalyzerApplication.Data.PhotoRepository import PhotoRepository, MockPhotoRepository
from ServerApplication.AnalyzerApplication.Data.CameraDirsRepository import CameraDirsRepository, CameraDir
import time
import threading
import os


class Worker:
    @staticmethod
    def run(interrupt_flag):
        """
        Continuously checks for new images and runs analysis on them using Analyzer.
        Writes the result to a file named after the date extracted from the timestamp.
        The loop can be interrupted via the interrupt_flag.
        """

        # photo_repo = MockPhotoRepository()
        photo_repo = PhotoRepository()
        analyzer = Analyzer()

        dirs_repo = CameraDirsRepository(config.IMG_UPLOAD_FOLDER)

    

        while True:
                if interrupt_flag.is_set():
                    break

                dirs_repo.update_contents()
                
                for each in dirs_repo.cam_dirs:
                    

                        if not photo_repo.is_there_new_image():
                            continue

                        photo_result = each.photo_repo.get_image()
                        analysis_result = each.analyzer.analyze(photo_result.photo)
                        print(f"Analysis result for camera {each.name}: {analysis_result}")
                        os.makedirs(config.result_directory_for_camera(each.name),exist_ok=True)
                        try:
                            with open(Worker.__get_results_filepath(photo_result.timestamp,each.name), 'a') as file:
                                file.write(f'{photo_result.timestamp}: {analysis_result}\n')
                            # time.sleep(10)
                        except Exception as e:
                            print(f"exception in worker:{e}")
                            time.sleep(10)
                time.sleep(5)
            

    @staticmethod
    def __get_results_filepath(timestamp: str,camera_name = None):
        """
        Constructs a file path for storing analysis results based on the timestamp.
        Args:
            timestamp (str): Timestamp string of the format 'YYYYMMDD_HHMMSS'.
        Returns:
            str: File path where the result should be saved.
        """
        if camera_name is not None:
            return config.result_directory_for_camera(camera_name) + '/' + timestamp[:timestamp.index('_')] + '.txt'
        return config.RESULT_DIRECTORY + '/' + timestamp[:timestamp.index('_')] + '.txt'