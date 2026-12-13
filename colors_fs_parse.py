#!/bin/python3

import sys
import math
import os

# given a pixel c, layer a new pixel l on top
def apply_pixel(c, l):
    a = 1
    if len(l) == 4:
        a = int(l[3]) / 255

    return [
        l[0] + (c[0] * (1.0 - a)),
        l[1] + (c[1] * (1.0 - a)),
        l[2] + (c[2] * (1.0 - a))
    ]

# trim after first null byte, return string
def trim_null(s):
    return s[0:s.find(b'\x00')].decode('utf-8')

# add zeroes to start of number to a given length, return string
def lpad(n, l):
    return ('0' * l + str(n))[-l:]

# a single layer of a colors image
class ColorsImageLayer:
    def __init__(self, file_path, file_name):
        f = open(file_path, "rb")
        try:
            # look for the WAR header at 0x1000-byte intervals
            f.read(0x3000 + 0x10)
            for i in range(0, 12):
                f.read(0x1000 - 0x10)
                self.header = f.read(0x10)
                if self.header[0:4] == " WAR".encode("utf-8"):
                    break

            if self.header[0:4] != " WAR".encode("utf-8"):
                raise Exception('Failed to find WAR header on image ' + file_name + '!')
            self.parse_header(self.header)
            self.body = f.read()
        finally:
            f.close()

    # parse out the header string's information
    def parse_header(self, header):
        self.width = int(header[5]) * 256 + int(header[4])
        self.height = int(header[9]) * 256 + int(header[8])
        self.bpp = int(header[12])

    # convert this layer to pixels
    def to_pixels(self):
        bpp = self.bytes_per_pixel()

        return [
            list(map(int, self.body[i:i+bpp]))
            for i in range(0, len(self.body), bpp)
        ]

    # apply this layer on top of an existing canvas
    def apply_to_canvas(self, canvas):
        layer_pixels = self.to_pixels()
        return [apply_pixel(c, l) for (c, l) in zip(canvas, layer_pixels)]

    # find the "type" of this layer
    def get_layer_type(self):
        dims = self.get_layer_size()
        if dims == (854, 512):
            return 'widescreen'
        elif dims == (86, 50):
            return 'widescreen_tn'
        elif dims == (680, 512):
            return 'landscape'
        elif dims == (86, 64):
            return 'landscape_tn'
        elif dims == (512, 680):
            return 'portrait'
        elif dims == (48, 64):
            return 'portrait_tn'
        elif dims == (512, 307):
            return 'reference'
        return None # unknown

    # get number of bytes per pixel in the image
    def bytes_per_pixel(self):
        return self.bpp

    # get the width and height of the image in pixels
    def get_layer_size(self):
        return (self.width, self.height)

class ColorsImage:
    def __init__(self, image_arr):
        # parse out files
        self.image_arr = image_arr
        self.image_thumbnail = None
        self.image_reference = None
        self.image_layers = []
        for (e, f) in image_arr:
            if e.name == 'thumbnail.raw':
                self.image_thumbnail = ColorsImageLayer(f, e.name)
            elif e.name == 'reference.raw':
                self.image_reference = ColorsImageLayer(f, e.name)
            elif e.name[-4:] == '.raw':
                self.image_layers.append((e.name, ColorsImageLayer(f, e.name)))

        if len(self.image_layers) == 0:
            return

        # sort and validate layers if we have any
        self.image_layers.sort(
            reverse = True,
            key = lambda nl: nl[0]
        )

        layer_type = None
        for (n, l) in self.image_layers:
            if (layer_type is None):
                layer_type = l.get_layer_type()
                if layer_type is None:
                    raise Exception('Tried loading unknown layer type!')
            else:
                curr_layer_type = l.get_layer_type()
                if layer_type != curr_layer_type:
                    raise Exception("Not all layer types match!")

    def print_image_info(self):
        # print file info
        for (e, f) in self.image_arr:
            print(f + ': ' + e.name)

        # if layers exist, print header, byte len, and image type
        if len(self.image_layers) > 0:
            f, l = self.image_layers[0]
            l_header = l.header
            l_len = len(l.body)
            l_type = l.get_layer_type()
            print('Image header: ' + str(l.header))
            print('Layer byte length: ' + str(l_len))
            print('Image type: ' + l_type)

        # print image type
        if len(self.image_layers) > 0:
            f, l = self.image_layers[0]
            l_type = l.get_layer_type()
            print('Image type: ' + l_type)

        # print presence of other files
        if self.image_thumbnail is not None:
            print('Thumbnail present')
        if self.image_reference is not None:
            print('Reference present')

    def render_image_to_bytes(self, layers_arr):
        # build canvas
        (size_x, size_y) = layers_arr[0].get_layer_size()
        canvas = [[250, 250, 250]] * (size_x * size_y)

        # render layers onto it
        for layer in layers_arr:
            canvas = layer.apply_to_canvas(canvas)

        # return byte array
        byte_arr = []
        for pixel in canvas:
            byte_arr += list(map(int, pixel))
        return bytearray(byte_arr)

    def render_image_to_file(self, layers_arr, out_path):
        # byte array
        byte_arr = self.render_image_to_bytes(layers_arr)

        img_out = open(out_path, 'wb')
        try:
            # insert header
            (size_x, size_y) = layers_arr[0].get_layer_size()
            header_str = "P6 " + str(size_x) + " " + str(size_y) + " 255 "
            img_out.write(header_str.encode("utf-8"))

            # insert contents
            img_out.write(byte_arr)

        finally:
            # close file
            img_out.close()

    def render_thumbnail(self, out_path):
        if self.image_thumbnail is None:
            return
        self.render_image_to_file([self.image_thumbnail], out_path)

    def render_reference(self, out_path):
        if self.image_reference is None:
            return
        self.render_image_to_file([self.image_reference], out_path)

    def render_layers(self, out_path, choose_layers):
        if len(self.image_layers) == 0:
            return
        if choose_layers is None:
            self.render_image_to_file([l for (n, l) in self.image_layers], out_path)
        else:
            layers_arr = []
            for c in choose_layers:
                for (n, l) in self.image_layers:
                    if int(n[1]) == c:
                        layers_arr.append(l)
            if len(layers_arr) == 0:
                return
            self.render_image_to_file(layers_arr, out_path)

class ColorsDRWFile:
    def __init__(self, file_path, header_only):
        f = open(file_path, "rb")
        # print(file_path)
        try:
            f.read(0x4000)
            self.header = f.read(0x40)
            while self.header[0:4] != "!loC".encode("utf-8"):
                f.read(0x1000 - 0x40)
                self.header = f.read(0x40)
            self.username_1 = trim_null(f.read(64))
            self.username_2 = trim_null(f.read(64))
            self.title = trim_null(f.read(128))
            if header_only:
                self.replay = None
            else:
                self.replay = f.read()
        finally:
            f.close()

class ColorsFSEntry:
    def __init__(self, entry_bytes):
        self.image_num = int(entry_bytes[0])
        self.name = trim_null(entry_bytes[4:])
        self.pos_byte = entry_bytes[20]
        self.hash = entry_bytes[32:40]

class ColorsFS:
    def __init__(self, path_811, path_0_01):
        # getting all files in 811
        self.files_811 = []
        for rt, dirs, files in os.walk(path_811):
            self.files_811 = self.files_811 + [rt + '/' + f for f in files]
        self.files_811.sort()

        # parsing 0_01
        f = open(path_0_01, "rb")
        try:
            self.entries = []
            f.read(0x9060) # skip first 2 entries (0_01 and 0_02)
            while True:
                entry_bytes = f.read(0x30)
                new_entry = ColorsFSEntry(entry_bytes)
                if new_entry.image_num == 0 or new_entry.name == '\x02\x08':
                    break
                self.entries.append(new_entry)
        finally:
            f.close()

        self.full_entries = [(e, f) for (e, f) in zip(self.entries, self.files_811[2:])]

    def get_image_arr_by_number(self, n):
        return [(e, f) for (e, f) in self.full_entries if e.image_num == n]

    def get_all_image_numbers(self):
        return [
            (e.image_num, ColorsDRWFile(f, True))
            for (e, f) in self.full_entries if e.name == '00.drw'
        ]

# find 811 path in argument 1
if len(sys.argv) < 2:
    raise Exception("Please specify the 00000811 path in argument 1. Aborting.")
path_811 = sys.argv[1]
if not os.path.isdir(path_811):
    raise Exception("Specified 00000811 path is not a directory. Aborting.")

# find 0/01 file
path_0_01 = os.path.join(path_811, '00000000', '00000001')
if not os.path.isfile(path_0_01):
    raise Exception("Failed to find 0/01 file in 00000811 directory. Aborting.")

# parse the 0/01 file to find all the other files
fs = ColorsFS(path_811, path_0_01)

# use command-line options to proceed!
if len(sys.argv) == 2:
    # list all
    for (n, drw) in fs.get_all_image_numbers():
        title_pad = (drw.title + (' ' * 48))[0:48]
        n_pad = (str(n) + '   ')[0:3]
        print(n_pad + ': ' + title_pad + ' by ' + drw.username_1 + '/' + drw.username_2)
elif sys.argv[2] == 'all':
    # render all
    for (n, drw) in fs.get_all_image_numbers():
        print('Parsing image ' + str(n))
        img = ColorsImage(fs.get_image_arr_by_number(n))
        img.render_thumbnail(lpad(n, 3) + "_tn.ppm")
        img.render_reference(lpad(n, 3) + "_ref.ppm")
        img.render_layers(lpad(n, 3) + "_layers.ppm")
elif sys.argv[2] == 'info':
    # get info for specific image
    if len(sys.argv) < 4:
        raise Exception('When using info, provide an image number as another argument')
    image_num = int(sys.argv[3])
    img = ColorsImage(fs.get_image_arr_by_number(image_num))
    img.print_image_info()
elif sys.argv[2] == 'files':
    # get files for specific image
    if len(sys.argv) < 4:
        raise Exception('When using files, provide an image number as another argument')
    image_num = int(sys.argv[3])
    files = fs.get_image_arr_by_number(image_num)
    for (f, p) in files:
        print(p + ': ' + f.name)
elif sys.argv[2] == 'all_header':
    # print all the images' header info
    for (n, drw) in fs.get_all_image_numbers():
        img = ColorsImage(fs.get_image_arr_by_number(n))
        if len(img.image_layers) > 0:
            f, l = img.image_layers[0]
            l_header = l.header
            l_len = len(l.body)
            l_type = l.get_layer_type()

            type_pad = (l_type + (' ' * 16))[0:16]
            num_pad = (str(n) + (' ' * 3))[0:3]

            img_width_pad = (('0' * 4) + str(l.width))[-4:]
            img_height_pad = (('0' * 4) + str(l.height))[-4:]
            img_bytes_pad = str(l.bpp)

            full_str = num_pad + ': ' + type_pad
            full_str += ' ' + img_width_pad + 'x' + img_height_pad
            full_str += ' (' + img_bytes_pad + 'BPP)'
            full_str += ' ' + str(l.header)
            print(full_str)
else:
    # take argument 2 as a number, and render that specific drawing
    # optional argument 3 is which layers to render
    image_num = int(sys.argv[2])
    choose_layers = None
    if len(sys.argv) > 3:
        choose_layers = list(map(int, list(sys.argv[3])))
    img = ColorsImage(fs.get_image_arr_by_number(image_num))
    img.render_thumbnail(lpad(image_num, 3) + "_tn.ppm")
    img.render_reference(lpad(image_num, 3) + "_ref.ppm")
    img.render_layers(lpad(image_num, 3) + "_layers.ppm", choose_layers)
