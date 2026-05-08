import os
from ServerApplication import config
from ServerApplication.AnalyzerApplication.Analyzer import Analyzer
from ServerApplication.AnalyzerApplication.Data.PhotoRepository import PhotoRepository, MockPhotoRepository

class CameraDirsRepository:
    
    root_folder = config.RESULT_DIRECTORY
    cam_dirs = [CameraDir(dirname) for dirname in filter(os.DirEntry.is_dir,os.scandir(root_folder))]

    def __init__(path=None):
        '''
        Creates cameraDir for each camera dir in the root folder(given path)
        '''
        if path is not None:
            root_folder = path
        cam_dirs = [CameraDir(dirname) for dirname in filter(os.DirEntry.is_dir,os.scandir(root_folder))]

    def update_contents():

        '''
        Checks if any new folders appeared, If so creates CameraDir for them 
        '''

        #TODO check for and delete photorepos of not existing folders

        newDirList = [dirname for dirname in filter(os.DirEntry.is_dir,os.scandir(root_folder))]
        existingDirList = [directory.name for directory in cam_dirs]
        for each in newDirList:
            if each not in existingDirList:
                cam_dirs.append(CameraDir(each))


    
class CameraDir:
    
    name
    photoRepo
    analyzer

    def __init__(name):
        self.name = name
        self.photorepo = PhotoRepository(name)
        self.analyzer = Analyzer(camera_name=name)
    