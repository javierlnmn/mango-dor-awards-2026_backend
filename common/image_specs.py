from imagekit import ImageSpec
from imagekit.cachefiles.strategies import Optimistic
from imagekit.processors import ResizeToFill, Transpose


class SquareThumbnail(ImageSpec):
    processors = [Transpose(), ResizeToFill(width=500, height=500)]
    format = 'WEBP'
    options = {'quality': 75}
    cachefile_strategy = Optimistic
