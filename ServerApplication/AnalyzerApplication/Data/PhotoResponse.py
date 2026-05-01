from dataclasses import dataclass

from PIL.ImageFile import ImageFile


@dataclass
class PhotoResponse:
    timestamp: str
    photo: ImageFile
