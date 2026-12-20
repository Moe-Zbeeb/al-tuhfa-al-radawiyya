import os
import struct
import sys

SIGNATURE = b'\x89PNG\r\n\x1a\n'


def carve(data):
    images, start = [], data.find(SIGNATURE)
    while start >= 0:
        pos, end = start + 8, None
        while pos + 8 <= len(data):
            length = struct.unpack('>I', data[pos:pos + 4])[0]
            kind = data[pos + 4:pos + 8]
            if not kind.isalpha() or length > 50_000_000:
                break
            pos += 12 + length
            if kind == b'IEND':
                end = pos
                break
        if end:
            images.append(data[start:end])
        start = data.find(SIGNATURE, end or start + 8)
    return images


def main():
    doc, out = sys.argv[1], sys.argv[2]
    images = carve(open(doc, 'rb').read())
    os.makedirs(out, exist_ok=True)
    for index, image in enumerate(images):
        name = 'safhat-al-unwan.png' if index == 0 else 'shakl-%02d.png' % index
        open(os.path.join(out, name), 'wb').write(image)
        width, height = struct.unpack('>II', image[16:24])
        print(name, width, height, len(image))


if __name__ == '__main__':
    main()
