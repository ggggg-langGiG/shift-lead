# blanks the folder path Blender writes into a .blend: strip.py in out
import ctypes, sys, re, struct
Z = ctypes.CDLL('libzstd.so.1'); Z.ZSTD_decompress.restype = Z.ZSTD_compress.restype = Z.ZSTD_compressBound.restype = Z.ZSTD_findFrameCompressedSize.restype = ctypes.c_size_t; Z.ZSTD_getFrameContentSize.restype = ctypes.c_ulonglong
d = open(sys.argv[1], 'rb').read(); out = b''; i = 0
while i < len(d):
    if d[i:i+4] != b'\x28\xb5\x2f\xfd': break
    n = Z.ZSTD_findFrameCompressedSize(d[i:], ctypes.c_size_t(len(d) - i)); m = Z.ZSTD_getFrameContentSize(d[i:i+n], ctypes.c_size_t(n)); b = ctypes.create_string_buffer(m); r = Z.ZSTD_decompress(b, ctypes.c_size_t(m), d[i:i+n], ctypes.c_size_t(n)); assert r == m; out += b.raw; i += n
f = re.findall(rb'/(?:tmp|home|root)/[^\0]*', out); print(set(f)); out = re.sub(rb'/(?:tmp|home|root)/[^\0]*', lambda k: (b'//' + k.group().split(b'/')[-1]).ljust(len(k.group()), b'\0'), out)
c = Z.ZSTD_compressBound(ctypes.c_size_t(len(out))); b = ctypes.create_string_buffer(c); r = Z.ZSTD_compress(b, ctypes.c_size_t(c), out, ctypes.c_size_t(len(out)), 9); open(sys.argv[2], 'wb').write(b.raw[:r]); print(len(d), r)
