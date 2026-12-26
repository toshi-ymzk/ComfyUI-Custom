# Load Image-Text Dataset (Path)

Connect `images` and `texts` to **Make Training Dataset**. Enter the directory
on the machine running ComfyUI as an absolute path or a path starting with
`~/`. The node reads matching PNG, JPG, JPEG and WebP images and same-stem
UTF-8 `.txt` files in filename order. It skips subdirectories and unpaired
files. Different image sizes are preserved.

## Allowed directories

Put one trusted directory per line in
`~/.config/comfyui/image-text-dataset-roots.txt`. Example configuration

```text
~/Assets
```

Changes take effect on the next run. Empty lines and lines beginning with
`#` are ignored. With no configured roots the node refuses to load files.
Resolved directories must stay within a root. Use regular files for both images and captions. The node rejects file symlinks.

Anyone able to submit jobs to this ComfyUI instance can use this node to
read pairs in the allowed directories. Use narrower roots on shared servers.
