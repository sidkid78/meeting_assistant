from google import genai
from PIL import Image
from io import BytesIO

# Ensure the client is initialized
client = genai.Client()

def generate_theme_images(theme_prompt: str, num_images: int = 3):
    """Generates visualization images for a given theme prompt."""
    print(f"\n🎨 Generating {num_images} images for the theme: '{theme_prompt}'...")

    try:
        result = client.models.generate_images(
            model='imagen-4.0-fast-generate-001',
            prompt=f"A beautiful and elegant baby shower with the theme: '{theme_prompt}'. Soft, pastel colors, cinematic lighting.",
            config=dict(
                number_of_images=num_images,
                aspect_ratio="16:9",
                output_mime_type="image/jpeg"
            )
        )

        for i, generated_image in enumerate(result.generated_images):
            image_bytes = generated_image.image.image_bytes
            image = Image.open(BytesIO(image_bytes))
            # In a real application, you would save this to a cloud storage bucket
            # or display it in the UI. For this example, we'll just show it.
            image.show(title=f"Theme Visualization {i+1}")
            print(f"Displaying image {i+1}...")

    except Exception as e:
        print(f"An error occurred during image generation: {e}")

# Example usage
generate_theme_images("Twinkle, Twinkle, Little Star")