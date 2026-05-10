import os
from ServerApplication import config
from ServerApplication.AnalyzerApplication.Analyzer import Analyzer
from ServerApplication.AnalyzerApplication.Data.PhotoRepository import PhotoRepository, MockPhotoRepository

class CameraDirsRepository:
    
    root_folder = config.IMG_UPLOAD_FOLDER
    cam_dirs = [CameraDir(dirname) for dirname in filter(os.DirEntry.is_dir,os.scandir(root_folder))]

    def __init__(self,path=None):
        '''
        Creates cameraDir for each camera dir in the root folder(given path)
        '''
        if path is not None:
            root_folder = path
        self.cam_dirs = [CameraDir(dirname) for dirname in filter(os.DirEntry.is_dir,os.scandir(root_folder))]

    def update_contents(self):

        '''
        Checks if any new folders appeared, If so creates CameraDir for them 
        '''

        #TODO check for and delete photorepos of not existing folders

        newDirList = [dirname.name for dirname in filter(os.DirEntry.is_dir,os.scandir(self.root_folder))]
        #print(len(newDirList))
        #print(self.root_folder)
        existing_dirList = [directory.name for directory in self.cam_dirs]
        for each in newDirList:
            if each not in existing_dirList:
                self.cam_dirs.append(CameraDir(each))

class CameraDir:

    def __init__(self,name):
        os.makedirs(config.reference_frame_dir_for_camera(name),exist_ok=True)
        os.makedirs(config.result_directory_for_camera(name),exist_ok=True)
        print(name)
        self.name = name
        self.photo_repo = PhotoRepository(camera_name=name)
        self.analyzer = Analyzer(camera_name=name)
    