from ServerApplication import config
from ServerApplication.AnalyzerApplication.Analyzer import Analyzer
from ServerApplication.AnalyzerApplication.Data.PhotoRepository import PhotoRepository, MockPhotoRepository
import time
import threading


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

        while True:
            try:
                if interrupt_flag.is_set():
                    break

                if not photo_repo.is_there_new_image():
                    continue

                photo_result = photo_repo.get_image()
                analysis_result = analyzer.analyze(photo_result.photo)
                print(f"Analysis result: {analysis_result}")
                #TODO extract camera name here
                
                with open(Worker.__get_results_filepath(photo_result.timestamp), 'a') as file:
                    file.write(f'{photo_result.timestamp}: {analysis_result}\n')
                    # time.sleep(10)
            except Exception as e:
                print(f"{e}")
                time.sleep(10)

    @staticmethod
    def __get_results_filepath(timestamp: str):
        """
        Constructs a file path for storing analysis results based on the timestamp.
        Args:
            timestamp (str): Timestamp string of the format 'YYYYMMDD_HHMMSS'.
        Returns:
            str: File path where the result should be saved.
        """
        return config.RESULT_DIRECTORY + '/' + timestamp[:timestamp.index('_')] + '.txt'

    #TODO ensure correct cameras path
    @staticmethod
    def __get_results_filepath(timestamp: str, cameraname: str):
        """
        Constructs a file path for storing analysis results based on the timestamp and photo's camera name.
        Args:
            timestamp (str): Timestamp string of the format 'YYYYMMDD_HHMMSS'.
            cameraname (str): Name of the camera that the photo belongs to
        Returns:
            str: File path where the result should be saved.
        """
        return config.RESULT_DIRECTORY + '/' + 'cameras' + '/'+ cameraname + '/' + timestamp[:timestamp.index('_')] + '.txt'
    