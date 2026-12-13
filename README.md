# Colors! 3D Filesystem Parser

A parser for the Colors! 3D file system, for the Nintendo 3DS. Use this to pull images from the filesystem, and combine their layers into a complete image.

## Setup

Before using this tool, you'll need a way to pull *decrypted* files from your 3DS SD card. I recommend [ninfs](https://github.com/ihaveamac/ninfs). Navigate to `Nintendo 3DS/<id0>/<id1>/extdata/00000000/00000811`, and copy out that folder. That is the Colors! 3D save data, which looks like this:

```
00000811/
├── 00000000
│   ├── 00000001
│   ├── 00000002
│   ├── 00000003
```

In the script, this is referred to as the "00000811" directory.

## Usage

The first argument should always be a path to the 00000811 directory. Providing only that argument will list all files in the Colors! 3D filesystem:

```sh
./colors_fs_parse.py ./path/to/00000811
```

The output will look like this:

```
6  : Sample Title 1                                   by Author/Author
7  : Different Title                                  by Author/Author
8  : A Drawing                                        by Author/Author
```

The first column is the file index, the second column is the title, and the
third column is the author.

To render a specific file index to a .ppm image file, specify that number:

```sh
./colors_fs_parse.py ./path/to/00000811 <idx>
```

Setting idx to 6 would render "Sample Title 1" to an image.

## Additional Commands

Render all images:

```sh
./colors_fs_parse.py ./path/to/00000811 all
```

Get info for a specific image:

```sh
./colors_fs_parse.py ./path/to/00000811 info <idx>
```

Get file paths for a specific image:

```sh
./colors_fs_parse.py ./path/to/00000811 files <idx>
```

List all file headers by image, including image dimensions:

```sh
./colors_fs_parse.py ./path/to/00000811 all_header
```

