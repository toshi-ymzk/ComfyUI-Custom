from pathlib import Path

import folder_paths
from comfy_api.latest import ComfyExtension, io
from comfy_extras.nodes_dataset import load_and_process_images


ROOTS_FILE = Path.home() / ".config/comfyui/image-text-dataset-roots.txt"
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


def _pairs(directory):
    path = Path(directory.strip())
    if not path.is_absolute() and path.parts[:1] != ("~",):
        raise ValueError("Enter an absolute dataset directory or a path starting with ~/.")
    if not ROOTS_FILE.is_file():
        raise ValueError("Configure ~/.config/comfyui/image-text-dataset-roots.txt first.")

    roots = [Path(line.strip()).expanduser() for line in ROOTS_FILE.read_text(encoding="utf-8").splitlines()
             if line.strip() and not line.lstrip().startswith("#")]
    path = path.expanduser().resolve()
    if not any(root.is_absolute() and folder_paths.is_within_directory(root, path) for root in roots):
        raise ValueError("Dataset directory is outside the configured roots.")
    if not path.is_dir():
        raise ValueError("Dataset directory does not exist.")

    pairs = []
    for image in sorted(path.iterdir()):
        if image.suffix.lower() not in IMAGE_EXTENSIONS:
            continue
        caption = image.with_suffix(".txt")
        if image.is_symlink() or caption.is_symlink():
            raise ValueError(f"Use regular dataset files instead of symbolic links: {image.name}")
        if image.is_file() and caption.is_file():
            pairs.append((image, caption))
    if not pairs:
        raise ValueError("No images with matching .txt captions in this directory.")
    return pairs


class LoadImageTextDatasetPath(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="LoadImageTextDatasetPath",
            display_name="Load Image-Text Dataset (Path)",
            category="model/training",
            inputs=[
                io.String.Input(
                    "directory", default="", dynamic_prompts=False,
                    placeholder="~/Assets/character/train",
                    tooltip="Read matching image and .txt pairs directly in this folder. Unpaired files and subfolders are skipped.",
                ),
            ],
            outputs=[
                io.Image.Output(display_name="images", is_output_list=True),
                io.String.Output(display_name="texts", is_output_list=True),
            ],
        )

    @classmethod
    def fingerprint_inputs(cls, directory):
        fingerprint = []
        for pair in _pairs(directory):
            for file in pair:
                stat = file.stat()
                fingerprint.append((str(file), stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns))
        return tuple(fingerprint)

    @classmethod
    def execute(cls, directory):
        pairs = _pairs(directory)
        images = load_and_process_images([str(image) for image, _ in pairs], str(pairs[0][0].parent))
        texts = [caption.read_text(encoding="utf-8-sig").strip() for _, caption in pairs]
        return io.NodeOutput(images, texts)


class ImageTextDatasetExtension(ComfyExtension):
    async def get_node_list(self):
        return [LoadImageTextDatasetPath]


async def comfy_entrypoint():
    return ImageTextDatasetExtension()
