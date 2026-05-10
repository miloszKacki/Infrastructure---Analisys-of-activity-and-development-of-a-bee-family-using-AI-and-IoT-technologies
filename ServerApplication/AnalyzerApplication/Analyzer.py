import torch
import lpips
from PIL import Image, ImageFilter
from torchvision import transforms
import numpy as np
import matplotlib.pyplot as plt
from ServerApplication import config
from ServerApplication.AnalyzerApplication.Data.PhotoRepository import PhotoRepository, MockPhotoRepository

#TODO cache the downloaded model

class Analyzer:
    def __init__(self,
                 cuda=config.USE_CUDA,
                 patch_size=config.PATCH_SIZE,
                 stride=config.STRIDE,
                 compressed_img_size=config.COMPRESSED_IMG_SIZE,
                 camera_name=None):
        """
        Initializes the Analyzer object with LPIPS model and patch parameters.
        Loads reference frame and sets up preprocessing pipeline.
        """
        # photo_repo = MockPhotoRepository()
        if camera_name is not None:
            self.photo_repo = PhotoRepository(camera_name)
        else:
            self.photo_repo = PhotoRepository()

        self.cuda = cuda
        if self.cuda is True:
            torch.device('cuda')
            self.lpips_model = lpips.LPIPS(net='alex').to('cuda')
        else:
            self.lpips_model = lpips.LPIPS(net='alex')
        
        torch.manual_seed(42)
        self.lpips_model.eval() # set to evaluation mode (no training)

        self.target_image_size = compressed_img_size

        self.update_reference_frame()

        # set parameters for patches of heatmap
        self.patch_size = patch_size
        self.stride = stride

    def update_reference_frame(self):
        """
        Loads and preprocesses the reference frame from the repository.
        """        
        self.reference_image = self.photo_repo.get_reference_frame()
        self.reference_image_converted = self.preprocess_image(image=self.reference_image)

    # transforming image to fixed size
    def preprocess_image(self, image):
        """
        Resizes and normalizes an image to the required input size for LPIPS model.
        Args:
            image (PIL.Image): The input image to be processed.
        Returns:
            torch.Tensor: Preprocessed image tensor.
        """
        # image = image.filter(ImageFilter.GaussianBlur(radius=1))

        transform = transforms.Compose([
            transforms.Resize(self.target_image_size),
            transforms.ToTensor(),
            transforms.Normalize((0.5, 0.5, 0.5), (0.5, 0.5, 0.5))
        ])
        return transform(image).unsqueeze(0)
    
    
    # compute LPIPS on patches
    def compute_lpips_heatmap(self, comparing_image):
        """
        Computes a heatmap of LPIPS distances between reference and comparing image using patches.
        Args:
            comparing_image (torch.Tensor): The image tensor to compare against the reference.
        Returns:
            np.ndarray: 2D heatmap of LPIPS distances.
        """
        c, h, w = self.reference_image_converted.shape[1:]
        heatmap = np.zeros((h, w))
        counts = np.zeros((h, w))

        patches1 = []
        patches2 = []
        coords = []

        for i in range(0, h - self.patch_size + 1, self.stride):
            for j in range(0, w - self.patch_size + 1, self.stride):
                patch_ref = self.reference_image_converted[:, :, i:i+self.patch_size, j:j+self.patch_size]
                patch_cmp = comparing_image[:, :, i:i+self.patch_size, j:j+self.patch_size]

                # Skip patches that are mostly dark
                if patch_ref.mean() < 0.02 and patch_cmp.mean() < 0.02:
                    continue

                patches1.append(patch_ref)
                patches2.append(patch_cmp)
                coords.append((i, j))

        if len(patches1) == 0:
            return heatmap  # fallback if all patches skipped

        patches1 = torch.cat(patches1).to('cuda' if self.cuda else 'cpu')
        patches2 = torch.cat(patches2).to('cuda' if self.cuda else 'cpu')

        with torch.no_grad():
            distances = self.lpips_model(patches1, patches2).view(-1).cpu().numpy()

        for idx, (i, j) in enumerate(coords):
            distance = distances[idx]
            if distance < 0.05:
                continue  # ignore near-zero differences

            heatmap[i:i+self.patch_size, j:j+self.patch_size] += distance
            counts[i:i+self.patch_size, j:j+self.patch_size] += 1

        with np.errstate(divide='ignore', invalid='ignore'):
            heatmap = np.divide(heatmap, counts)
            heatmap[np.isnan(heatmap)] = 0  # handle division by 0

        return heatmap
    

    # visualize the heatmap on base_image
    def show_heatmap(self, heatmap, base_image_path):
        """
        Displays the LPIPS heatmap overlayed on the original image.
        Args:
            heatmap (np.ndarray): The heatmap to visualize.
            base_image_path (str): Path to the base image for visualization.
        """
        base_image = np.array(Image.open(base_image_path).resize((640, 360)))
        plt.figure(figsize=(10, 5))
        plt.imshow(base_image, alpha=0.7)
        plt.imshow(heatmap, cmap='jet', alpha=0.3)
        plt.colorbar(label='Perceptual Dissimilarity (LPIPS)')
        plt.title("Perceptual Differences Heatmap")
        plt.axis("off")
        plt.show()


    def analyze(self, img_src) -> any:
        """
        Runs full analysis: updates reference, preprocesses input image, computes LPIPS heatmap, 
        and returns a percentage value indicating image change severity.
        Args:
            img_src (PIL.Image): Image to analyze.
        Returns:
            float: Percentage of perceptual difference.
        """
        self.update_reference_frame()
        self.comparing_image = self.preprocess_image(image=img_src)

        heatmap_result = self.compute_lpips_heatmap(comparing_image=self.comparing_image)

        # self.show_heatmap(heatmap_result, self.reference_path)

        # Analiza heatmapy (tablica patchy) na wynik (zajętość ekranu [float])
        result = min(np.round(np.sum(heatmap_result)/config.MAX_VALUE*100,2),100.0)
        return result
    

if(__name__ == "__main__"):
    analyzer = Analyzer(False, 32, 8, reference_frame_path='Data/mock_data/mock_reference_frame.png', compressed_img_size=(360, 640))
    
    image = Image.open('../../assets/frame21_ciemna.jpg').convert('RGB')
    print(analyzer.analyze(image))

